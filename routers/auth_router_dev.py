from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid

from models import User, UserRole
from database import get_database

router = APIRouter()

class UserCreate(BaseModel):
    email: str
    password: str
    first_name: str
    last_name: str
    role: UserRole
    phone: Optional[str] = None
    department: Optional[str] = None

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    role: UserRole
    phone: Optional[str] = None
    department: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: UserResponse

@router.get("/users", response_model=List[Dict[str, Any]])
async def get_all_users():
    """Get all users - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        users = await db.users.find({}).to_list(length=1000)
        
        # Enrich user data
        enriched_users = []
        for user in users:
            user_data = {
                "id": user["id"],
                "email": user["email"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
                "role": user["role"],
                "is_active": user["is_active"],
                "created_at": user["created_at"],
                "last_login": user.get("last_login")
            }
            enriched_users.append(user_data)
        
        return enriched_users
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch users: {str(e)}"
        )

@router.post("/register", response_model=UserResponse)
async def register_user(user_data: UserCreate):
    """Register a new user - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        # Check if user already exists
        existing_user = await db.users.find_one({"email": user_data.email})
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
        
        # Create new user
        user_id = str(uuid.uuid4())
        
        new_user = {
            "id": user_id,
            "email": user_data.email,
            "first_name": user_data.first_name,
            "last_name": user_data.last_name,
            "role": user_data.role,
            "phone": user_data.phone,
            "department": user_data.department,
            "is_active": True,
            "created_at": datetime.now().isoformat(),
            "last_login": None
        }
        
        # Insert user into database
        await db.users.insert_one(new_user)
        
        # Return user without password
        user_response = UserResponse(**new_user)
        return user_response
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register user: {str(e)}"
        )

@router.post("/login", response_model=TokenResponse)
async def login_user(user_credentials: UserLogin):
    """Login user and return access token - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        # Find user by email
        user_data = await db.users.find_one({"email": user_credentials.email})
        
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        # For dev mode, accept any password
        # In production, you would verify the password hash
        
        # Create mock token
        mock_token = "dev_token_" + str(uuid.uuid4())
        
        # Update last login
        await db.users.update_one(
            {"email": user_credentials.email},
            {"$set": {"last_login": datetime.now().isoformat()}}
        )
        
        # Return mock token response
        token_response = TokenResponse(
            access_token=mock_token,
            token_type="bearer",
            expires_in=3600,
            user=UserResponse(**user_data)
        )
        
        return token_response
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to login: {str(e)}"
        )
