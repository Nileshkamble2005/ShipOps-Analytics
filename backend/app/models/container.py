from sqlalchemy import Column, String, Numeric, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from backend.app.database import Base

class Container(Base):
    __tablename__ = "containers"
    
    container_number = Column(String(11), primary_key=True, index=True)  # BIC format e.g. MSCU1234567
    container_type = Column(String(20), nullable=False)  # 20GP, 40GP, 40HC, 20RF, 40RF
    capacity = Column(Numeric(10, 2), nullable=False)  # Capacity in Metric Tons
    current_location = Column(String(5), ForeignKey("ports.port_code"), nullable=False)
    availability = Column(Boolean, default=True, nullable=False)
    assigned_shipment_id = Column(String(50), nullable=True)  # Loose reference to Shipment to avoid circular FK
    
    port = relationship("Port", foreign_keys=[current_location])
