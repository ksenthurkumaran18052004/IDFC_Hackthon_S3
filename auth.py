import jwt
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from config import Config
from models import User, UserRole
from database import get_database
import logging

logger = logging.getLogger(__name__)

# Password hashing - using SHA256 with salt instead of bcrypt
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

# JWT token security
security = HTTPBearer()

class AuthManager:
    def __init__(self):
        self.secret_key = Config.SECRET_KEY
        self.algorithm = Config.ALGORITHM
        self.access_token_expire_minutes = Config.ACCESS_TOKEN_EXPIRE_MINUTES
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """Generate password hash."""
        return pwd_context.hash(password)
    
    def create_access_token(self, data: Dict[str, Any]) -> str:
        """Create JWT access token."""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        to_encode.update({"exp": expire})
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify JWT token and return payload."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired"
            )
        except jwt.JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
    
    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password."""
        try:
            db = get_database()
            user_data = await db.users.find_one({"email": email})
            
            if not user_data:
                return None
            
            if not self.verify_password(password, user_data["password_hash"]):
                return None
            
            return User(**user_data)
            
        except Exception as e:
            logger.error(f"Error authenticating user: {e}")
            return None
    
    async def get_current_user(self, credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
        """Get current authenticated user from token."""
        try:
            token = credentials.credentials
            payload = self.verify_token(token)
            user_id = payload.get("sub")
            
            if user_id is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication credentials"
                )
            
            db = get_database()
            user_data = await db.users.find_one({"_id": user_id})
            
            if user_data is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found"
                )
            
            return User(**user_data)
            
        except Exception as e:
            logger.error(f"Error getting current user: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
    
    def require_role(self, required_role: UserRole):
        """Decorator to require specific user role."""
        def role_checker(current_user: User = Depends(get_current_user)):
            if current_user.role != required_role:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )
            return current_user
        return role_checker
    
    def require_roles(self, required_roles: list[UserRole]):
        """Decorator to require one of several user roles."""
        def role_checker(current_user: User = Depends(get_current_user)):
            if current_user.role not in required_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions"
                )
            return current_user
        return role_checker

# Global auth manager instance
auth_manager = AuthManager()

# Dependency functions
async def get_current_user() -> User:
    """Get current authenticated user."""
    return await auth_manager.get_current_user()

def require_admin():
    """Require admin role."""
    return auth_manager.require_role(UserRole.ADMIN)

def require_agent():
    """Require agent role."""
    return auth_manager.require_role(UserRole.AGENT)

def require_admin_or_supervisor():
    """Require admin or supervisor role."""
    return auth_manager.require_roles([UserRole.ADMIN, UserRole.SUPERVISOR])

def require_agent_or_above():
    """Require agent role or above."""
    return auth_manager.require_roles([UserRole.AGENT, UserRole.SUPERVISOR, UserRole.ADMIN])
