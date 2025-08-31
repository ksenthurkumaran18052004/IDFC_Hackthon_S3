#!/usr/bin/env python3
"""
Fix Database Structure and Populate Missing Collections
"""

import asyncio
import os
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient

# MongoDB Atlas Configuration
MONGODB_URL = "mongodb+srv://banking_admin:Santhosh%40idfc123@banking-cx-cluster.y5uubbt.mongodb.net/?retryWrites=true&w=majority&appName=banking-cx-cluster"
DATABASE_NAME = "banking_cx"

async def fix_database_structure():
    """Fix database structure and populate missing collections."""
    
    try:
        print("🔧 Fixing database structure...")
        client = AsyncIOMotorClient(MONGODB_URL)
        
        # Test connection
        await client.admin.command('ping')
        print("✅ Connected to MongoDB Atlas successfully!")
        
        db = client[DATABASE_NAME]
        
        # 1. Fix users collection - populate from admin_users
        print("\n👥 Fixing users collection...")
        admin_users = await db.admin_users.find({}).to_list(length=100)
        
        for admin_user in admin_users:
            # Check if user already exists in users collection
            existing_user = await db.users.find_one({"email": admin_user["email"]})
            if not existing_user:
                # Create user record in users collection
                user_data = {
                    "id": str(admin_user["_id"]),
                    "email": admin_user["email"],
                    "first_name": admin_user["name"].split()[0],
                    "last_name": " ".join(admin_user["name"].split()[1:]) if len(admin_user["name"].split()) > 1 else "",
                    "role": admin_user["role"],
                    "is_active": admin_user["is_active"],
                    "created_at": admin_user["created_at"],
                    "last_login": None
                }
                await db.users.insert_one(user_data)
                print(f"✅ Added user: {admin_user['name']}")
            else:
                print(f"ℹ️ User already exists: {admin_user['name']}")
        
        # 2. Fix agents collection - populate from existing data
        print("\n👨‍💼 Fixing agents collection...")
        agents = await db.agents.find({}).to_list(length=100)
        
        for agent in agents:
            # Check if agent has user record
            existing_user = await db.users.find_one({"email": agent.get("email")})
            if not existing_user:
                # Create user record for agent
                user_data = {
                    "id": str(agent["_id"]),
                    "email": agent["email"],
                    "first_name": agent["name"].split()[0],
                    "last_name": " ".join(agent["name"].split()[1:]) if len(agent["name"].split()) > 1 else "",
                    "role": "agent",
                    "is_active": agent["is_active"],
                    "created_at": agent["created_at"],
                    "last_login": None
                }
                await db.users.insert_one(user_data)
                print(f"✅ Added agent user: {agent['name']}")
            else:
                print(f"ℹ️ Agent user already exists: {agent['name']}")
        
        # 3. Fix customers collection - populate users collection
        print("\n👤 Fixing customers collection...")
        customers = await db.customers.find({}).to_list(length=100)
        
        for customer in customers:
            # Check if customer has user record
            existing_user = await db.users.find_one({"email": customer["email"]})
            if not existing_user:
                # Create user record for customer
                user_data = {
                    "id": str(customer["_id"]),
                    "email": customer["email"],
                    "first_name": customer["name"].split()[0],
                    "last_name": " ".join(customer["name"].split()[1:]) if len(customer["name"].split()) > 1 else "",
                    "role": "customer",
                    "is_active": customer["is_active"],
                    "created_at": customer["created_at"],
                    "last_login": None
                }
                await db.users.insert_one(user_data)
                print(f"✅ Added customer user: {customer['name']}")
            else:
                print(f"ℹ️ Customer user already exists: {customer['name']}")
        
        # 4. Create proper indexes
        print("\n🔍 Creating proper indexes...")
        await db.users.create_index("email", unique=True)
        await db.users.create_index("role")
        await db.users.create_index("is_active")
        
        # 5. Verify the fix
        print("\n📊 Verifying database structure...")
        users_count = await db.users.count_documents({})
        admin_users_count = await db.admin_users.count_documents({})
        agents_count = await db.agents.count_documents({})
        customers_count = await db.customers.count_documents({})
        
        print(f"✅ Users collection: {users_count} records")
        print(f"✅ Admin Users collection: {admin_users_count} records")
        print(f"✅ Agents collection: {agents_count} records")
        print(f"✅ Customers collection: {customers_count} records")
        
        # 6. Test data access
        print("\n🧪 Testing data access...")
        users = await db.users.find({}).to_list(length=10)
        print(f"✅ Users found: {len(users)}")
        for user in users:
            print(f"   - {user['email']} ({user['role']})")
        
        print("\n🎉 Database structure fixed successfully!")
        print("Your application should now work without 'Error loading users'!")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ Error fixing database: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Fixing MongoDB Atlas Database Structure...")
    result = asyncio.run(fix_database_structure())
    
    if result:
        print("\n✅ Database is now properly structured!")
        print("🌐 Restart your application to see the changes.")
    else:
        print("\n⚠️ Database fix failed. Please check the error above.")

