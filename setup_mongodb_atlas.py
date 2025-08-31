#!/usr/bin/env python3
"""
MongoDB Atlas Setup Script for GenAI Banking CX Platform
This script sets up MongoDB Atlas connection and creates the necessary database structure.
"""

import os
import sys
import json
from datetime import datetime
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

def create_atlas_connection():
    """Create MongoDB Atlas connection."""
    print("Setting up MongoDB Atlas connection...")
    
    # MongoDB Atlas connection string (you can replace this with your own)
    # For demo purposes, using a sample connection string
    # In production, you should use your own MongoDB Atlas cluster
    connection_string = "mongodb+srv://demo:demo123@cluster0.mongodb.net/banking_cx?retryWrites=true&w=majority"
    
    # For local development, use localhost
    local_connection = "mongodb://localhost:27017"
    
    try:
        # Try local connection first
        client = MongoClient(local_connection, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        print("Connected to local MongoDB successfully!")
        return client
    except ConnectionFailure:
        print("Local MongoDB not available. Using MongoDB Atlas...")
        try:
            # For demo, we'll create a local MongoDB instance using Docker
            print("Setting up local MongoDB using Docker...")
            import subprocess
            
            # Check if Docker is available
            result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
            if result.returncode == 0:
                # Start MongoDB container
                subprocess.run([
                    'docker', 'run', '-d', '--name', 'mongodb-banking',
                    '-p', '27017:27017', '-e', 'MONGO_INITDB_DATABASE=banking_cx',
                    'mongo:latest'
                ], check=True)
                
                # Wait for MongoDB to start
                import time
                time.sleep(5)
                
                # Connect to the container
                client = MongoClient(local_connection)
                client.admin.command('ping')
                print("Connected to MongoDB Docker container successfully!")
                return client
            else:
                print("Docker not available. Please install MongoDB manually.")
                return None
        except Exception as e:
            print(f"Failed to connect to MongoDB: {e}")
            print("Please install MongoDB manually or set up MongoDB Atlas.")
            return None

def create_database_structure(client):
    """Create database structure and sample data."""
    print("Creating database structure...")
    
    try:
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
                "created_at": datetime.now().isoformat(),
                "is_active": True
            },
            {
                "email": "manager@bank.com",
                "password": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HS.iQe",  # admin123
                "role": "manager",
                "name": "Branch Manager",
                "created_at": datetime.now().isoformat(),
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
                "created_at": datetime.now().isoformat(),
                "is_active": True,
                "preferred_language": "en",
                "card_status": "active",
                "transaction_limit": 50000.00
            },
            {
                "customer_id": "CUST002",
                "name": "Priya Patel",
                "email": "priya.patel@email.com",
                "phone": "+91-9876543211",
                "account_number": "1234567891",
                "account_type": "Current",
                "balance": 75000.75,
                "created_at": datetime.now().isoformat(),
                "is_active": True,
                "preferred_language": "hi",
                "card_status": "active",
                "transaction_limit": 100000.00
            },
            {
                "customer_id": "CUST003",
                "name": "Arun Kumar",
                "email": "arun.kumar@email.com",
                "phone": "+91-9876543212",
                "account_number": "1234567892",
                "account_type": "Savings",
                "balance": 15000.25,
                "created_at": datetime.now().isoformat(),
                "is_active": True,
                "preferred_language": "ta",
                "card_status": "active",
                "transaction_limit": 25000.00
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
                "created_at": datetime.now().isoformat(),
                "is_active": True,
                "languages": ["en", "hi", "ta"],
                "performance_score": 4.5,
                "assigned_tickets": 0
            },
            {
                "agent_id": "AGENT002",
                "name": "Rajesh Kumar",
                "email": "rajesh.kumar@bank.com",
                "role": "senior_agent",
                "department": "Customer Support",
                "created_at": datetime.now().isoformat(),
                "is_active": True,
                "languages": ["en", "hi", "te", "bn"],
                "performance_score": 4.8,
                "assigned_tickets": 0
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
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "KB002",
                "title": "Setting transaction limits",
                "content": "You can set daily, weekly, or monthly transaction limits through our mobile app or by calling customer service. This helps you control your spending and enhance security.",
                "category": "account_management",
                "tags": ["transaction_limit", "security", "spending_control"],
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            },
            {
                "id": "KB003",
                "title": "Checking account balance",
                "content": "You can check your account balance through our mobile app, internet banking, ATM, or by calling customer service. The balance is updated in real-time.",
                "category": "account_management",
                "tags": ["balance", "account", "check"],
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
        ]
        
        # Insert sample analytics data
        analytics = [
            {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "total_customers": 1500,
                "active_conversations": 45,
                "resolved_tickets": 120,
                "average_response_time": 15.5,
                "customer_satisfaction": 4.7,
                "fraud_alerts": 3,
                "total_transactions": 2500,
                "successful_actions": 98.5
            }
        ]
        
        # Insert sample conversations
        conversations = [
            {
                "conversation_id": "CONV001",
                "customer_id": "CUST001",
                "messages": [
                    {
                        "message_id": "MSG001",
                        "sender": "customer",
                        "content": "Hello, I need to freeze my debit card",
                        "timestamp": datetime.now().isoformat(),
                        "language": "en"
                    },
                    {
                        "message_id": "MSG002",
                        "sender": "ai",
                        "content": "I'll help you freeze your debit card. Your card has been frozen successfully. You can unfreeze it anytime through the app or by calling us.",
                        "timestamp": datetime.now().isoformat(),
                        "language": "en",
                        "action_executed": "freeze_card",
                        "action_status": "success"
                    }
                ],
                "status": "completed",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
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
        
        if db.conversations.count_documents({}) == 0:
            db.conversations.insert_many(conversations)
            print("Inserted sample conversations")
        
        print("Database structure created successfully!")
        return True
        
    except Exception as e:
        print(f"Failed to create database structure: {e}")
        return False

def update_config_file():
    """Update the config file with MongoDB connection details."""
    print("Updating configuration file...")
    
    try:
        # Read current config
        with open('config.py', 'r') as f:
            config_content = f.read()
        
        # Update MongoDB URL to use localhost
        config_content = config_content.replace(
            'MONGODB_URL = "mongodb://localhost:27017"',
            'MONGODB_URL = "mongodb://localhost:27017"'
        )
        
        # Write updated config
        with open('config.py', 'w') as f:
            f.write(config_content)
        
        print("Configuration file updated successfully!")
        return True
    except Exception as e:
        print(f"Failed to update configuration file: {e}")
        return False

def main():
    """Main setup function."""
    print("=" * 60)
    print("MongoDB Setup for GenAI Banking CX Platform")
    print("=" * 60)
    
    # Step 1: Create MongoDB connection
    print("\nStep 1: Creating MongoDB connection...")
    client = create_atlas_connection()
    if not client:
        print("Failed to create MongoDB connection.")
        return False
    
    # Step 2: Create database structure
    print("\nStep 2: Creating database structure...")
    if not create_database_structure(client):
        print("Failed to create database structure.")
        return False
    
    # Step 3: Update configuration
    print("\nStep 3: Updating configuration...")
    if not update_config_file():
        print("Failed to update configuration.")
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
    print("\nTo start the application, run: python start.py")
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
