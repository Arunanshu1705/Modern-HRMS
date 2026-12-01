from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime, timedelta, timezone
from app.database.database import get_db
from app.core.dependencies import get_current_user, get_current_admin
from app.schemas.company import (
    AnnouncementCreate, AnnouncementUpdate, AnnouncementResponse,
    HolidayCreate, HolidayUpdate, HolidayResponse
)
from app.models import Announcement, AnnouncementCategory, AnnouncementPriority, Holiday, Employee, User
from app.services.attendance import holiday_dates

router = APIRouter()


def _naive_utc(values: dict) -> dict:
    """Expiry dates are stored as naive UTC."""
    expiry = values.get("expiry_date")
    if expiry is not None and expiry.tzinfo is not None:
        values["expiry_date"] = expiry.astimezone(timezone.utc).replace(tzinfo=None)
    return values


def _drop_nulls(values: dict, nullable: tuple = ()) -> dict:
    """Ignore nulls sent for columns that must have a value."""
    return {k: v for k, v in values.items() if v is not None or k in nullable}


# Announcement endpoints
@router.post("/announcements", response_model=AnnouncementResponse)
def create_announcement(
    announcement: AnnouncementCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin)
):
    """Create a new announcement (admin only)."""
    # Get current admin employee
    user = db.query(User).filter(User.user_id == current_user["user_id"]).first()
    admin_employee = db.query(Employee).filter(Employee.user_id == user.id).first()
    
    new_announcement = Announcement(
        **_naive_utc(announcement.model_dump()),
        published_date=datetime.utcnow(),
        author_id=admin_employee.id if admin_employee else None
    )
    
    db.add(new_announcement)
    db.commit()
    db.refresh(new_announcement)
    
    # Add author name
    if admin_employee:
        new_announcement.author_name = f"{admin_employee.first_name} {admin_employee.last_name}"
    
    return new_announcement


@router.get("/announcements", response_model=List[AnnouncementResponse])
def get_announcements(
    priority_filter: Optional[AnnouncementPriority] = None,
    category: Optional[AnnouncementCategory] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get announcements."""
    query = db.query(Announcement)
    
    if active_only or current_user["role"] != "admin":  # withdrawn items are for HR only
        query = query.filter(Announcement.is_active.is_(True))
        # Filter out expired announcements
        query = query.filter(
            (Announcement.expiry_date.is_(None)) | (Announcement.expiry_date > datetime.utcnow())
        )
    
    if priority_filter:
        query = query.filter(Announcement.priority == priority_filter)
    
    if category:
        query = query.filter(Announcement.category == category)

    announcements = query.order_by(Announcement.published_date.desc()).limit(50).all()
    
    # Add author names
    result = []
    for announcement in announcements:
        announcement_dict = announcement.__dict__.copy()
        if announcement.author_id:
            author = db.query(Employee).filter(Employee.id == announcement.author_id).first()
            announcement_dict['author_name'] = f"{author.first_name} {author.last_name}" if author else None
        result.append(AnnouncementResponse(**announcement_dict))
    
    return result


@router.get("/announcements/{announcement_id}", response_model=AnnouncementResponse)
def get_announcement(
    announcement_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get a specific announcement."""
    announcement = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    hidden = announcement and (
        not announcement.is_active
        or (announcement.expiry_date and announcement.expiry_date <= datetime.utcnow())
    )
    if not announcement or (hidden and current_user["role"] != "admin"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Announcement not found"
        )
    
    # Add author name
    if announcement.author_id:
        author = db.query(Employee).filter(Employee.id == announcement.author_id).first()
        announcement.author_name = f"{author.first_name} {author.last_name}" if author else None
    
    return announcement


@router.put("/announcements/{announcement_id}", response_model=AnnouncementResponse)
def update_announcement(
    announcement_id: int,
    announcement_update: AnnouncementUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin)
):
    """Update an announcement (admin only)."""
    announcement = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not announcement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Announcement not found"
        )
    
    for field, value in _naive_utc(_drop_nulls(
        announcement_update.model_dump(exclude_unset=True), ("expiry_date",)
    )).items():
        setattr(announcement, field, value)
    
    db.commit()
    db.refresh(announcement)
    
    # Add author name
    if announcement.author_id:
        author = db.query(Employee).filter(Employee.id == announcement.author_id).first()
        announcement.author_name = f"{author.first_name} {author.last_name}" if author else None
    
    return announcement


@router.delete("/announcements/{announcement_id}")
def delete_announcement(
    announcement_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin)
):
    """Delete an announcement (admin only)."""
    announcement = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not announcement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Announcement not found"
        )
    
    announcement.is_active = False
    db.commit()
    
    return {"message": "Announcement deleted successfully"}


# Holiday endpoints
@router.post("/holidays", response_model=HolidayResponse)
def create_holiday(
    holiday: HolidayCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin)
):
    """Create a new holiday (admin only)."""
    # Check if holiday already exists for this date
    existing = db.query(Holiday).filter(
        Holiday.date == holiday.date, Holiday.is_active.is_(True)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Holiday already exists for this date"
        )
    
    new_holiday = Holiday(**holiday.model_dump())
    db.add(new_holiday)
    db.commit()
    db.refresh(new_holiday)
    
    return new_holiday


def _occurrences(db: Session, start: date, end: date) -> list:
    """Holidays falling in the range, each dated in the year it occurs (recurring ones repeat)."""
    out = []
    for day, holiday in sorted(holiday_dates(db, start, end).items()):
        item = HolidayResponse.model_validate(holiday)
        item.date = day
        out.append(item)
    return out


@router.get("/holidays", response_model=List[HolidayResponse])
def get_holidays(
    year: Optional[int] = Query(None, ge=1900, le=2200),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Holidays as configured or, with a year, as they fall in that year."""
    if year:
        return _occurrences(db, date(year, 1, 1), date(year, 12, 31))
    return db.query(Holiday).filter(Holiday.is_active.is_(True)).order_by(Holiday.date.asc()).all()


@router.get("/holidays/upcoming", response_model=List[HolidayResponse])
def get_upcoming_holidays(
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get upcoming holidays."""
    today = date.today()
    return _occurrences(db, today, today + timedelta(days=365))[:limit]


@router.put("/holidays/{holiday_id}", response_model=HolidayResponse)
def update_holiday(
    holiday_id: int,
    holiday_update: HolidayUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin)
):
    """Update a holiday (admin only)."""
    holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Holiday not found"
        )
    
    if holiday_update.date and db.query(Holiday).filter(
        Holiday.date == holiday_update.date, Holiday.is_active.is_(True), Holiday.id != holiday_id
    ).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Holiday already exists for this date"
        )

    for field, value in _drop_nulls(
        holiday_update.model_dump(exclude_unset=True), ("description",)
    ).items():
        setattr(holiday, field, value)
    
    db.commit()
    db.refresh(holiday)
    
    return holiday


@router.delete("/holidays/{holiday_id}")
def delete_holiday(
    holiday_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin)
):
    """Delete a holiday (admin only)."""
    holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Holiday not found"
        )
    
    holiday.is_active = False
    db.commit()
    
    return {"message": "Holiday deleted successfully"}
