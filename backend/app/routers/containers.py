from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import pandas as pd
from io import BytesIO
from decimal import Decimal
from backend.app.database import get_db
from backend.app.models.container import Container
from backend.app.models.port import Port
from backend.app.models.audit import AuditLog
from backend.app.schemas.container import ContainerCreate, ContainerUpdate, ContainerOut
from backend.app.services.auth_service import get_current_user, check_admin_role
from backend.app.models.user import User

router = APIRouter(prefix="/containers", tags=["Container Management"])

@router.get("", response_model=List[ContainerOut])
def get_containers(
    search: str = Query(None, description="Search by container number or type"),
    available_only: bool = Query(None, description="Filter by availability"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Container)
    if search:
        query = query.filter(
            Container.container_number.ilike(f"%{search}%") |
            Container.container_type.ilike(f"%{search}%")
        )
    if available_only is not None:
        query = query.filter(Container.availability == available_only)
    return query.all()

@router.post("", response_model=ContainerOut, status_code=status.HTTP_201_CREATED)
def create_container(
    container_in: ContainerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    container_in.container_number = container_in.container_number.upper()
    if len(container_in.container_number) != 11:
        raise HTTPException(status_code=400, detail="Container number must be exactly 11 characters (BIC format e.g. MSCU1234567)")
        
    existing = db.query(Container).filter(Container.container_number == container_in.container_number).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Container '{container_in.container_number}' already exists")
        
    port = db.query(Port).filter(Port.port_code == container_in.current_location.upper()).first()
    if not port:
        raise HTTPException(status_code=400, detail=f"Port location '{container_in.current_location}' does not exist")
        
    container_in.current_location = container_in.current_location.upper()
    
    container = Container(**container_in.dict())
    db.add(container)
    db.commit()
    db.refresh(container)
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Create Container",
        module="Containers",
        details=f"Created container '{container.container_number}' of type '{container.container_type}' at port '{container.current_location}'."
    )
    db.add(audit)
    db.commit()
    
    return container

@router.post("/upload")
async def bulk_upload_containers(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    filename = file.filename.lower()
    if not (filename.endswith(".xlsx") or filename.endswith(".xls") or filename.endswith(".csv")):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an Excel (.xlsx/.xls) or CSV file.")
        
    contents = await file.read()
    
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(BytesIO(contents))
        else:
            df = pd.read_excel(BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse spreadsheet file: {e}")
        
    required_cols = ["Container Number", "Container Type", "Capacity", "Current Location"]
    col_mapping = {}
    
    # Simple column header matcher (checks case-insensitively and ignores leading/trailing whitespaces)
    for col in required_cols:
        matched = [c for c in df.columns if str(c).strip().lower() == col.lower()]
        if not matched:
            raise HTTPException(status_code=400, detail=f"Missing required column: '{col}'. Check your spreadsheet header.")
        col_mapping[col] = matched[0]
        
    success_count = 0
    errors = []
    
    for idx, row in df.iterrows():
        try:
            c_num = str(row[col_mapping["Container Number"]]).strip().upper()
            c_type = str(row[col_mapping["Container Type"]]).strip().upper()
            cap = Decimal(str(row[col_mapping["Capacity"]]).strip())
            loc = str(row[col_mapping["Current Location"]]).strip().upper()
            
            if len(c_num) != 11:
                errors.append(f"Row {idx+2}: Container number '{c_num}' must be 11 characters.")
                continue
                
            # Verify port location
            port = db.query(Port).filter(Port.port_code == loc).first()
            if not port:
                errors.append(f"Row {idx+2}: Port location '{loc}' is not registered in the system.")
                continue
                
            # Check if exists (upsert)
            existing = db.query(Container).filter(Container.container_number == c_num).first()
            if existing:
                existing.container_type = c_type
                existing.capacity = cap
                existing.current_location = loc
                # Do not modify availability or assigned shipment on upsert unless requested
            else:
                new_c = Container(
                    container_number=c_num,
                    container_type=c_type,
                    capacity=cap,
                    current_location=loc,
                    availability=True,
                    assigned_shipment_id=None
                )
                db.add(new_c)
            success_count += 1
        except Exception as row_err:
            errors.append(f"Row {idx+2}: Parsing error - {row_err}")
            
    db.commit()
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Bulk Import Containers",
        module="Containers",
        details=f"Bulk imported file '{file.filename}'. Successfully created/updated {success_count} containers."
    )
    db.add(audit)
    db.commit()
    
    return {
        "message": "Processed bulk container upload.",
        "success_count": success_count,
        "failed_count": len(errors),
        "errors": errors[:50]
    }

@router.get("/{number}", response_model=ContainerOut)
def get_container(
    number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    container = db.query(Container).filter(Container.container_number == number.upper()).first()
    if not container:
        raise HTTPException(status_code=404, detail="Container not found")
    return container

@router.put("/{number}", response_model=ContainerOut)
def update_container(
    number: str,
    container_in: ContainerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    container = db.query(Container).filter(Container.container_number == number.upper()).first()
    if not container:
        raise HTTPException(status_code=404, detail="Container not found")
        
    update_data = container_in.dict(exclude_unset=True)
    if "current_location" in update_data and update_data["current_location"]:
        loc = update_data["current_location"].upper()
        port = db.query(Port).filter(Port.port_code == loc).first()
        if not port:
            raise HTTPException(status_code=400, detail=f"Port location '{loc}' does not exist")
        update_data["current_location"] = loc
        
    for key, value in update_data.items():
        setattr(container, key, value)
        
    db.commit()
    db.refresh(container)
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Update Container",
        module="Containers",
        details=f"Updated details for container '{container.container_number}'."
    )
    db.add(audit)
    db.commit()
    
    return container

@router.delete("/{number}")
def delete_container(
    number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    container = db.query(Container).filter(Container.container_number == number.upper()).first()
    if not container:
        raise HTTPException(status_code=404, detail="Container not found")
        
    db.delete(container)
    db.commit()
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Delete Container",
        module="Containers",
        details=f"Deleted container '{number.upper()}'."
    )
    db.add(audit)
    db.commit()
    
    return {"message": f"Container '{number.upper()}' deleted successfully."}
