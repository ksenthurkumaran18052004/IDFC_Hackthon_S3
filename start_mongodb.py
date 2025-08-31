#!/usr/bin/env python3
"""
Startup Script for GenAI Banking CX Platform with MongoDB Atlas
"""

import os
import sys

# Set environment variables BEFORE any other imports
os.environ["USE_LOCAL_DATABASE"] = "False"
os.environ["MONGODB_URL"] = "mongodb+srv://banking_admin:Santhosh%40idfc123@banking-cx-cluster.y5uubbt.mongodb.net/?retryWrites=true&w=majority&appName=banking-cx-cluster"
os.environ["DATABASE_NAME"] = "banking_cx"

# Now import the application
import uvicorn

def main():
    print("=" * 60)
    print("GenAI Banking CX Platform - MongoDB Atlas Mode")
    print("=" * 60)
    print("🌐 Starting server on http://localhost:8000")
    print("📚 API docs: http://localhost:8000/docs")
    print("👥 Admin: http://localhost:8000/admin")
    print("👤 Customer: http://localhost:8000/customer")
    print("\n🔗 Using MongoDB Atlas: mongodb+srv://banking-cx-cluster.y5uubbt.mongodb.net")
    print("📊 Database: banking_cx")
    print("🔧 Environment Variables Set:")
    print(f"   MONGODB_URL: {os.getenv('MONGODB_URL')}")
    print(f"   DATABASE_NAME: {os.getenv('DATABASE_NAME')}")
    print(f"   USE_LOCAL_DATABASE: {os.getenv('USE_LOCAL_DATABASE')}")
    print("\nPress Ctrl+C to stop the server")
    
    # Start the application
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

if __name__ == "__main__":
    main()


