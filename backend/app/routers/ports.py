from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List
from backend.app.database import get_db
from backend.app.models.port import Port
from backend.app.models.audit import AuditLog
from backend.app.schemas.port import PortCreate, PortOut
from backend.app.services.auth_service import get_current_user, check_admin_role
from backend.app.models.user import User

router = APIRouter(prefix="/ports", tags=["Port Management"])

@router.get("", response_model=List[PortOut])
def get_ports(
    search: str = Query(None, description="Search by port name, country or code"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Port)
    if search:
        query = query.filter(
            Port.port_code.ilike(f"%{search}%") |
            Port.port_name.ilike(f"%{search}%") |
            Port.country.ilike(f"%{search}%")
        )
    return query.all()

@router.post("", response_model=PortOut, status_code=status.HTTP_201_CREATED)
def create_port(
    port_in: PortCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    # Ensure port code is uppercase
    port_in.port_code = port_in.port_code.upper()
    if len(port_in.port_code) != 5:
        raise HTTPException(status_code=400, detail="Port code must be exactly 5 characters (UN/LOCODE format)")
        
    existing_port = db.query(Port).filter(Port.port_code == port_in.port_code).first()
    if existing_port:
        raise HTTPException(status_code=400, detail=f"Port with code '{port_in.port_code}' already exists")
        
    port = Port(**port_in.dict())
    db.add(port)
    db.commit()
    db.refresh(port)
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Create Port",
        module="Ports",
        details=f"Created port '{port.port_name}' ({port.port_code}) in {port.country}."
    )
    db.add(audit)
    db.commit()
    
    return port

@router.get("/{code}", response_model=PortOut)
def get_port(
    code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    port = db.query(Port).filter(Port.port_code == code.upper()).first()
    if not port:
        raise HTTPException(status_code=404, detail="Port not found")
    return port

@router.delete("/{code}")
def delete_port(
    code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    port = db.query(Port).filter(Port.port_code == code.upper()).first()
    if not port:
        raise HTTPException(status_code=404, detail="Port not found")
        
    db.delete(port)
    db.commit()
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Delete Port",
        module="Ports",
        details=f"Deleted port '{port.port_name}' with code '{code.upper()}'."
    )
    db.add(audit)
    db.commit()
    
    return {"message": f"Port '{code.upper()}' deleted successfully."}
