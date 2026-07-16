from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List
from backend.app.database import get_db
from backend.app.models.audit import AuditLog
from backend.app.schemas.audit import AuditLogOut
from backend.app.services.auth_service import check_admin_role
from backend.app.models.user import User

router = APIRouter(prefix="/audit", tags=["System Audit Logs"])

@router.get("", response_model=List[AuditLogOut])
def get_audit_logs(
    limit: int = Query(100, description="Number of logs to retrieve"),
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
