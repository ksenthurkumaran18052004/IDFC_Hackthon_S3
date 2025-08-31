#!/usr/bin/env python3
"""
MongoDB Atlas Configuration for GenAI Banking CX Platform
"""

import os

# MongoDB Atlas Configuration
MONGODB_URL = "mongodb+srv://banking_admin:Santhosh%40idfc123@banking-cx-cluster.y5uubbt.mongodb.net/?retryWrites=true&w=majority&appName=banking-cx-cluster"
DATABASE_NAME = "banking_cx"
USE_LOCAL_DATABASE = False

# Set environment variables
os.environ["MONGODB_URL"] = MONGODB_URL
os.environ["DATABASE_NAME"] = DATABASE_NAME
os.environ["USE_LOCAL_DATABASE"] = str(USE_LOCAL_DATABASE)

print("MongoDB Atlas Configuration:")
print(f"URL: {MONGODB_URL}")
print(f"Database: {DATABASE_NAME}")
print(f"Local Database: {USE_LOCAL_DATABASE}")
print("\nEnvironment variables set successfully!")
print("You can now run: python start_mongodb.py")
