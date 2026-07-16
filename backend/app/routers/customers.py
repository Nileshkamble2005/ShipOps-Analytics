from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List
from backend.app.database import get_db
from backend.app.models.customer import Customer
from backend.app.models.audit import AuditLog
from backend.app.schemas.customer import CustomerCreate, CustomerUpdate, CustomerOut
from backend.app.services.auth_service import get_current_user, check_admin_role
from backend.app.models.user import User

router = APIRouter(prefix="/customers", tags=["Customer Management"])

@router.get("", response_model=List[CustomerOut])
def get_customers(
    search: str = Query(None, description="Search by company name, contact person, or email"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Customer)
    if search:
        query = query.filter(
            Customer.company_name.ilike(f"%{search}%") |
            Customer.contact_person.ilike(f"%{search}%") |
            Customer.email.ilike(f"%{search}%")
        )
    return query.offset(skip).limit(limit).all()

@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    customer_in: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    # Count current customers to generate CUST-XXXX sequence
    count = db.query(Customer).count()
    cust_id = f"CUST-{1000 + count + 1}"
    
    # Check for uniqueness
    if db.query(Customer).filter(Customer.company_name == customer_in.company_name).first():
        raise HTTPException(status_code=400, detail="Company name already exists")
    if db.query(Customer).filter(Customer.email == customer_in.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
        
    customer = Customer(
        id=cust_id,
        **customer_in.dict()
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Create Customer",
        module="Customers",
        details=f"Created customer '{customer.company_name}' with ID '{customer.id}'."
    )
    db.add(audit)
    db.commit()
    
    return customer

@router.get("/{id}", response_model=CustomerOut)
def get_customer(
    id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    customer = db.query(Customer).filter(Customer.id == id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer

@router.put("/{id}", response_model=CustomerOut)
def update_customer(
    id: str,
    customer_in: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    customer = db.query(Customer).filter(Customer.id == id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
        
    update_data = customer_in.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(customer, key, value)
        
    db.commit()
    db.refresh(customer)
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Update Customer",
        module="Customers",
        details=f"Updated customer details for '{customer.company_name}' ({customer.id})."
    )
    db.add(audit)
    db.commit()
    
    return customer

@router.delete("/{id}")
def delete_customer(
    id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_admin_role)
):
    customer = db.query(Customer).filter(Customer.id == id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
        
    db.delete(customer)
    db.commit()
    
    # Log Audit
    audit = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="Delete Customer",
        module="Customers",
        details=f"Deleted customer '{customer.company_name}' with ID '{id}'."
    )
    db.add(audit)
    db.commit()
    
    return {"message": f"Customer '{id}' deleted successfully."}
