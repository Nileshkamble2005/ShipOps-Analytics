from pydantic import BaseModel

class PortBase(BaseModel):
    port_code: str
    port_name: str
    country: str

class PortCreate(PortBase):
    pass

class PortOut(PortBase):
    class Config:
        from_attributes = True
