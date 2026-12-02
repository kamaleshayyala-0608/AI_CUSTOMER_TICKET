from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.services.sla_service import SLAService, AIAnalyticsService
from app.repositories.sla import SLARuleRepository, SLARecordRepository
from app.models import SLARule
from app.schemas.sla import SLARuleCreate, SLARuleOut, SLARuleUpdate, SLARecordOut
from uuid import UUID, uuid4

router = APIRouter()


@router.get("/rules", response_model=list[SLARuleOut], dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def list_rules(db: Session = Depends(get_db)):
    return SLARuleRepository(db).get_all()


@router.post("/rules", response_model=SLARuleOut, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_role(["Administrator"]))])
def create_rule(rule_in: SLARuleCreate, db: Session = Depends(get_db)):
    rule = SLARule(
        id=uuid4(), priority_id=UUID(rule_in.priority_id),
        response_target_minutes=rule_in.response_target_minutes,
        resolution_target_minutes=rule_in.resolution_target_minutes,
        escalation_threshold_minutes=rule_in.escalation_threshold_minutes,
    )
    return SLARuleRepository(db).create(rule)


@router.patch("/rules/{rule_id}", response_model=SLARuleOut,
              dependencies=[Depends(require_role(["Administrator"]))])
def update_rule(rule_id: str, rule_in: SLARuleUpdate, db: Session = Depends(get_db)):
    repo = SLARuleRepository(db)
    rule = repo.get_by_id(UUID(rule_id))
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    for field, value in rule_in.model_dump(exclude_unset=True).items():
        setattr(rule, field, value)
    return repo.update(rule)


@router.post("/evaluate", dependencies=[Depends(require_role(["Administrator", "Manager"]))])
def evaluate_sla(db: Session = Depends(get_db)):
    return SLAService(db).evaluate_all()


@router.get("/at-risk", response_model=list[SLARecordOut], dependencies=[Depends(require_role(["Administrator", "Manager", "Agent"]))])
def at_risk(db: Session = Depends(get_db)):
    return SLAService(db).get_at_risk()


@router.get("/breached", response_model=list[SLARecordOut], dependencies=[Depends(require_role(["Administrator", "Manager", "Agent"]))])
def breached(db: Session = Depends(get_db)):
    return SLAService(db).get_breached()
