from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.services.notification_service import NotificationService
from app.repositories.ai import NotificationRepository
from app.schemas.notifications import NotificationOut, NotificationCreate, NotificationMarkRead
from uuid import UUID

router = APIRouter()


@router.get("/", response_model=list[NotificationOut],
            dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def list_notifications(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    # Simplified: notifications for the user (or customer if no user linkage)
    return NotificationRepository(db).get_for_user(current_user.id)


@router.post("/mark-read", dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))])
def mark_read(mark: NotificationMarkRead, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    ids = [UUID(nid) for nid in mark.notification_ids]
    count = NotificationRepository(db).mark_read(ids)
    return {"marked": count}


@router.post("/", response_model=NotificationOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def create_notification(n: NotificationCreate, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    svc = NotificationService(db)
    return svc.create(user_id=n.user_id, customer_id=n.customer_id, type=n.type, title=n.title, content=n.content)
