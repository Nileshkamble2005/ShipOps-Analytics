from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from backend.app.database import Base

class Shipment(Base):
    __tablename__ = "shipments"
    
    shipment_id = Column(String(50), primary_key=True, index=True)  # SH-10001
    booking_number = Column(String(50), unique=True, index=True, nullable=False)  # BKN12345678
    customer_id = Column(String(50), ForeignKey("customers.id"), nullable=False)
    origin_port_code = Column(String(5), ForeignKey("ports.port_code"), nullable=False)
    destination_port_code = Column(String(5), ForeignKey("ports.port_code"), nullable=False)
    cargo_type = Column(String(50), nullable=False)  # General, Hazardous, Reefer, Liquid
    weight = Column(Numeric(10, 2), nullable=False)  # in MT
    container_number = Column(String(11), ForeignKey("containers.container_number"), nullable=True)
    etd = Column(DateTime, nullable=False)
    eta = Column(DateTime, nullable=False)
    vessel_name = Column(String(100), nullable=False)
    status = Column(String(50), default="Booked", nullable=False)  # Booked, In Transit, At Port, Customs Clearance, Delivered, Delayed, Cancelled
    freight_charges = Column(Numeric(10, 2), nullable=False)
    created_at = Column(DateTime, default=func.now())
    
    customer = relationship("Customer", foreign_keys=[customer_id])
    origin_port = relationship("Port", foreign_keys=[origin_port_code])
    destination_port = relationship("Port", foreign_keys=[destination_port_code])
    container = relationship("Container", foreign_keys=[container_number])
