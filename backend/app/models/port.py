from sqlalchemy import Column, String
from backend.app.database import Base

class Port(Base):
    __tablename__ = "ports"
    
    port_code = Column(String(5), primary_key=True, index=True)  # UN/LOCODE e.g. USLAX, SGSIN
    port_name = Column(String(100), nullable=False)
    country = Column(String(100), nullable=False)
