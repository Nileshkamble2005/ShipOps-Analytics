from sqlalchemy import Column, Integer, String, DateTime, func
from backend.app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default="Operations Executive", nullable=False)  # 'Admin' or 'Operations Executive'
    created_at = Column(DateTime, default=func.now())
