from sqlalchemy import Column, String
from backend.app.database import Base

class Customer(Base):
    __tablename__ = "customers"
    
    id = Column(String(50), primary_key=True, index=True)  # Format: CUST-XXXX
    company_name = Column(String(200), unique=True, index=True, nullable=False)
    contact_person = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    phone = Column(String(50), nullable=False)
    address = Column(String(500), nullable=False)
    gst_number = Column(String(50), nullable=False)
