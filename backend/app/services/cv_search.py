"""Semantic CV search with ChromaDB.

PostgreSQL stays the source of truth; ChromaDB is only a search index over it. The index is brought
up to date before every search, so it never needs rebuilding by hand and can be deleted at any time.
Embeddings are computed locally (all-MiniLM-L6-v2): CV text is not sent to any outside service.
Names, contact details and salaries are never indexed.
"""
import hashlib
import logging
import threading

from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models import (
    Certification, Employee, EmployeeProject, EmployeeSkill, EmployeeTool, Project, WorkExperience,
)

logger = logging.getLogger("peoplehub.cv_search")

COLLECTION = "employee_cv"
MIN_SIMILARITY = 0.25  # cosine; below this the model sees no real relation
BATCH = 200

_lock = threading.Lock()  # one writer: ChromaDB's local store belongs to this process
_collection = None


class SearchUnavailable(Exception):
    """ChromaDB is not installed or cannot start here."""


def _embedder():
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    return DefaultEmbeddingFunction()


def _get_collection():
    """Open the index once per process. Imported lazily so the rest of the app runs without it."""
    global _collection
    if _collection is None:
        try:
            import chromadb
            from chromadb.config import Settings

            settings.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(
                path=str(settings.CHROMA_DIR), settings=Settings(anonymized_telemetry=False)
            )
            _collection = client.get_or_create_collection(
                COLLECTION, embedding_function=_embedder(), metadata={"hnsw:space": "cosine"}
            )
        except Exception as exc:  # ImportError, blocked native library, unwritable folder ...
            logger.exception("CV search could not start")
            raise SearchUnavailable("Search by description is not available on this server.") from exc
    return _collection


def cv_chunks(db: Session, employees: list[Employee]) -> dict[int, list[tuple[str, str]]]:
    """{employee id: [(label shown to HR, text to embed)]}.

    One short text per CV entry: the model reads about 250 words at most, and a specific entry
    matches a description better than a whole CV blended into one vector.
    """
    ids = [e.id for e in employees]
    out: dict[int, list[tuple[str, str]]] = {e.id: [] for e in employees}

    def add(employee_id: int, kind: str, label: str, text: str) -> None:
        if text.strip():
            out[employee_id].append((f"{kind}: {label}", text.strip()))

    for e in employees:
        if e.designation:
            add(e.id, "Role", e.designation, e.designation)
        if e.summary:
            add(e.id, "Summary", e.summary[:80], e.summary)
    for link in db.query(EmployeeSkill).options(joinedload(EmployeeSkill.skill)).filter(EmployeeSkill.employee_id.in_(ids)):
        add(link.employee_id, "Skill", link.skill.name, link.skill.name)
    for link in db.query(EmployeeTool).options(joinedload(EmployeeTool.tool)).filter(EmployeeTool.employee_id.in_(ids)):
        add(link.employee_id, "Tool", link.tool.name, link.tool.name)
    for job in db.query(WorkExperience).filter(WorkExperience.employee_id.in_(ids)):
        add(job.employee_id, "Experience", f"{job.designation}, {job.company_name}",
            f"{job.designation} at {job.company_name}. {job.description or ''}")
    for cert in db.query(Certification).filter(Certification.employee_id.in_(ids)):
        add(cert.employee_id, "Certification", cert.name, f"{cert.name}, {cert.issuing_organization}")
    projects = (
        db.query(EmployeeProject)
        .join(Project)
        .options(joinedload(EmployeeProject.project))
        .filter(EmployeeProject.employee_id.in_(ids), Project.is_active.is_(True))
    )
    for link in projects:
        p = link.project
        add(link.employee_id, "Project", p.name,
            f"{p.name}. {p.description or ''} {link.role or ''} {link.responsibilities or ''}")
    return out


def _sync(collection, chunks: dict[int, list[tuple[str, str]]]) -> None:
    """Make the index match the database; unchanged entries are not embedded again."""
    wanted = {}
    for employee_id, entries in chunks.items():
        for label, text in entries:
            digest = hashlib.sha256(f"{label}\0{text}".encode()).hexdigest()[:24]
            wanted[f"{employee_id}:{digest}"] = (employee_id, label, text)
    present = set(collection.get(include=[])["ids"])
    stale = list(present - wanted.keys())
    new = list(wanted.keys() - present)
    for i in range(0, len(stale), BATCH):
        collection.delete(ids=stale[i:i + BATCH])
    for i in range(0, len(new), BATCH):
        part = new[i:i + BATCH]
        collection.add(
            ids=part,
            documents=[wanted[k][2] for k in part],
            metadatas=[{"employee_id": wanted[k][0], "label": wanted[k][1]} for k in part],
        )


def search(db: Session, employees: list[Employee], query: str, limit: int) -> list[dict]:
    """Employees whose CV is closest in meaning to the description, best first."""
    chunks = cv_chunks(db, employees)
    with _lock:
        collection = _get_collection()
        try:
            _sync(collection, chunks)
            total = collection.count()
            if not total:
                return []
            # All entries: one person can own many of the closest ones and must not hide the others.
            found = collection.query(
                query_texts=[query], n_results=total, include=["metadatas", "distances"]
            )
        except Exception as exc:
            logger.exception("CV search failed")
            raise SearchUnavailable("Search by description failed. Please try again.") from exc

    best: dict[int, dict] = {}
    for meta, distance in zip(found["metadatas"][0], found["distances"][0]):
        similarity = 1 - distance
        if similarity < MIN_SIMILARITY:
            continue
        hit = best.setdefault(
            meta["employee_id"],
            {"employee_id": meta["employee_id"], "similarity": round(similarity * 100, 1), "matched_on": []},
        )  # results arrive closest first, so the first entry sets the score
        if len(hit["matched_on"]) < 3:
            hit["matched_on"].append(meta["label"])
    return sorted(best.values(), key=lambda h: h["similarity"], reverse=True)[:limit]
