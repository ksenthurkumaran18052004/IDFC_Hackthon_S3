#!/usr/bin/env python3
"""
Simple MongoDB Database Creation Script
Creates the banking_cx database and collections for MongoDB Compass
"""

from pymongo import MongoClient
from datetime import datetime

def create_database():
    """Create the banking_cx database with collections and sample data."""
    print("Connecting to MongoDB...")
    
    try:
        # Connect to MongoDB
        client = MongoClient("mongodb://localhost:27017")
        
        # Test connection
        client.admin.command('ping')
        print("✅ Connected to MongoDB successfully!")
        
        # Create/access database
        db = client["banking_cx"]
        print("✅ Database 'banking_cx' created/accessed")
        
        # Create collections
        collections = [
            "admin_users", "customers", "agents", "conversations", 
            "tickets", "knowledge_base", "analytics", "fraud_alerts", 
            "feedback", "training_data", "ai_models", "audit_logs"
        ]
        
        print("\nCreating collections...")
        for collection in collections:
            if collection not in db.list_collection_names():
                db.create_collection(collection)
                print(f"✅ Created collection: {collection}")
            else:
                print(f"ℹ️  Collection already exists: {collection}")
        
        # Create indexes
        print("\nCreating indexes...")
        try:
            db.admin_users.create_index("email", unique=True)
            db.customers.create_index("customer_id", unique=True)
            db.conversations.create_index("customer_id")
            db.conversations.create_index("timestamp")
            db.tickets.create_index("ticket_id", unique=True)
            db.fraud_alerts.create_index("timestamp")
            print("✅ Database indexes created")
        except Exception as e:
            print(f"⚠️  Some indexes already exist: {e}")
        
        # Insert sample data
        print("\nInserting sample data...")
        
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
            }
        ]
        
        # Sample knowledge base
        knowledge_base = [
            {
                "id": "KB001",
                "title": "How to freeze a debit card",
                "content": "To freeze your debit card, you can use our mobile app, call customer service, or visit any branch.",
                "category": "card_management",
                "tags": ["debit_card", "freeze", "security"],
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
        ]
        
        # Sample analytics
        analytics = [
            {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "total_customers": 1500,
                "active_conversations": 45,
                "resolved_tickets": 120,
                "average_response_time": 15.5,
                "customer_satisfaction": 4.7
            }
        ]
        
        # Insert data if collections are empty
        if db.admin_users.count_documents({}) == 0:
            db.admin_users.insert_many(admin_users)
            print("✅ Inserted sample admin users")
        else:
            print("ℹ️  Admin users already exist")
        
        if db.customers.count_documents({}) == 0:
            db.customers.insert_many(customers)
            print("✅ Inserted sample customers")
        else:
            print("ℹ️  Customers already exist")
        
        if db.agents.count_documents({}) == 0:
            db.agents.insert_many(agents)
            print("✅ Inserted sample agents")
        else:
            print("ℹ️  Agents already exist")
        
        if db.knowledge_base.count_documents({}) == 0:
            db.knowledge_base.insert_many(knowledge_base)
            print("✅ Inserted sample knowledge base")
        else:
            print("ℹ️  Knowledge base already exists")
        
        if db.analytics.count_documents({}) == 0:
            db.analytics.insert_many(analytics)
            print("✅ Inserted sample analytics data")
        else:
            print("ℹ️  Analytics data already exists")
        
        print("\n" + "=" * 60)
        print("✅ MongoDB Database Setup Completed Successfully!")
        print("=" * 60)
        print("\n📊 MongoDB Compass Connection Details:")
        print("Connection String: mongodb://localhost:27017")
        print("Database Name: banking_cx")
        print("\n🔑 Login Credentials:")
        print("Admin: admin@bank.com / admin123")
        print("Sample Customer ID: CUST001")
        print("\n📁 Collections Created:")
        print("- admin_users (Admin users)")
        print("- customers (Customer data)")
        print("- agents (Support agents)")
        print("- conversations (Chat history)")
        print("- tickets (Support tickets)")
        print("- knowledge_base (FAQ & procedures)")
        print("- analytics (Performance metrics)")
        print("\n🚀 You can now:")
        print("1. Refresh MongoDB Compass")
        print("2. You should see 'banking_cx' database")
        print("3. Click on it to see all collections")
        print("4. Run the application: python start.py")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    create_database()

