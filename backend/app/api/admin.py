from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.repositories.user import UserRepository
from app.repositories.ai import AuditLogRepository
from app.models import AuditLog, User
from app.schemas.admin import AuditLogOut
from uuid import UUID, uuid4

router = APIRouter()


@router.get("/audit-logs", response_model=list[AuditLogOut],
            dependencies=[Depends(require_role(["Administrator"]))])
def list_audit_logs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return AuditLogRepository(db).get_all(skip, limit)


@router.post("/audit-logs", response_model=dict,
             dependencies=[Depends(require_role(["Administrator"]))])
def create_audit_log(action: str, entity_type: str, entity_id: str = None, metadata: str = None,
                     current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    import json
    log = AuditLog(
        id=uuid4(), user_id=current_user.id, action=action, entity_type=entity_type,
        entity_id=entity_id, metadata_=json.loads(metadata) if metadata else None,
    )
    AuditLogRepository(db).create(log)
    return {"message": "Audit log recorded"}
