#!/usr/bin/env python3
"""
Setup MongoDB Atlas Database with Initial Data
"""

import asyncio
import os
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient

# MongoDB Atlas Configuration
MONGODB_URL = "mongodb+srv://banking_admin:Santhosh%40idfc123@banking-cx-cluster.y5uubbt.mongodb.net/?retryWrites=true&w=majority&appName=banking-cx-cluster"
DATABASE_NAME = "banking_cx"

async def setup_database():
    """Setup database with initial collections and sample data."""
    
    try:
        print("🔗 Connecting to MongoDB Atlas...")
        client = AsyncIOMotorClient(MONGODB_URL)
        
        # Test connection
        await client.admin.command('ping')
        print("✅ Connected to MongoDB Atlas successfully!")
        
        db = client[DATABASE_NAME]
        
        # Create collections if they don't exist
        collections = [
            "users", "customers", "agents", "conversations", "tickets",
            "knowledge_base", "analytics", "fraud_alerts", "feedback",
            "training_data", "ai_models", "audit_logs", "admin_users"
        ]
        
        for collection in collections:
            if collection not in await db.list_collection_names():
                await db.create_collection(collection)
                print(f"📚 Created collection: {collection}")
        
        # Create indexes
        await db.users.create_index("email", unique=True)
        await db.customers.create_index("customer_id", unique=True)
        await db.conversations.create_index("customer_id")
        await db.conversations.create_index("timestamp")
        await db.tickets.create_index("ticket_id", unique=True)
        await db.fraud_alerts.create_index("timestamp")
        await db.admin_users.create_index("email", unique=True)
        print("🔍 Created database indexes")
        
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
        
        # Insert admin users
        for admin in admin_users:
            existing = await db.admin_users.find_one({"email": admin["email"]})
            if not existing:
                await db.admin_users.insert_one(admin)
                print(f"👤 Added admin user: {admin['name']}")
        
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
            }
        ]
        
        # Insert customers
        for customer in customers:
            existing = await db.customers.find_one({"customer_id": customer["customer_id"]})
            if not existing:
                await db.customers.insert_one(customer)
                print(f"👤 Added customer: {customer['name']}")
        
        # Insert sample agents
        agents = [
            {
                "agent_id": "AGENT001",
                "name": "Amit Kumar",
                "email": "amit.kumar@bank.com",
                "phone": "+91-9876543200",
                "role": "customer_service",
                "department": "Customer Support",
                "is_active": True,
                "created_at": datetime.now().isoformat(),
                "specialization": ["account_management", "card_services"],
                "performance_rating": 4.5
            },
            {
                "agent_id": "AGENT002",
                "name": "Sneha Reddy",
                "email": "sneha.reddy@bank.com",
                "phone": "+91-9876543201",
                "role": "senior_agent",
                "department": "Customer Support",
                "is_active": True,
                "created_at": datetime.now().isoformat(),
                "specialization": ["loan_services", "investment_advice"],
                "performance_rating": 4.8
            }
        ]
        
        # Insert agents
        for agent in agents:
            existing = await db.agents.find_one({"agent_id": agent["agent_id"]})
            if not existing:
                await db.agents.insert_one(agent)
                print(f"👨‍💼 Added agent: {agent['name']}")
        
        # Insert sample tickets
        tickets = [
            {
                "ticket_id": "TKT001",
                "customer_id": "CUST001",
                "agent_id": "AGENT001",
                "subject": "Card Activation Issue",
                "description": "Unable to activate new debit card",
                "status": "open",
                "priority": "medium",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "category": "card_services"
            },
            {
                "ticket_id": "TKT002",
                "customer_id": "CUST002",
                "agent_id": "AGENT002",
                "subject": "Account Statement Request",
                "description": "Need monthly account statement",
                "status": "resolved",
                "priority": "low",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "category": "account_management"
            }
        ]
        
        # Insert tickets
        for ticket in tickets:
            existing = await db.tickets.find_one({"ticket_id": ticket["ticket_id"]})
            if not existing:
                await db.tickets.insert_one(ticket)
                print(f"🎫 Added ticket: {ticket['subject']}")
        
        # Insert sample analytics data
        analytics = {
            "total_customers": 2,
            "total_agents": 2,
            "total_tickets": 2,
            "open_tickets": 1,
            "resolved_tickets": 1,
            "average_response_time": "2.5 hours",
            "customer_satisfaction": 4.6,
            "last_updated": datetime.now().isoformat()
        }
        
        # Update analytics
        await db.analytics.update_one(
            {"_id": "dashboard_stats"},
            {"$set": analytics},
            upsert=True
        )
        print("📊 Added analytics data")
        
        print("\n🎉 Database setup completed successfully!")
        print(f"📚 Database: {DATABASE_NAME}")
        print(f"👥 Admin Users: {await db.admin_users.count_documents({})}")
        print(f"👤 Customers: {await db.customers.count_documents({})}")
        print(f"👨‍💼 Agents: {await db.agents.count_documents({})}")
        print(f"🎫 Tickets: {await db.tickets.count_documents({})}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ Error setting up database: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Setting up MongoDB Atlas Database...")
    result = asyncio.run(setup_database())
    
    if result:
        print("\n✅ Database is ready! Your application should now work without errors.")
        print("🌐 Restart your application if it's running to see the new data.")
    else:
        print("\n⚠️ Database setup failed. Please check the error above.")
