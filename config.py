import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# Database Configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "banking_cx")
USE_LOCAL_DATABASE = os.getenv("USE_LOCAL_DATABASE", "False").lower() == "true"
LOCAL_DATABASE_PATH = os.getenv("LOCAL_DATABASE_PATH", "data")

# AI Model Configuration
USE_TINYLLAMA = os.getenv("USE_TINYLLAMA", "True").lower() == "true"
TINYLLAMA_LOCAL_PATH = os.getenv("TINYLLAMA_LOCAL_PATH", "tinyllama_model")
TINYLLAMA_DEVICE = os.getenv("TINYLLAMA_DEVICE", "cpu")
TINYLLAMA_MAX_TOKENS = int(os.getenv("TINYLLAMA_MAX_TOKENS", "512"))
TINYLLAMA_TEMPERATURE = float(os.getenv("TINYLLAMA_TEMPERATURE", "0.7"))

# Security Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here-change-in-production")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
ALGORITHM = "HS256"  # JWT algorithm

# Server Configuration
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

# File Upload Configuration
UPLOAD_DIR = BASE_DIR / "uploads"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Logging Configuration
LOG_DIR = BASE_DIR / "logs"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Frontend Configuration
FRONTEND_DIR = BASE_DIR / "frontend"

# Create a Config class for backward compatibility
class Config:
    SECRET_KEY = SECRET_KEY
    ALGORITHM = ALGORITHM
    ACCESS_TOKEN_EXPIRE_MINUTES = ACCESS_TOKEN_EXPIRE_MINUTES
    MONGODB_URL = MONGODB_URL
    DATABASE_NAME = DATABASE_NAME
    USE_LOCAL_DATABASE = USE_LOCAL_DATABASE
    DEBUG = DEBUG
    HOST = HOST
    PORT = PORT
    USE_TINYLLAMA = USE_TINYLLAMA
    TINYLLAMA_LOCAL_PATH = TINYLLAMA_LOCAL_PATH
    TINYLLAMA_DEVICE = TINYLLAMA_DEVICE
    TINYLLAMA_MAX_TOKENS = TINYLLAMA_MAX_TOKENS
    TINYLLAMA_TEMPERATURE = TINYLLAMA_TEMPERATURE
