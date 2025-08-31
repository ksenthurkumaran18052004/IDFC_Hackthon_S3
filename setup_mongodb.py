#!/usr/bin/env python3
"""
MongoDB Setup Script for GenAI Banking CX Platform
This script sets up MongoDB locally and creates the necessary database structure.
"""

import os
import sys
import subprocess
import time
import json
from pathlib import Path

def install_mongodb():
    """Install MongoDB Community Edition using chocolatey."""
    print("Installing MongoDB Community Edition...")
    
    try:
        # Check if chocolatey is installed
        result = subprocess.run(['choco', '--version'], capture_output=True, text=True)
        if result.returncode != 0:
            print("Chocolatey not found. Installing Chocolatey first...")
            # Install chocolatey
            install_cmd = 'Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString("https://community.chocolatey.org/install.ps1"))'
            subprocess.run(['powershell', '-Command', install_cmd], check=True)
        
        # Install MongoDB
        subprocess.run(['choco', 'install', 'mongodb', '-y'], check=True)
        print("MongoDB installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Failed to install MongoDB: {e}")
        return False

def start_mongodb_service():
    """Start MongoDB service."""
    print("Starting MongoDB service...")
    
    try:
        # Start MongoDB service
        subprocess.run(['net', 'start', 'MongoDB'], check=True)
        print("MongoDB service started successfully!")
        return True
    except subprocess.CalledProcessError:
        print("MongoDB service not found. Starting manually...")
        try:
            # Try to start mongod manually
            subprocess.Popen(['mongod', '--dbpath', 'C:\\data\\db'], 
                           stdout=subprocess.DEVNULL, 
                           stderr=subprocess.DEVNULL)
            time.sleep(3)  # Wait for MongoDB to start
            print("MongoDB started manually!")
            return True
        except FileNotFoundError:
            print("MongoDB not found. Please install MongoDB manually.")
            return False

