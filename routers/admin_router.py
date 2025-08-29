from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid

from auth import get_current_user, require_admin, require_admin_or_supervisor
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
async def get_admin_dashboard(current_user: User = Depends(require_admin())):
    """Get system overview statistics."""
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
async def get_all_users(current_user: User = Depends(require_admin())):
    """Get all users with their details."""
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
            
            # Add agent info if applicable
            if user["role"] == UserRole.AGENT:
                agent = await db.agents.find_one({"user_id": user["id"]})
                if agent:
                    user_data["agent_id"] = agent["agent_id"]
                    user_data["skills"] = agent["skills"]
                    user_data["languages"] = agent["languages"]
                    user_data["current_status"] = agent["current_status"]
            
            enriched_users.append(user_data)
        
        return enriched_users
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch users: {str(e)}"
        )

@router.put("/users/{user_id}")
async def manage_user(
    user_id: str,
    user_action: UserManagement,
    current_user: User = Depends(require_admin())
):
    """Manage user accounts (activate, deactivate, change role)."""
    try:
        db = get_database()
        
        # Verify user exists
        user = await db.users.find_one({"_id": user_id})
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Perform action
        if user_action.action == "activate":
            await db.users.update_one(
                {"_id": user_id},
                {"$set": {"is_active": True}}
            )
            message = "User activated successfully"
            
        elif user_action.action == "deactivate":
            await db.users.update_one(
                {"_id": user_id},
                {"$set": {"is_active": False}}
            )
            message = "User deactivated successfully"
            
        elif user_action.action == "change_role":
            # Validate role change
            if user_action.action not in [role.value for role in UserRole]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid role"
                )
            
            await db.users.update_one(
                {"_id": user_id},
                {"$set": {"role": user_action.action}}
            )
            message = "User role changed successfully"
            
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid action"
            )
        
        return {"message": message}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to manage user: {str(e)}"
        )

@router.get("/tickets/overview", response_model=Dict[str, Any])
async def get_tickets_overview(current_user: User = Depends(require_admin())):
    """Get comprehensive tickets overview."""
    try:
        db = get_database()
        
        # Get ticket counts by status
        open_tickets = await db.tickets.count_documents({"status": "open"})
        in_progress_tickets = await db.tickets.count_documents({"status": "in_progress"})
        resolved_tickets = await db.tickets.count_documents({"status": "resolved"})
        escalated_tickets = await db.tickets.count_documents({"status": "escalated"})
        
        # Get tickets by priority
        low_priority = await db.tickets.count_documents({"priority": "low"})
        medium_priority = await db.tickets.count_documents({"priority": "medium"})
        high_priority = await db.tickets.count_documents({"priority": "high"})
        urgent_priority = await db.tickets.count_documents({"priority": "urgent"})
        
        # Get tickets by category
        categories = await db.tickets.aggregate([
            {"$group": {"_id": "$category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]).to_list(length=10)
        
        # Get recent tickets
        recent_tickets = await db.tickets.find({}).sort("created_at", -1).limit(10).to_list(length=10)
        
        # Enrich recent tickets with customer info
        enriched_recent = []
        for ticket in recent_tickets:
            customer = await db.customers.find_one({"customer_id": ticket["customer_id"]})
            if customer:
                ticket["customer_name"] = f"{customer['first_name']} {customer['last_name']}"
            
            enriched_recent.append(ticket)
        
        overview = {
            "status_counts": {
                "open": open_tickets,
                "in_progress": in_progress_tickets,
                "resolved": resolved_tickets,
                "escalated": escalated_tickets
            },
            "priority_counts": {
                "low": low_priority,
                "medium": medium_priority,
                "high": high_priority,
                "urgent": urgent_priority
            },
            "category_breakdown": categories,
            "recent_tickets": enriched_recent
        }
        
        return overview
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch tickets overview: {str(e)}"
        )

@router.get("/agents/performance", response_model=List[Dict[str, Any]])
async def get_agents_performance(current_user: User = Depends(require_admin())):
    """Get performance metrics for all agents."""
    try:
        db = get_database()
        
        agents = await db.agents.find({}).to_list(length=100)
        
        performance_data = []
        for agent in agents:
            # Get agent performance metrics
            tickets_resolved = await db.tickets.count_documents({
                "agent_id": agent["agent_id"],
                "status": "resolved"
            })
            
            total_tickets = await db.tickets.count_documents({
                "agent_id": agent["agent_id"]
            })
            
            # Calculate average resolution time
            resolved_tickets = await db.tickets.find({
                "agent_id": agent["agent_id"],
                "status": "resolved",
                "resolved_at": {"$exists": True},
                "assigned_at": {"$exists": True}
            }).to_list(length=100)
            
            total_resolution_time = 0
            for ticket in resolved_tickets:
                resolution_time = (ticket["resolved_at"] - ticket["assigned_at"]).total_seconds()
                total_resolution_time += resolution_time
            
            avg_resolution_time = total_resolution_time / len(resolved_tickets) if resolved_tickets else 0
            
            # Get customer satisfaction
            feedback = await db.feedback.find({
                "ticket_id": {"$in": [t["ticket_id"] for t in resolved_tickets]}
            }).to_list(length=100)
            
            avg_satisfaction = 0
            if feedback:
                avg_satisfaction = sum(f["rating"] for f in feedback) / len(feedback)
            
            agent_performance = {
                "agent_id": agent["agent_id"],
                "user_id": agent["user_id"],
                "skills": agent["skills"],
                "languages": agent["languages"],
                "current_status": agent["current_status"],
                "tickets_resolved": tickets_resolved,
                "total_tickets": total_tickets,
                "resolution_rate": (tickets_resolved / total_tickets * 100) if total_tickets > 0 else 0,
                "avg_resolution_time_minutes": round(avg_resolution_time / 60, 2),
                "customer_satisfaction": round(avg_satisfaction, 2)
            }
            
            performance_data.append(agent_performance)
        
        # Sort by performance
        performance_data.sort(key=lambda x: x["customer_satisfaction"], reverse=True)
        
        return performance_data
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch agents performance: {str(e)}"
        )

@router.post("/knowledge-base", response_model=Dict[str, str])
async def create_knowledge_article(
    article_data: KnowledgeArticleCreate,
    current_user: User = Depends(require_admin())
):
    """Create a new knowledge base article."""
    try:
        db = get_database()
        
        new_article = KnowledgeArticle(
            title=article_data.title,
            content=article_data.content,
            category=article_data.category,
            tags=article_data.tags,
            language=article_data.language,
            created_by=current_user.id
        )
        
        result = await db.knowledge_base.insert_one(new_article.dict())
        
        return {
            "message": "Knowledge article created successfully",
            "article_id": str(result.inserted_id)
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create knowledge article: {str(e)}"
        )

@router.get("/knowledge-base", response_model=List[Dict[str, Any]])
async def get_knowledge_base(current_user: User = Depends(require_admin())):
    """Get all knowledge base articles."""
    try:
        db = get_database()
        
        articles = await db.knowledge_base.find({}).sort("created_at", -1).to_list(length=1000)
        
        return articles
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch knowledge base: {str(e)}"
        )

@router.get("/fraud-alerts", response_model=List[Dict[str, Any]])
async def get_fraud_alerts(current_user: User = Depends(require_admin())):
    """Get all fraud alerts."""
    try:
        db = get_database()
        
        alerts = await db.fraud_alerts.find({}).sort("detected_at", -1).to_list(length=1000)
        
        # Enrich with customer info
        enriched_alerts = []
        for alert in alerts:
            customer = await db.customers.find_one({"customer_id": alert["customer_id"]})
            if customer:
                alert["customer_name"] = f"{customer['first_name']} {customer['last_name']}"
                alert["customer_phone"] = customer["phone"]
            
            enriched_alerts.append(alert)
        
        return enriched_alerts
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch fraud alerts: {str(e)}"
        )

