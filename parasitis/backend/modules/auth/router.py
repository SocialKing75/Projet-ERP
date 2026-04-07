"""
Authentication router
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel
import jwt

from backend.config import settings
from backend.common import get_logger

logger = get_logger("chef.auth.router")

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# Fixed credentials
VALID_USERNAME = "coucou"
VALID_PASSWORD = "coucou"
SECRET_KEY = "chef-orchestre-secret-key"
ALGORITHM = "HS256"

# Error messages
INVALID_CREDENTIALS_MSG = "Invalid authentication credentials"
INVALID_CREDS_FR_MSG = "Identifiants invalides"
BEARER_PREFIX = "Bearer "


class LoginRequest(BaseModel):
    """Login request body"""
    username: str
    password: str


class LoginResponse(BaseModel):
    """Login response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserInfo(BaseModel):
    """User information"""
    username: str
    email: str
    role: str


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    """Create JWT token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=24)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(authorization: Optional[str] = Header(None)) -> dict:
    """Verify JWT token from Authorization header"""
    if not authorization or not authorization.startswith(BEARER_PREFIX):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDENTIALS_MSG,
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = authorization.split(" ")[1]
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=INVALID_CREDENTIALS_MSG,
                headers={"WWW-Authenticate": "Bearer"},
            )
        return payload
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDENTIALS_MSG,
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Login endpoint"""
    logger.info(f"Login attempt: {request.username}")
    
    # Verify credentials against fixed values
    if request.username != VALID_USERNAME or request.password != VALID_PASSWORD:
        logger.warning(f"Invalid credentials for user: {request.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDS_FR_MSG
        )
    
    # Create token
    access_token = create_access_token(
        data={"sub": request.username},
        expires_delta=timedelta(hours=24)
    )
    
    logger.info(f"User logged in: {request.username}")
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=86400  # 24 hours in seconds
    )


@router.get("/me", response_model=UserInfo)
async def get_current_user(payload: dict = Depends(verify_token)):
    """Get current user information"""
    username = payload.get("sub")
    
    return UserInfo(
        username=username,
        email=f"{username}@chef-orchestre.local",
        role="admin"
    )
