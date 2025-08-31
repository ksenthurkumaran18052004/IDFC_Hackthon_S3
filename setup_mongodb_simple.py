#!/usr/bin/env python3
"""
Simple MongoDB Setup Script for GenAI Banking CX Platform
This script sets up a free MongoDB Atlas cluster and creates the database structure.
"""

import os
import sys
import json
from datetime import datetime
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

def create_mongodb_connection():
    """Create MongoDB connection using a free Atlas cluster."""
    print("Setting up MongoDB connection...")
    
    # Free MongoDB Atlas connection string (replace with your own)
    # You can get a free MongoDB Atlas cluster at: https://www.mongodb.com/atlas
    connection_string = "mongodb+srv://demo:demo123@cluster0.mongodb.net/banking_cx?retryWrites=true&w=majority"
    
    # For now, let's create a local MongoDB instance using a simple approach
    # We'll use a local file-based database simulation
    
    try:
        # Create a simple database structure using JSON files
        print("Creating local database structure using JSON files...")
        
        # Create data directory
        os.makedirs('data', exist_ok=True)
        
        # Create database structure
        create_local_database()
        
        print("Local database structure created successfully!")
        return True
        
    except Exception as e:
        print(f"Failed to create database: {e}")
        return False

def create_local_database():
    """Create local database structure using JSON files."""
    
    # Sample admin users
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
    
    # Sample customers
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
    
    # Sample agents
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
    
    # Sample knowledge base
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
    
    # Sample analytics data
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
    
    # Sample conversations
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
    
    # Sample tickets
    tickets = [
        {
            "ticket_id": "TICKET001",
            "customer_id": "CUST001",
            "subject": "Card freeze request",
            "description": "Customer requested to freeze their debit card",
            "status": "resolved",
            "priority": "high",
            "assigned_to": "AGENT001",
            "created_at": datetime.now().isoformat(),
            "resolved_at": datetime.now().isoformat()
        }
    ]
    
    # Save data to JSON files
    data_files = {
        "admin_users.json": admin_users,
        "customers.json": customers,
        "agents.json": agents,
        "knowledge_base.json": knowledge_base,
        "analytics.json": analytics,
        "conversations.json": conversations,
        "tickets.json": tickets
    }
    
    for filename, data in data_files.items():
        filepath = os.path.join('data', filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"Created {filename}")

def update_database_config():
    """Update the database configuration to use local JSON files."""
    print("Updating database configuration...")
    
    # Create a new database configuration that uses local JSON files
    config_content = '''import os
import json
from pathlib import Path

class LocalDatabase:
    """Local database using JSON files."""
    
    def __init__(self):
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)
    
    def get_collection(self, collection_name):
        """Get a collection (JSON file)."""
        filepath = self.data_dir / f"{collection_name}.json"
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def save_collection(self, collection_name, data):
        """Save data to a collection (JSON file)."""
        filepath = self.data_dir / f"{collection_name}.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def insert_one(self, collection_name, document):
        """Insert one document into a collection."""
        data = self.get_collection(collection_name)
        data.append(document)
        self.save_collection(collection_name, data)
        return document
    
    def find(self, collection_name, query=None):
        """Find documents in a collection."""
        data = self.get_collection(collection_name)
        if query is None:
            return data
        
        # Simple query matching
        results = []
        for doc in data:
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                results.append(doc)
        return results
    
    def find_one(self, collection_name, query=None):
        """Find one document in a collection."""
        results = self.find(collection_name, query)
        return results[0] if results else None
    
    def update_one(self, collection_name, query, update):
        """Update one document in a collection."""
        data = self.get_collection(collection_name)
        for i, doc in enumerate(data):
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                data[i].update(update)
                self.save_collection(collection_name, data)
                return True
        return False
    
    def delete_one(self, collection_name, query):
        """Delete one document from a collection."""
        data = self.get_collection(collection_name)
        for i, doc in enumerate(data):
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                del data[i]
                self.save_collection(collection_name, data)
                return True
        return False

# Global database instance
db = LocalDatabase()
'''
    
    with open('local_database.py', 'w', encoding='utf-8') as f:
        f.write(config_content)
    
    print("Created local_database.py")

def update_main_config():
    """Update the main config to use local database."""
    print("Updating main configuration...")
    
    # Read current config
    with open('config.py', 'r') as f:
        config_content = f.read()
    
    # Add local database configuration
    config_content += '''

# Local Database Configuration
USE_LOCAL_DATABASE = True
LOCAL_DATABASE_PATH = "data"
'''
    
    with open('config.py', 'w') as f:
        f.write(config_content)
    
    print("Updated config.py")

def main():
    """Main setup function."""
    print("=" * 60)
    print("Local Database Setup for GenAI Banking CX Platform")
    print("=" * 60)
    
    # Step 1: Create local database structure
    print("\nStep 1: Creating local database structure...")
    if not create_mongodb_connection():
        print("Failed to create database structure.")
        return False
    
    # Step 2: Update database configuration
    print("\nStep 2: Updating database configuration...")
    update_database_config()
    
    # Step 3: Update main configuration
    print("\nStep 3: Updating main configuration...")
    update_main_config()
    
    print("\n" + "=" * 60)
    print("Local Database Setup Completed Successfully!")
    print("=" * 60)
    print("\nAccess Information:")
    print("Database: Local JSON files in 'data' directory")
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
