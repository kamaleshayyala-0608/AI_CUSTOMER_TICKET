import asyncio
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token, get_current_user, require_role
from app.models import User
from app.repositories.ai import NotificationRepository
from app.repositories.customer import CustomerRepository
from app.schemas.notifications import (
    NotificationCreate,
    NotificationMarkRead,
    NotificationOut,
    UnreadCountOut,
)
from app.services.notification_service import NotificationService
from app.services.websocket_manager import notification_manager

router = APIRouter()


def _customer_ids(db: Session, user: User) -> List[UUID]:
    if not user.role or user.role.name != "Customer":
        return []
    customer = CustomerRepository(db).get_by_user_id(user.id)
    return [customer.id] if customer else []


def _parse_ids(notification_ids: List[str]) -> List[UUID]:
    try:
        return [UUID(notification_id) for notification_id in notification_ids]
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid notification id") from exc


@router.get(
    "/",
    response_model=list[NotificationOut],
    dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))],
)
def list_notifications(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    customer_ids = _customer_ids(db, current_user)
    return NotificationRepository(db).get_for_user(
        current_user.id, customer_ids, skip=skip, limit=limit
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountOut,
    dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))],
)
def unread_count(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    customer_ids = _customer_ids(db, current_user)
    count = NotificationRepository(db).get_unread_count(current_user.id, customer_ids)
    return {"count": count}


@router.post(
    "/mark-read",
    dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))],
)
def mark_read(
    mark: NotificationMarkRead,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ids = _parse_ids(mark.notification_ids)
    customer_ids = _customer_ids(db, current_user)
    count = NotificationRepository(db).mark_read(ids, current_user.id, customer_ids)
    return {"marked": count}


@router.patch(
    "/mark-all-read",
    dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))],
)
def mark_all_read(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    customer_ids = _customer_ids(db, current_user)
    count = NotificationRepository(db).mark_all_read(current_user.id, customer_ids)
    return {"marked": count}


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationOut,
    dependencies=[Depends(require_role(["Administrator", "Manager", "Agent", "Customer"]))],
)
def mark_one_read(
    notification_id: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        notification_uuid = UUID(notification_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found") from exc
    customer_ids = _customer_ids(db, current_user)
    repository = NotificationRepository(db)
    notification = repository.get_one_for_user(notification_uuid, current_user.id, customer_ids)
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    if not notification.is_read:
        repository.mark_read([notification_uuid], current_user.id, customer_ids)
        db.refresh(notification)
    return notification


@router.post(
    "/",
    response_model=NotificationOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(["Administrator", "Manager"]))],
)
def create_notification(
    n: NotificationCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ticket_id = UUID(n.ticket_id) if n.ticket_id else None
    if n.ticket_id and not ticket_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid ticket id")
    user_id = UUID(n.user_id) if n.user_id else None
    if n.user_id and not user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user id")
    customer_id = UUID(n.customer_id) if n.customer_id else None
    if n.customer_id and not customer_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid customer id")
    return NotificationService(db).create(
        user_id=user_id,
        customer_id=customer_id,
        ticket_id=ticket_id,
        type=n.type,
        title=n.title,
        content=n.content,
    )


@router.websocket("/ws")
async def notifications_ws(
    websocket: WebSocket,
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    await websocket.accept()
    user_id = None
    try:
        if not token:
            data = await websocket.receive_json()
            token = data.get("token") or data.get("access_token")
        payload = decode_access_token(token) if token else None
        if not payload:
            await websocket.send_json({"type": "error", "detail": "Invalid token"})
            await websocket.close(code=4401)
            return
        try:
            user_id = UUID(payload["sub"])
        except (KeyError, ValueError, TypeError):
            await websocket.send_json({"type": "error", "detail": "Invalid token"})
            await websocket.close(code=4401)
            return
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            await websocket.send_json({"type": "error", "detail": "Unauthorized"})
            await websocket.close(code=4401)
            return

        notification_manager.bind_loop(asyncio.get_running_loop())
        await notification_manager.connect(user.id, websocket)
        customer_ids = _customer_ids(db, user)
        unread = NotificationRepository(db).get_unread_count(user.id, customer_ids)
        await websocket.send_json({"type": "connected", "unread_count": unread})

        while True:
            data = await websocket.receive_json()
            if data.get("type") == "ping":
                await websocket.send_json({
                    "type": "pong",
                    "unread_count": NotificationRepository(db).get_unread_count(user.id, customer_ids),
                })
            elif data.get("type") == "mark_all_read":
                customer_ids = _customer_ids(db, user)
                count = NotificationRepository(db).mark_all_read(user.id, customer_ids)
                await websocket.send_json({
                    "type": "marked_all_read",
                    "count": count,
                    "unread_count": NotificationRepository(db).get_unread_count(user.id, customer_ids),
                })
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        if user_id is not None:
            notification_manager.disconnect(user_id, websocket)
        db.close()