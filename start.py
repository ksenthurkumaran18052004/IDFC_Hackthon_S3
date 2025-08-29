#!/usr/bin/env python3
"""
GenAI Banking CX Platform - Startup Script
IDFC Hackathon - Transforming Banking Customer Experience

This script initializes and starts the GenAI Banking CX Platform with all enhanced features.
"""

import os
import sys
import subprocess
import time
import logging
from pathlib import Path

# Configure logging with Unicode support
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/startup.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

def check_dependencies():
    """Check if all required dependencies are installed."""
    logger.info("Checking dependencies...")
    
    required_packages = [
        'fastapi',
        'uvicorn',
        'motor',
        'pymongo',
        'transformers',
        'torch',
        'langchain',
        'python-jose',
        'passlib',
        'python-multipart'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            logger.info(f"OK {package}")
        except ImportError:
            missing_packages.append(package)
            logger.error(f"Missing {package}")
    
    if missing_packages:
        logger.error(f"Missing packages: {', '.join(missing_packages)}")
        logger.info("Installing missing packages...")
        result = subprocess.run([sys.executable, '-m', 'pip', 'install'] + missing_packages)
        if result.returncode != 0:
            logger.error("Failed to install missing packages")
            return False
    
    logger.info("All dependencies are available")
    return True

def check_mongodb():
    """Check if MongoDB is running."""
    logger.info("Checking MongoDB connection...")
    
    try:
        import motor.motor_asyncio
        import asyncio
        
        async def test_connection():
            try:
                client = motor.motor_asyncio.AsyncIOMotorClient("mongodb://localhost:27017")
                await client.admin.command('ping')
                logger.info("MongoDB is running")
                return True
            except Exception as e:
                logger.error(f"MongoDB connection failed: {e}")
                return False
        
        return asyncio.run(test_connection())
    except Exception as e:
        logger.error(f"MongoDB check failed: {e}")
        return False

def create_directories():
    """Create necessary directories."""
    logger.info("Creating directories...")
    
    directories = [
        'logs',
        'uploads',
        'frontend/customer',
        'frontend/admin'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        logger.info(f"Created {directory}")

def check_ai_models():
    """Check if AI models are available."""
    logger.info("Checking AI models...")
    
    # Check TinyLlama model
    tinyllama_path = Path("tinyllama_model")
    if tinyllama_path.exists():
        logger.info("TinyLlama model found")
        return True
    else:
        logger.warning("TinyLlama model not found - will use fallback")
        return False

def setup_environment():
    """Set up environment variables."""
    logger.info("Setting up environment...")
    
    env_vars = {
        'MONGODB_URL': 'mongodb://localhost:27017',
        'DATABASE_NAME': 'banking_cx',
        'USE_TINYLLAMA': 'True',
        'TINYLLAMA_LOCAL_PATH': 'tinyllama_model',
        'TINYLLAMA_DEVICE': 'cpu',
        'TINYLLAMA_MAX_TOKENS': '256',
        'TINYLLAMA_TEMPERATURE': '0.7',
        'SECRET_KEY': 'your-secret-key-here-change-in-production',
        'ACCESS_TOKEN_EXPIRE_MINUTES': '30',
        'DEBUG': 'True',
        'HOST': '0.0.0.0',
        'PORT': '8000'
    }
    
    for key, value in env_vars.items():
        if key not in os.environ:
            os.environ[key] = value
            logger.info(f"Set {key}")

def display_banner():
    """Display startup banner."""
    banner = """
    ================================================================
                    GenAI Banking CX Platform
                                                              
              IDFC Hackathon - Revolutionizing Banking        
                                                              
      Instant Actions    Proactive Intelligence             
      Multilingual AI   Agent Empowerment                  
      Real-time Analytics Secure & Compliant               
    ================================================================
    """
    print(banner)

def display_features():
    """Display platform features."""
    features = """
    Revolutionary Features:
    
    * Instant Actions: Execute banking operations through natural language
       - "Freeze my debit card" -> Card frozen instantly
       - "Set transaction limit to Rs.5,000" -> Limit updated immediately
       - "Check my balance" -> Balance displayed instantly
    
    * Proactive Intelligence: 
       - Smart recommendations based on behavior patterns
       - Predictive alerts for potential issues
       - Smart Flexi-Limit Plan recommendations
    
    * Multilingual Support: 10+ Indian languages
       - Hindi, Tamil, Telugu, Bengali, Marathi, Gujarati, Kannada, Malayalam, Punjabi
       - Cultural context and rural accessibility
    
    * Advanced AI Capabilities:
       - Local TinyLlama integration for offline capabilities
       - Real-time sentiment analysis and intent detection
       - Fraud detection and security monitoring
    
    * Agent Empowerment:
       - AI-augmented dashboards with real-time insights
       - Knowledge retrieval and customer analysis
       - Performance analytics and recommendations
    """
    print(features)

def display_access_info():
    """Display access information."""
    access_info = """
    Access Information:
    
    Customer Portal:     http://localhost:8000/frontend/customer/
    Admin Dashboard:     http://localhost:8000/frontend/admin/
    API Documentation:   http://localhost:8000/docs
    Health Check:        http://localhost:8000/health
    Features Overview:   http://localhost:8000/api/features
    
    Demo Credentials:
    Customer ID: CUST001
    Admin: admin@bank.com / admin123
    
    Quick Test Commands:
    curl -X POST "http://localhost:8000/api/customer/chat/start" \\
         -H "Content-Type: application/json" \\
         -d '{"customer_id": "CUST001", "message": "Freeze my debit card", "language": "en"}'
    """
    print(access_info)

def main():
    """Main startup function."""
    display_banner()
    
    logger.info("Starting GenAI Banking CX Platform...")
    
    # Create directories
    create_directories()
    
    # Set up environment
    setup_environment()
    
    # Check dependencies
    if not check_dependencies():
        logger.error("Dependency check failed")
        return False
    
    # Check MongoDB
    if not check_mongodb():
        logger.error("MongoDB is not running. Please start MongoDB first.")
        logger.info("To start MongoDB: mongod")
        return False
    
    # Check AI models
    check_ai_models()
    
    # Display features
    display_features()
    
    # Start the application
    logger.info("Starting FastAPI application...")
    
    try:
        import uvicorn
        from main import app
        
        # Display access information
        display_access_info()
        
        logger.info("Platform is starting up...")
        logger.info("Please wait for the application to fully initialize...")
        
        # Start the server
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
        
    except KeyboardInterrupt:
        logger.info("Application stopped by user")
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
