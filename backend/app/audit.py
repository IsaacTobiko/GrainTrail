from sqlalchemy.orm import Session

from app.models import AuditLog


def record(
    db: Session,
    actor_id,
    action: str,
    entity: str,
    entity_id,
    detail: str | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            detail=detail,
        )
    )