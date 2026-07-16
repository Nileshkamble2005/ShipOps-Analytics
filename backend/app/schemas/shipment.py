from pydantic import BaseModel
from typing import Optional
from decimal import Decimal
from datetime import datetime

class ShipmentBase(BaseModel):
    booking_number: str
    customer_id: str
    origin_port_code: str
    destination_port_code: str
    cargo_type: str
    weight: Decimal
    container_number: Optional[str] = None
    etd: datetime
    eta: datetime
    vessel_name: str
    status: str = "Booked"
    freight_charges: Decimal

class ShipmentCreate(ShipmentBase):
    pass

class ShipmentUpdate(BaseModel):
    booking_number: Optional[str] = None
    customer_id: Optional[str] = None
    origin_port_code: Optional[str] = None
    destination_port_code: Optional[str] = None
    cargo_type: Optional[str] = None
    weight: Optional[Decimal] = None
    container_number: Optional[str] = None
    etd: Optional[datetime] = None
    eta: Optional[datetime] = None
    vessel_name: Optional[str] = None
    status: Optional[str] = None
    freight_charges: Optional[Decimal] = None

class ShipmentOut(ShipmentBase):
    shipment_id: str
    created_at: datetime

    class Config:
        from_attributes = True

class ShipmentDetailOut(ShipmentOut):
    customer_name: Optional[str] = None
    origin_port_name: Optional[str] = None
    destination_port_name: Optional[str] = None
    origin_country: Optional[str] = None
    destination_country: Optional[str] = None