def create_database_structure():
    """Create database structure and sample data."""
    print("Creating database structure...")
    
    try:
        from pymongo import MongoClient
        
        # Connect to MongoDB
        client = MongoClient("mongodb://localhost:27017")
        db = client["banking_cx"]
        
        # Create collections
        collections = [
            "users", "customers", "agents", "conversations", "tickets",
            "knowledge_base", "analytics", "fraud_alerts", "feedback",
            "training_data", "ai_models", "audit_logs", "admin_users"
        ]
        
        for collection in collections:
            if collection not in db.list_collection_names():
                db.create_collection(collection)
                print(f"Created collection: {collection}")
        
        # Create indexes
        db.users.create_index("email", unique=True)
        db.customers.create_index("customer_id", unique=True)
        db.conversations.create_index("customer_id")
        db.conversations.create_index("timestamp")
        db.tickets.create_index("ticket_id", unique=True)
        db.fraud_alerts.create_index("timestamp")
        db.admin_users.create_index("email", unique=True)
        
        # Insert sample admin users
        admin_users = [
            {
                "email": "admin@bank.com",
                "password": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iQe",  # admin123
                "role": "admin",
                "name": "System Administrator",
                "created_at": "2024-01-01T00:00:00Z",
                "is_active": True
            },
            {
                "email": "manager@bank.com",
                "password": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iQe",  # admin123
                "role": "manager",
                "name": "Branch Manager",
                "created_at": "2024-01-01T00:00:00Z",
                "is_active": True
            }
        ]
        
        # Insert sample customers
        customers = [
            {
                "customer_id": "CUST001",
                "name": "Rahul Sharma",
                "email": "rahul.sharma@email.com",
                "phone": "+91-9876543210",
                "account_number": "1234567890",
                "account_type": "Savings",
                "balance": 25000.50,
                "created_at": "2024-01-01T00:00:00Z",
                "is_active": True,
                "preferred_language": "en"
            },
            {
                "customer_id": "CUST002",
                "name": "Priya Patel",
                "email": "priya.patel@email.com",
                "phone": "+91-9876543211",
                "account_number": "1234567891",
                "account_type": "Current",
                "balance": 75000.75,
                "created_at": "2024-01-02T00:00:00Z",
                "is_active": True,
                "preferred_language": "hi"
            },
            {
                "customer_id": "CUST003",
                "name": "Arun Kumar",
                "email": "arun.kumar@email.com",
                "phone": "+91-9876543212",
                "account_number": "1234567892",
                "account_type": "Savings",
                "balance": 15000.25,
                "created_at": "2024-01-03T00:00:00Z",
                "is_active": True,
                "preferred_language": "ta"
            }
        ]
        
        # Insert sample agents
        agents = [
            {
                "agent_id": "AGENT001",
                "name": "Sita Devi",
                "email": "sita.devi@bank.com",
                "role": "customer_service",
                "department": "Customer Support",
                "created_at": "2024-01-01T00:00:00Z",
                "is_active": True,
                "languages": ["en", "hi", "ta"],
                "performance_score": 4.5
            },
            {
                "agent_id": "AGENT002",
                "name": "Rajesh Kumar",
                "email": "rajesh.kumar@bank.com",
                "role": "senior_agent",
                "department": "Customer Support",
                "created_at": "2024-01-01T00:00:00Z",
                "is_active": True,
                "languages": ["en", "hi", "te", "bn"],
                "performance_score": 4.8
            }
        ]
        
        # Insert sample knowledge base
        knowledge_base = [
            {
                "id": "KB001",
                "title": "How to freeze a debit card",
                "content": "To freeze your debit card, you can use our mobile app, call customer service, or visit any branch. The card will be frozen immediately and no transactions will be allowed.",
                "category": "card_management",
                "tags": ["debit_card", "freeze", "security"],
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            },
            {
                "id": "KB002",
                "title": "Setting transaction limits",
                "content": "You can set daily, weekly, or monthly transaction limits through our mobile app or by calling customer service. This helps you control your spending and enhance security.",
                "category": "account_management",
                "tags": ["transaction_limit", "security", "spending_control"],
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        ]
        
        # Insert sample analytics data
        analytics = [
            {
                "date": "2024-01-01",
                "total_customers": 1500,
                "active_conversations": 45,
                "resolved_tickets": 120,
                "average_response_time": 15.5,
                "customer_satisfaction": 4.7,
                "fraud_alerts": 3
            }
        ]
        
        # Insert data into collections
        if db.admin_users.count_documents({}) == 0:
            db.admin_users.insert_many(admin_users)
            print("Inserted sample admin users")
        
        if db.customers.count_documents({}) == 0:
            db.customers.insert_many(customers)
            print("Inserted sample customers")
        
        if db.agents.count_documents({}) == 0:
            db.agents.insert_many(agents)
            print("Inserted sample agents")
        
        if db.knowledge_base.count_documents({}) == 0:
            db.knowledge_base.insert_many(knowledge_base)
            print("Inserted sample knowledge base")
        
        if db.analytics.count_documents({}) == 0:
            db.analytics.insert_many(analytics)
            print("Inserted sample analytics data")
        
        print("Database structure created successfully!")
        return True
        
    except Exception as e:
        print(f"Failed to create database structure: {e}")
        return False

def main():
    """Main setup function."""
    print("=" * 60)
    print("MongoDB Setup for GenAI Banking CX Platform")
    print("=" * 60)
    
    # Step 1: Install MongoDB
    print("\nStep 1: Installing MongoDB...")
    if not install_mongodb():
        print("MongoDB installation failed. Please install manually.")
        return False
    
    # Step 2: Start MongoDB service
    print("\nStep 2: Starting MongoDB service...")
    if not start_mongodb_service():
        print("Failed to start MongoDB. Please start manually.")
        return False
    
    # Step 3: Create database structure
    print("\nStep 3: Creating database structure...")
    if not create_database_structure():
        print("Failed to create database structure.")
        return False
    
    print("\n" + "=" * 60)
    print("MongoDB Setup Completed Successfully!")
    print("=" * 60)
    print("\nAccess Information:")
    print("Database: banking_cx")
    print("Connection: mongodb://localhost:27017")
    print("\nAdmin Credentials:")
    print("Email: admin@bank.com")
    print("Password: admin123")
    print("\nSample Customer ID: CUST001")
    print("\nYou can now run the application!")
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
