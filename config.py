import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # MongoDB Configuration
    MONGODB_URL = "mongodb://localhost:27017"
    DATABASE_NAME = "banking_cx"
    
    # LLM Configuration
    USE_TINYLLAMA = True  # Switch to use local TinyLlama instead of Azure
    TINYLLAMA_MODEL_ID = os.getenv("TINYLLAMA_MODEL_ID", "TinyLlama/TinyLlama-1.1B-Chat-v1.0")
    # Prefer local folder if present (relative to project root)
    TINYLLAMA_LOCAL_PATH = os.getenv("TINYLLAMA_LOCAL_PATH", "tinyllama_model")
    TINYLLAMA_DEVICE = os.getenv("TINYLLAMA_DEVICE", "cpu")  # "cuda" if GPU available
    TINYLLAMA_MAX_TOKENS = int(os.getenv("TINYLLAMA_MAX_TOKENS", "256"))
    TINYLLAMA_TEMPERATURE = float(os.getenv("TINYLLAMA_TEMPERATURE", "0.7"))
    HF_HUB_OFFLINE = os.getenv("HF_HUB_OFFLINE", "1")  # default offline to avoid downloads

    # Azure OpenAI Configuration (unused when USE_TINYLLAMA=True)
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
    AZURE_OPENAI_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "")
    
    # JWT Configuration
    SECRET_KEY = "your-secret-key-here-change-in-production"
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30
    
    # Application Configuration
    APP_NAME = "GenAI Banking CX Platform"
    DEBUG = True
    HOST = "0.0.0.0"
    PORT = 8000
    
    # Redis Configuration
    REDIS_URL = "redis://localhost:6379"
    
    # File Upload Configuration
    UPLOAD_DIR = "uploads"
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    
    # AI Model Configuration
    SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"
    INTENT_MODEL = "facebook/bart-large-mnli"
    FRAUD_DETECTION_MODEL = "distilbert-base-uncased"  # More suitable for text classification
    
    # Customer Service Configuration
    DEFAULT_RESPONSE_TIME = 30  # seconds
    MAX_CONVERSATION_HISTORY = 50
    MULTILINGUAL_SUPPORT = ["en", "hi", "ta", "te", "bn", "mr", "gu", "kn", "ml", "pa"]
