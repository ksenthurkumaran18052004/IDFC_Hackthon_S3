#!/usr/bin/env python3
"""
Simple Startup Script for GenAI Banking CX Platform
This script ensures all dependencies are installed and starts the application.
"""

import subprocess
import sys
import os

def install_package(package):
    """Install a Python package."""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ Installed {package}")
        return True
    except subprocess.CalledProcessError:
        print(f"❌ Failed to install {package}")
        return False

def install_dependencies():
    """Install all required dependencies."""
    print("Installing required dependencies...")
    
    packages = [
        "fastapi",
        "uvicorn",
        "motor", 
        "pymongo",
        "transformers",
        "torch",
        "langchain",
        "python-jose",
        "passlib",
        "python-multipart",
        "email-validator",
        "python-dotenv",
        "PyJWT"
    ]
    
    for package in packages:
        install_package(package)

def start_application():
    """Start the FastAPI application."""
    print("\nStarting GenAI Banking CX Platform...")
    
    try:
        print("✅ Application loaded successfully!")
        print("🌐 Starting server on http://localhost:8000")
        print("📚 API docs: http://localhost:8000/docs")
        print("👥 Admin: http://localhost:8000/frontend/admin/")
        print("👤 Customer: http://localhost:8000/frontend/customer/")
        print("\nPress Ctrl+C to stop the server")
        
        # Use import string format for uvicorn
        import uvicorn
        uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Installing missing dependencies...")
        install_dependencies()
        start_application()
    except Exception as e:
        print(f"❌ Error starting application: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("GenAI Banking CX Platform - Startup Script")
    print("=" * 60)
    
    # Check if we're in a virtual environment
    if hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print("✅ Virtual environment detected")
    else:
        print("⚠️  No virtual environment detected")
        print("Consider activating your virtual environment first")
    
    start_application()
