#!/usr/bin/env python3
"""
Fix User Field Structure - Resolves "Error loading users" Issue
"""

import asyncio
import os
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient

# MongoDB Atlas Configuration
MONGODB_URL = "mongodb+srv://banking_admin:Santhosh%40idfc123@banking-cx-cluster.y5uubbt.mongodb.net/?retryWrites=true&w=majority&appName=banking-cx-cluster"
DATABASE_NAME = "banking_cx"

async def fix_user_fields():
    """Fix user field structure to resolve API issues."""
    
    try:
        print("🔧 Fixing user field structure...")
        client = AsyncIOMotorClient(MONGODB_URL)
        
        # Test connection
        await client.admin.command('ping')
        print("✅ Connected to MongoDB Atlas successfully!")
        
        db = client[DATABASE_NAME]
        
        # Get all users
        users = await db.users.find({}).to_list(length=100)
        print(f"📊 Found {len(users)} users to fix")
        
        fixed_count = 0
        for user in users:
            print(f"\n👤 Processing user: {user.get('email', 'Unknown')}")
            
            # Check current field structure
            current_fields = list(user.keys())
            print(f"   Current fields: {current_fields}")
            
            # Fix the user document
            update_data = {}
            
            # Ensure id field is properly set
            if 'id' in user and 'id' not in update_data:
                # Keep the existing id field
                pass
            elif '_id' in user:
                # Use _id as id if id is missing
                update_data['id'] = str(user['_id'])
            
            # Ensure all required fields exist
            required_fields = {
                'first_name': user.get('first_name', ''),
                'last_name': user.get('last_name', ''),
                'email': user.get('email', ''),
                'role': user.get('role', 'user'),
                'is_active': user.get('is_active', True),
                'created_at': user.get('created_at', datetime.now().isoformat()),
                'last_login': user.get('last_login', None)
            }
            
            # Add missing fields
            for field, value in required_fields.items():
                if field not in user or user[field] is None:
                    update_data[field] = value
                    print(f"   ✅ Added missing field: {field} = {value}")
            
            # Update user if there are changes
            if update_data:
                await db.users.update_one(
                    {"_id": user["_id"]},
                    {"$set": update_data}
                )
                fixed_count += 1
                print(f"   🔧 Updated user with fields: {list(update_data.keys())}")
            else:
                print(f"   ✅ User already has correct structure")
        
        # Verify the fix
        print(f"\n📊 Verification:")
        users_after = await db.users.find({}).to_list(length=100)
        
        for user in users_after:
            print(f"   👤 {user.get('email', 'Unknown')}:")
            print(f"      ID: {user.get('id', 'MISSING')}")
            print(f"      Name: {user.get('first_name', '')} {user.get('last_name', '')}")
            print(f"      Role: {user.get('role', 'MISSING')}")
            print(f"      Active: {user.get('is_active', 'MISSING')}")
        
        print(f"\n🎉 User field structure fixed successfully!")
        print(f"📝 Updated {fixed_count} users")
        print(f"🔍 Total users: {len(users_after)}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ Error fixing user fields: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Fixing User Field Structure...")
    result = asyncio.run(fix_user_fields())
    
    if result:
        print("\n✅ User fields are now properly structured!")
        print("🌐 Your application should now work without 'Error loading users'!")
    else:
        print("\n⚠️ User field fix failed. Please check the error above.")
