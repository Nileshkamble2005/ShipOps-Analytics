from pydantic import BaseModel, EmailStr
from typing import Optional

class CustomerBase(BaseModel):
    company_name: str
    contact_person: str
    email: EmailStr
    phone: str
    address: str
    gst_number: str

class CustomerCreate(CustomerBase):
    pass

class CustomerUpdate(BaseModel):
    company_name: Optional[str] = None
    contact_person: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    gst_number: Optional[str] = None

class CustomerOut(CustomerBase):
    id: str

    class Config:
        from_attributes = True
