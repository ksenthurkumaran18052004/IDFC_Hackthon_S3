#!/usr/bin/env python3
"""
Test MongoDB Atlas Connection
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient

async def test_atlas_connection():
    """Test connection to MongoDB Atlas."""
    
    # MongoDB Atlas connection string
    connection_string = "mongodb+srv://banking_admin:Santhosh%40idfc123@banking-cx-cluster.y5uubbt.mongodb.net/?retryWrites=true&w=majority&appName=banking-cx-cluster"
    database_name = "banking_cx"
    
    try:
        print("Testing MongoDB Atlas connection...")
        
        # Test async connection
        client = AsyncIOMotorClient(connection_string)
        await client.admin.command('ping')
        print("✅ Async connection successful!")
        
        # Test sync connection
        sync_client = MongoClient(connection_string)
        sync_client.admin.command('ping')
        print("✅ Sync connection successful!")
        
        # Test database access
        db = client[database_name]
        collections = await db.list_collection_names()
        print(f"✅ Database '{database_name}' accessible!")
        print(f"📚 Collections: {collections}")
        
        # Close connections
        client.close()
        sync_client.close()
        
        print("\n🎉 MongoDB Atlas connection test successful!")
        print("Your application is ready to use MongoDB Atlas!")
        
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\n🔧 Troubleshooting tips:")
        print("1. Make sure you replaced <db_password> with your actual password")
        print("2. Check if your IP is whitelisted in MongoDB Atlas")
        print("3. Verify the connection string is correct")
        return False

if __name__ == "__main__":
    # Run the test
    result = asyncio.run(test_atlas_connection())
    
    if result:
        print("\n🚀 Ready to start your application!")
        print("Run: python start_mongodb.py")
    else:
        print("\n⚠️  Please fix the connection issues before proceeding.")
