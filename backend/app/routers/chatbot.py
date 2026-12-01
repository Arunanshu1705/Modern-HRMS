import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.service import AIChatbotService
from app.core.dependencies import get_current_user
from app.database.database import get_db
from app.models import ChatMessage, ChatSession, Employee
from app.schemas.chatbot import ChatHistoryResponse, ChatRequest, ChatResponse

logger = logging.getLogger("peoplehub.chatbot")
router = APIRouter()
chatbot_service = AIChatbotService()


def _own_session(db: Session, session_id: str, user: dict) -> ChatSession:
    """A session of the current user; other people's sessions look like they do not exist."""
    session = db.query(ChatSession).filter(
        ChatSession.session_id == session_id, ChatSession.user_id == user["id"]
    ).first()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return session


def _new_session(db: Session, user: dict) -> ChatSession:
    session = ChatSession(user_id=user["id"], session_id=str(uuid.uuid4()), is_active=True)
    db.add(session)
    db.flush()
    return session


@router.post("/chat", response_model=ChatResponse)
def chat(
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Process chat message with AI chatbot."""
    if chat_request.session_id:
        session = _own_session(db, chat_request.session_id, current_user)
    else:
        session = _new_session(db, current_user)
    employee: Optional[Employee] = (
        db.query(Employee).filter(Employee.user_id == current_user["id"]).first()
    )
    try:
        reply = chatbot_service.process_message(
            db=db,
            user_message=chat_request.message,
            user_role=current_user["role"],
            employee_id=employee.id if employee else None,
        )
    except Exception:
        logger.exception("Chatbot failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The assistant could not process this message. Please try again.",
        )
    for sender, text in (("user", chat_request.message), ("bot", reply["response"])):
        db.add(ChatMessage(
            session_id=session.id, user_id=current_user["id"], message=text,
            sender=sender, intent=reply["intent"],
        ))
    db.commit()
    return ChatResponse(**reply, session_id=session.session_id)


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
def get_chat_history(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get chat history for a session."""
    session = _own_session(db, session_id, current_user)
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session.id)
    return ChatHistoryResponse(
        session_id=session_id, messages=messages.order_by(ChatMessage.id.asc()).all()
    )


@router.post("/sessions")
def create_chat_session(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)
):
    """Create a new chat session."""
    session = _new_session(db, current_user)
    db.commit()
    return {"session_id": session.session_id}


@router.get("/sessions")
def get_chat_sessions(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)
):
    """Get all chat sessions for current user."""
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user["id"], ChatSession.is_active.is_(True))
        .order_by(ChatSession.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "sessions": [
            {
                "session_id": s.session_id,
                "created_at": s.created_at.isoformat(),
                "message_count": len(s.messages),
            }
            for s in sessions
        ]
    }
