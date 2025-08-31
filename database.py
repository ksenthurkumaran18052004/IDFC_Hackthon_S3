"""
Database connection and management for GenAI Banking CX Platform
"""

import logging
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from config import MONGODB_URL, DATABASE_NAME, USE_LOCAL_DATABASE

logger = logging.getLogger(__name__)

class Database:
    """Database connection manager."""
    client: AsyncIOMotorClient = None
    sync_client: MongoClient = None

async def connect_to_mongo():
    """Create database connection."""
    try:
        if USE_LOCAL_DATABASE:
            logger.info("Using local database")
            return True
            
        Database.client = AsyncIOMotorClient(MONGODB_URL)
        Database.sync_client = MongoClient(MONGODB_URL)
        
        # Test connection
        await Database.client.admin.command('ping')
        logger.info("Connected to MongoDB successfully!")
        
        # Create collections if they don't exist
        db = Database.client[DATABASE_NAME]
        collections = [
            "users", "customers", "agents", "conversations", "tickets",
            "knowledge_base", "analytics", "fraud_alerts", "feedback",
            "training_data", "ai_models", "audit_logs", "admin_users"
        ]
        
        for collection in collections:
            if collection not in await db.list_collection_names():
                await db.create_collection(collection)
                logger.info(f"Created collection: {collection}")
        
        # Create indexes
        await db.users.create_index("email", unique=True)
        await db.customers.create_index("customer_id", unique=True)
        await db.conversations.create_index("customer_id")
        await db.conversations.create_index("timestamp")
        await db.tickets.create_index("ticket_id", unique=True)
        await db.fraud_alerts.create_index("timestamp")
        
        return True
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        return False

async def close_mongo_connection():
    """Close database connection."""
    try:
        if Database.client:
            Database.client.close()
        if Database.sync_client:
            Database.sync_client.close()
        logger.info("Closed database connection.")
    except Exception as e:
        logger.error(f"Error closing database connection: {e}")

def get_database():
    """Get database instance."""
    if USE_LOCAL_DATABASE:
        from pathlib import Path
        import json
        
        class LocalDatabase:
            def __init__(self):
                self.data_dir = Path("data")
                self.data_dir.mkdir(exist_ok=True)
                
                # Create collection attributes for easy access
                self.users = self.get_collection("users")
                self.customers = self.get_collection("customers")
                self.agents = self.get_collection("agents")
                self.conversations = self.get_collection("conversations")
                self.tickets = self.get_collection("tickets")
                self.knowledge_base = self.get_collection("knowledge_base")
                self.analytics = self.get_collection("analytics")
                self.fraud_alerts = self.get_collection("fraud_alerts")
                self.feedback = self.get_collection("feedback")
                self.training_data = self.get_collection("training_data")
                self.ai_models = self.get_collection("ai_models")
                self.audit_logs = self.get_collection("audit_logs")
                self.admin_users = self.get_collection("admin_users")
                
            def get_collection(self, name):
                return LocalCollection(name, self.data_dir)
                
        class LocalCollection:
            def __init__(self, name, data_dir):
                self.name = name
                self.file_path = data_dir / f"{name}.json"
                self.file_path.parent.mkdir(exist_ok=True)
                if not self.file_path.exists():
                    with open(self.file_path, 'w') as f:
                        json.dump([], f)
                        
            def insert_one(self, data):
                with open(self.file_path, 'r') as f:
                    items = json.load(f)
                items.append(data)
                with open(self.file_path, 'w') as f:
                    json.dump(items, f, indent=2)
                return {"inserted_id": len(items)}
                
            def find(self, query=None):
                with open(self.file_path, 'r') as f:
                    items = json.load(f)
                if query:
                    # Simple query matching
                    results = []
                    for item in items:
                        match = True
                        for key, value in query.items():
                            if key not in item or item[key] != value:
                                match = False
                                break
                        if match:
                            results.append(item)
                    return results
                return items
                
            def find_one(self, query=None):
                results = self.find(query)
                return results[0] if results else None
                
            def update_one(self, query, update):
                with open(self.file_path, 'r') as f:
                    items = json.load(f)
                for i, item in enumerate(items):
                    match = True
                    for key, value in query.items():
                        if key not in item or item[key] != value:
                            match = False
                            break
                    if match:
                        items[i].update(update.get("$set", {}))
                        with open(self.file_path, 'w') as f:
                            json.dump(items, f, indent=2)
                        return {"modified_count": 1}
                return {"modified_count": 0}
                
            def delete_one(self, query):
                with open(self.file_path, 'r') as f:
                    items = json.load(f)
                for i, item in enumerate(items):
                    match = True
                    for key, value in query.items():
                        if key not in item or item[key] != value:
                            match = False
                            break
                    if match:
                        del items[i]
                        with open(self.file_path, 'w') as f:
                            json.dump(items, f, indent=2)
                        return {"deleted_count": 1}
                return {"deleted_count": 0}
                
            def count_documents(self, query=None):
                items = self.find(query)
                return len(items)
                
            def create_index(self, field, unique=False):
                # Local database doesn't need indexes
                pass
                
        return LocalDatabase()
    else:
        return Database.client[DATABASE_NAME]

def get_sync_database():
    """Get synchronous database instance."""
    if USE_LOCAL_DATABASE:
        return get_database()
    else:
        return Database.sync_client[DATABASE_NAME]
