from pydantic import BaseModel
from typing import Optional
from decimal import Decimal

class ContainerBase(BaseModel):
    container_number: str
    container_type: str
    capacity: Decimal
    current_location: str
    availability: bool = True
    assigned_shipment_id: Optional[str] = None

class ContainerCreate(ContainerBase):
    pass

class ContainerUpdate(BaseModel):
    container_type: Optional[str] = None
    capacity: Optional[Decimal] = None
    current_location: Optional[str] = None
    availability: Optional[bool] = None
    assigned_shipment_id: Optional[str] = None

class ContainerOut(ContainerBase):
    class Config:
        from_attributes = True
