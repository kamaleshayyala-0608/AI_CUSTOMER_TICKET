from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session
from app.models import SLARule, SLARecord


class SLARuleRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, rule_id: UUID) -> Optional[SLARule]:
        return self.db.query(SLARule).filter(SLARule.id == rule_id).first()

    def get_by_priority(self, priority_id: UUID) -> Optional[SLARule]:
        return self.db.query(SLARule).filter(SLARule.priority_id == priority_id, SLARule.is_active == True).first()  # noqa

    def get_all(self, skip: int = 0, limit: int = 100) -> List[SLARule]:
        return self.db.query(SLARule).offset(skip).limit(limit).all()

    def create(self, rule: SLARule) -> SLARule:
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def update(self, rule: SLARule) -> SLARule:
        self.db.commit()
        self.db.refresh(rule)
        return rule


class SLARecordRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_ticket(self, ticket_id: UUID) -> Optional[SLARecord]:
        return self.db.query(SLARecord).filter(SLARecord.ticket_id == ticket_id).first()

    def create(self, record: SLARecord) -> SLARecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def update(self, record: SLARecord) -> SLARecord:
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_by_status(self, status: str) -> List[SLARecord]:
        return self.db.query(SLARecord).filter(SLARecord.sla_status == status).all()

    def get_all(self, skip: int = 0, limit: int = 10000) -> List[SLARecord]:
        return self.db.query(SLARecord).offset(skip).limit(limit).all()
