from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from config import Config
import logging

logger = logging.getLogger(__name__)

class Database:
    client: AsyncIOMotorClient = None
    sync_client: MongoClient = None

async def connect_to_mongo():
    """Create database connection."""
    try:
        Database.client = AsyncIOMotorClient(Config.MONGODB_URL)
        Database.sync_client = MongoClient(Config.MONGODB_URL)
        
        # Test connection
        await Database.client.admin.command('ping')
        logger.info("Connected to MongoDB successfully!")
        
        # Create collections if they don't exist
        db = Database.client[Config.DATABASE_NAME]
        collections = [
            "users", "customers", "agents", "conversations", "tickets",
            "knowledge_base", "analytics", "fraud_alerts", "feedback",
            "training_data", "ai_models", "audit_logs"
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
    if Database.client:
        Database.client.close()
        logger.info("Closed MongoDB connection.")

def get_database():
    """Get database instance."""
    return Database.client[Config.DATABASE_NAME]

def get_sync_database():
    """Get synchronous database instance."""
    return Database.sync_client[Config.DATABASE_NAME]
