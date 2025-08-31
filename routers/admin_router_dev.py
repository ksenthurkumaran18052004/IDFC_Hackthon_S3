from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid

from models import User, UserRole, Customer, Agent, Ticket, Conversation, KnowledgeArticle, FraudAlert
from database import get_database
from ai_engine import AIEngine

router = APIRouter()

class SystemStats(BaseModel):
    total_customers: int
    total_agents: int
    total_tickets: int
    active_conversations: int
    avg_response_time: float
    customer_satisfaction: float

class UserManagement(BaseModel):
    user_id: str
    action: str  # activate, deactivate, change_role

class KnowledgeArticleCreate(BaseModel):
    title: str
    content: str
    category: str
    tags: List[str] = []
    language: str = "en"

class FraudAlertUpdate(BaseModel):
    status: str
    resolution_notes: str
    assigned_to: Optional[str] = None

# Initialize AI engine
ai_engine = AIEngine()

@router.get("/dashboard", response_model=SystemStats)
async def get_admin_dashboard():
    """Get system overview statistics - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        # Get counts
        total_customers = await db.customers.count_documents({})
        total_agents = await db.agents.count_documents({})
        total_tickets = await db.tickets.count_documents({})
        active_conversations = await db.conversations.count_documents({"status": "active"})
        
        # Calculate average response time
        conversations = await db.conversations.find({
            "end_time": {"$exists": True},
            "duration": {"$exists": True}
        }).to_list(length=1000)
        
        total_response_time = 0
        for conv in conversations:
            total_response_time += conv.get("duration", 0)
        
        avg_response_time = total_response_time / len(conversations) if conversations else 0
        
        # Calculate customer satisfaction
        feedback = await db.feedback.find({}).to_list(length=1000)
        avg_satisfaction = 0
        if feedback:
            avg_satisfaction = sum(f.get("rating", 0) for f in feedback) / len(feedback)
        
        stats = SystemStats(
            total_customers=total_customers,
            total_agents=total_agents,
            total_tickets=total_tickets,
            active_conversations=active_conversations,
            avg_response_time=round(avg_response_time / 60, 2),  # Convert to minutes
            customer_satisfaction=round(avg_satisfaction, 2)
        )
        
        return stats
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch dashboard stats: {str(e)}"
        )

@router.get("/users", response_model=List[Dict[str, Any]])
async def get_all_users():
    """Get all users with their details - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        users = await db.users.find({}).to_list(length=1000)
        
        # Enrich user data
        enriched_users = []
        for user in users:
            user_data = {
                "id": user["id"],
                "email": user["email"],
                "first_name": user["first_name"],
                "last_name": user["last_name"],
                "role": user["role"],
                "is_active": user["is_active"],
                "created_at": user["created_at"],
                "last_login": user.get("last_login")
            }
            enriched_users.append(user_data)
        
        return enriched_users
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch users: {str(e)}"
        )

@router.get("/agents/performance", response_model=List[Dict[str, Any]])
async def get_agents_performance():
    """Get agents performance metrics - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        # Get all agents
        agents = await db.agents.find({}).to_list(length=1000)
        
        # Enrich with performance data
        enriched_agents = []
        for agent in agents:
            agent_data = {
                "agent_id": agent.get("agent_id", agent.get("id", "Unknown")),
                "skills": agent.get("skills", []),
                "languages": agent.get("languages", []),
                "current_status": agent.get("status", "Available"),
                "tickets_resolved": agent.get("tickets_resolved", 0),
                "resolution_rate": agent.get("resolution_rate", 95.0),
                "avg_resolution_time_minutes": agent.get("avg_resolution_time", 15)
            }
            enriched_agents.append(agent_data)
        
        return enriched_agents
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch agents performance: {str(e)}"
        )

@router.get("/tickets/overview", response_model=Dict[str, Any])
async def get_tickets_overview():
    """Get tickets overview - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        # Get ticket counts by status
        open_tickets = await db.tickets.count_documents({"status": "open"})
        in_progress_tickets = await db.tickets.count_documents({"status": "in_progress"})
        resolved_tickets = await db.tickets.count_documents({"status": "resolved"})
        closed_tickets = await db.tickets.count_documents({"status": "closed"})
        
        # Get recent tickets
        recent_tickets = await db.tickets.find({}).sort("created_at", -1).limit(10).to_list(length=10)
        
        overview = {
            "counts": {
                "open": open_tickets,
                "in_progress": in_progress_tickets,
                "resolved": resolved_tickets,
                "closed": closed_tickets,
                "total": open_tickets + in_progress_tickets + resolved_tickets + closed_tickets
            },
            "recent_tickets": recent_tickets
        }
        
        return overview
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch tickets overview: {str(e)}"
        )

@router.get("/knowledge-base", response_model=List[Dict[str, Any]])
async def get_knowledge_base():
    """Get knowledge base articles - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        articles = await db.knowledge_base.find({}).to_list(length=1000)
        
        # Format articles
        formatted_articles = []
        for article in articles:
            article_data = {
                "id": article.get("id", str(article.get("_id"))),
                "title": article.get("title", "Untitled"),
                "content": article.get("content", ""),
                "category": article.get("category", "General"),
                "tags": article.get("tags", []),
                "language": article.get("language", "en"),
                "created_at": article.get("created_at"),
                "updated_at": article.get("updated_at")
            }
            formatted_articles.append(article_data)
        
        return formatted_articles
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch knowledge base: {str(e)}"
        )

@router.get("/system/health", response_model=Dict[str, Any])
async def get_system_health():
    """Get system health status - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        # Check database connection
        await db.admin.command('ping')
        db_status = "healthy"
        
        # Get collection counts
        collections = ["users", "customers", "agents", "tickets", "conversations"]
        collection_status = {}
        
        for collection in collections:
            try:
                count = await db[collection].count_documents({})
                collection_status[collection] = {
                    "status": "healthy",
                    "count": count
                }
            except Exception:
                collection_status[collection] = {
                    "status": "error",
                    "count": 0
                }
        
        health_data = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "database": db_status,
            "collections": collection_status,
            "version": "1.0.0-dev"
        }
        
        return health_data
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch system health: {str(e)}"
        )

@router.get("/fraud-alerts", response_model=List[Dict[str, Any]])
async def get_fraud_alerts():
    """Get fraud alerts - DEV MODE (no auth required)."""
    try:
        db = get_database()
        
        alerts = await db.fraud_alerts.find({}).to_list(length=1000)
        
        # Format alerts
        formatted_alerts = []
        for alert in alerts:
            alert_data = {
                "id": alert.get("id", str(alert.get("_id"))),
                "customer_id": alert.get("customer_id"),
                "alert_type": alert.get("alert_type", "Unknown"),
                "severity": alert.get("severity", "Medium"),
                "status": alert.get("status", "Open"),
                "description": alert.get("description", ""),
                "created_at": alert.get("created_at"),
                "resolved_at": alert.get("resolved_at")
            }
            formatted_alerts.append(alert_data)
        
        return formatted_alerts
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch fraud alerts: {str(e)}"
        )