@router.put("/fraud-alerts/{alert_id}")
async def update_fraud_alert(
    alert_id: str,
    alert_update: FraudAlertUpdate,
    current_user: User = Depends(require_admin())
):
    """Update fraud alert status and assignment."""
    try:
        db = get_database()
        
        # Verify alert exists
        alert = await db.fraud_alerts.find_one({"_id": alert_id})
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fraud alert not found"
            )
        
        # Update alert
        update_data = {
            "status": alert_update.status,
            "resolution_notes": alert_update.resolution_notes
        }
        
        if alert_update.assigned_to:
            update_data["assigned_to"] = alert_update.assigned_to
        
        if alert_update.status == "resolved":
            update_data["resolved_at"] = datetime.utcnow()
        
        await db.fraud_alerts.update_one(
            {"_id": alert_id},
            {"$set": update_data}
        )
        
        return {"message": "Fraud alert updated successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update fraud alert: {str(e)}"
        )

@router.get("/system/health", response_model=Dict[str, Any])
async def get_system_health(current_user: User = Depends(require_admin())):
    """Get system health and performance metrics."""
    try:
        db = get_database()
        
        # Check database connection
        try:
            await db.command("ping")
            db_status = "healthy"
        except:
            db_status = "unhealthy"
        
        # Get system metrics
        total_users = await db.users.count_documents({})
        active_users = await db.users.count_documents({"is_active": True})
        total_customers = await db.customers.count_documents({})
        total_conversations = await db.conversations.count_documents({})
        
        # Get recent activity
        recent_conversations = await db.conversations.find({}).sort("start_time", -1).limit(5).to_list(length=5)
        recent_tickets = await db.tickets.find({}).sort("created_at", -1).limit(5).to_list(length=5)
        
        health_status = {
            "database": db_status,
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": {
                "total_users": total_users,
                "active_users": active_users,
                "total_customers": total_customers,
                "total_conversations": total_conversations
            },
            "recent_activity": {
                "conversations": recent_conversations,
                "tickets": recent_tickets
            }
        }
        
        return health_status
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch system health: {str(e)}"
        )
