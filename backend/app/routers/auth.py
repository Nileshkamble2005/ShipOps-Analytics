from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.orm import Session
from datetime import timedelta
from backend.app.database import get_db
from backend.app.config import settings
from backend.app.models.user import User
from backend.app.models.audit import AuditLog
from backend.app.schemas.auth import UserRegister, UserLogin, Token, UserOut, ForgotPasswordRequest
from backend.app.services.auth_service import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    get_current_user
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut)
def register(user_in: UserRegister, db: Session = Depends(get_db)):
    # Check if username exists
    existing_user = db.query(User).filter(User.username == user_in.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
        
    # Check if email exists
    existing_email = db.query(User).filter(User.email == user_in.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
        
    # Create user
    hashed_pass = get_password_hash(user_in.password)
    user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hashed_pass,
        role=user_in.role
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Audit log
    audit_entry = AuditLog(
        user_id=None,
        username="System",
        action="User Registered",
        module="Auth",
        details=f"New user '{user.username}' registered with role '{user.role}'."
    )
    db.add(audit_entry)
    db.commit()
    
    return user

@router.post("/login", response_model=Token)
def login(response: Response, user_in: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == user_in.username).first()
    if not user or not verify_password(user_in.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    # Create token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role}, 
        expires_delta=access_token_expires
    )
    
    # Set HTTP-only Cookie for frontend usage
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=False  # Set to True in production with HTTPS
    )
    
    # Log Audit
    audit_entry = AuditLog(
        user_id=user.id,
        username=user.username,
        action="User Logged In",
        module="Auth",
        details=f"User '{user.username}' successfully logged in."
    )
    db.add(audit_entry)
    db.commit()
    
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "role": user.role, 
        "username": user.username
    }

@router.post("/logout")
def logout(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Clear cookie on logout
    response.delete_cookie("access_token")
    
    audit_entry = AuditLog(
        user_id=current_user.id,
        username=current_user.username,
        action="User Logged Out",
        module="Auth",
        details=f"User '{current_user.username}' logged out."
    )
    db.add(audit_entry)
    db.commit()
    
    return {"message": "Successfully logged out"}

@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user:
        # Avoid user enumeration - return success anyway
        return {"message": "If this email is registered, a password reset link has been sent."}
        
    # Simulate email sending
    audit_entry = AuditLog(
        user_id=user.id,
        username=user.username,
        action="Password Reset Requested",
        module="Auth",
        details=f"Password reset link requested for '{user.email}'."
    )
    db.add(audit_entry)
    db.commit()
    
    return {"message": "If this email is registered, a password reset link has been sent."}

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
