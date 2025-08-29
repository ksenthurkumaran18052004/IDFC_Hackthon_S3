from fastapi import APIRouter, HTTPException, Depends, status, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid
import logging

from auth import get_current_user, require_agent, require_admin_or_supervisor
from models import User, Agent, Ticket, Conversation, Message, TicketStatus, TicketPriority, ConversationType
from database import get_database
from ai_engine import AIEngine
import json

logger = logging.getLogger(__name__)
router = APIRouter()

# Global AI engine instance (will be set from main.py)
ai_engine: Optional[AIEngine] = None

def set_ai_engine(engine: AIEngine):
    global ai_engine
    ai_engine = engine

class AgentCreate(BaseModel):
    user_id: str
    agent_id: str
    skills: List[str]
    languages: List[str]

class AgentResponse(BaseModel):
    id: str
    user_id: str
    agent_id: str
    skills: List[str]
    languages: List[str]
    current_status: str
    assigned_tickets: List[str]
    created_at: datetime

class TicketAssignment(BaseModel):
    ticket_id: str
    agent_id: str

class TicketUpdate(BaseModel):
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    resolution_notes: Optional[str] = None

class MessageCreate(BaseModel):
    content: str
    content_type: str = "text"

# Initialize AI engine
# ai_engine = AIEngine() # This line is now handled by set_ai_engine

@router.post("/register", response_model=AgentResponse)
async def register_agent(
    agent_data: AgentCreate,
    current_user: User = Depends(require_agent)
):
    """Register a new agent."""
    try:
        db = get_database()
        
        # Check if agent already exists
        existing_agent = await db.agents.find_one({"agent_id": agent_data.agent_id})
        if existing_agent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent with this ID already exists"
            )
        
        # Create new agent
        new_agent = Agent(
            user_id=agent_data.user_id,
            agent_id=agent_data.agent_id,
            skills=agent_data.skills,
            languages=agent_data.languages,
            performance_metrics={
                "tickets_resolved": 0,
                "avg_resolution_time": 0,
                "customer_satisfaction": 0.0
            }
        )
        
        # Insert agent into database
        await db.agents.insert_one(new_agent.dict())
        
        return AgentResponse(**new_agent.dict())
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register agent: {str(e)}"
        )

@router.get("/profile/{agent_id}", response_model=AgentResponse)
async def get_agent_profile(
    agent_id: str,
    current_user: User = Depends(require_agent)
):
    """Get agent profile by ID."""
    try:
        db = get_database()
        agent = await db.agents.find_one({"agent_id": agent_id})
        
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found"
            )
        
        return AgentResponse(**agent)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch agent profile: {str(e)}"
        )

@router.get("/tickets/assigned", response_model=List[Dict[str, Any]])
async def get_assigned_tickets(current_user: User = Depends(require_agent)):
    """Get tickets assigned to the current agent."""
    try:
        db = get_database()
        
        # Get agent info
        agent = await db.agents.find_one({"user_id": current_user.id})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found"
            )
        
        # Get assigned tickets
        tickets = await db.tickets.find({"agent_id": agent["agent_id"]}).to_list(length=100)
        
        # Enrich with customer information
        enriched_tickets = []
        for ticket in tickets:
            customer = await db.customers.find_one({"customer_id": ticket["customer_id"]})
            if customer:
                ticket["customer_name"] = f"{customer['first_name']} {customer['last_name']}"
                ticket["customer_phone"] = customer["phone"]
            
            enriched_tickets.append(ticket)
        
        return enriched_tickets
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch assigned tickets: {str(e)}"
        )

@router.get("/tickets/available", response_model=List[Dict[str, Any]])
async def get_available_tickets(current_user: User = Depends(require_agent)):
    """Get available tickets that can be assigned."""
    try:
        db = get_database()
        
        # Get unassigned tickets
        tickets = await db.tickets.find({
            "agent_id": None,
            "status": {"$in": [TicketStatus.OPEN, TicketStatus.IN_PROGRESS]}
        }).to_list(length=100)
        
        # Enrich with customer information
        enriched_tickets = []
        for ticket in tickets:
            customer = await db.customers.find_one({"customer_id": ticket["customer_id"]})
            if customer:
                ticket["customer_name"] = f"{customer['first_name']} {customer['last_name']}"
                ticket["customer_phone"] = customer["phone"]
            
            enriched_tickets.append(ticket)
        
        return enriched_tickets
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch available tickets: {str(e)}"
        )

@router.post("/tickets/assign")
async def assign_ticket(
    assignment: TicketAssignment,
    current_user: User = Depends(require_agent)
):
    """Assign a ticket to an agent."""
    try:
        db = get_database()
        
        # Verify ticket exists
        ticket = await db.tickets.find_one({"ticket_id": assignment.ticket_id})
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found"
            )
        
        # Verify agent exists
        agent = await db.agents.find_one({"agent_id": assignment.agent_id})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found"
            )
        
        # Update ticket
        await db.tickets.update_one(
            {"ticket_id": assignment.ticket_id},
            {"$set": {
                "agent_id": assignment.agent_id,
                "assigned_at": datetime.utcnow(),
                "status": TicketStatus.IN_PROGRESS
            }}
        )
        
        # Update agent's assigned tickets
        await db.agents.update_one(
            {"agent_id": assignment.agent_id},
            {"$push": {"assigned_tickets": assignment.ticket_id}}
        )
        
        return {"message": "Ticket assigned successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to assign ticket: {str(e)}"
        )

@router.put("/tickets/{ticket_id}", response_model=Dict[str, str])
async def update_ticket(
    ticket_id: str,
    ticket_update: TicketUpdate,
    current_user: User = Depends(require_agent)
):
    """Update ticket status and details."""
    try:
        db = get_database()
        
        # Verify ticket exists and is assigned to current agent
        ticket = await db.tickets.find_one({"ticket_id": ticket_id})
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found"
            )
        
        # Get agent info
        agent = await db.agents.find_one({"user_id": current_user.id})
        if not agent or ticket.get("agent_id") != agent["agent_id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only update tickets assigned to you"
            )
        
        # Prepare update data
        update_data = {"updated_at": datetime.utcnow()}
        if ticket_update.status:
            update_data["status"] = ticket_update.status
            if ticket_update.status == TicketStatus.RESOLVED:
                update_data["resolved_at"] = datetime.utcnow()
        
        if ticket_update.priority:
            update_data["priority"] = ticket_update.priority
        
        if ticket_update.resolution_notes:
            update_data["resolution_notes"] = ticket_update.resolution_notes
        
        # Update ticket
        await db.tickets.update_one(
            {"ticket_id": ticket_id},
            {"$set": update_data}
        )
        
        return {"message": "Ticket updated successfully"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update ticket: {str(e)}"
        )

@router.get("/conversations/{conversation_id}", response_model=Dict[str, Any])
async def get_conversation_details(
    conversation_id: str,
    current_user: User = Depends(require_agent)
):
    """Get conversation details for agent to join."""
    try:
        db = get_database()
        
        # Get conversation
        conversation = await db.conversations.find_one({"_id": conversation_id})
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Get customer info
        customer = await db.customers.find_one({"customer_id": conversation["customer_id"]})
        if customer:
            conversation["customer_name"] = f"{customer['first_name']} {customer['last_name']}"
            conversation["customer_phone"] = customer["phone"]
            conversation["customer_email"] = customer["email"]
        
        # Get messages
        messages = conversation.get("messages", [])
        conversation["message_count"] = len(messages)
        
        return conversation
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch conversation: {str(e)}"
        )

@router.post("/conversations/{conversation_id}/join")
async def join_conversation(
    conversation_id: str,
    current_user: User = Depends(require_agent)
):
    """Join a conversation as an agent."""
    try:
        db = get_database()
        
        # Get agent info
        agent = await db.agents.find_one({"user_id": current_user.id})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found"
            )
        
        # Verify conversation exists
        conversation = await db.conversations.find_one({"_id": conversation_id})
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Update conversation with agent
        await db.conversations.update_one(
            {"_id": conversation_id},
            {"$set": {
                "agent_id": agent["agent_id"],
                "status": "agent_joined"
            }}
        )
        
        # Add agent joined message
        join_message = Message(
            sender_id=agent["agent_id"],
            sender_type="agent",
            content=f"Agent {current_user.first_name} {current_user.last_name} has joined the conversation",
            content_type="text"
        )
        
        await db.conversations.update_one(
            {"_id": conversation_id},
            {"$push": {"messages": join_message.dict()}}
        )
        
        return {"message": "Successfully joined conversation"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to join conversation: {str(e)}"
        )

@router.post("/conversations/{conversation_id}/message", response_model=Dict[str, Any])
async def send_agent_message(
    conversation_id: str,
    message_data: MessageCreate,
    current_user: User = Depends(require_agent)
):
    """Send a message as an agent in a conversation."""
    try:
        db = get_database()
        
        # Get agent info
        agent = await db.agents.find_one({"user_id": current_user.id})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found"
            )
        
        # Verify conversation exists and agent is assigned
        conversation = await db.conversations.find_one({
            "_id": conversation_id,
            "agent_id": agent["agent_id"]
        })
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or not assigned to you"
            )
        
        # Create agent message
        agent_message = Message(
            sender_id=agent["agent_id"],
            sender_type="agent",
            content=message_data.content,
            content_type=message_data.content_type
        )
        
        # Add message to conversation
        await db.conversations.update_one(
            {"_id": conversation_id},
            {"$push": {"messages": agent_message.dict()}}
        )
        
        return agent_message.dict()
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send message: {str(e)}"
        )

@router.get("/performance", response_model=Dict[str, Any])
async def get_agent_performance(current_user: User = Depends(require_agent)):
    """Get agent performance metrics."""
    try:
        db = get_database()
        
        # Get agent info
        agent = await db.agents.find_one({"user_id": current_user.id})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found"
            )
        
        # Get performance metrics
        tickets_resolved = await db.tickets.count_documents({
            "agent_id": agent["agent_id"],
            "status": TicketStatus.RESOLVED
        })
        
        total_tickets = await db.tickets.count_documents({
            "agent_id": agent["agent_id"]
        })
        
        # Calculate average resolution time
        resolved_tickets = await db.tickets.find({
            "agent_id": agent["agent_id"],
            "status": TicketStatus.RESOLVED,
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
        
        performance = {
            "agent_id": agent["agent_id"],
            "tickets_resolved": tickets_resolved,
            "total_tickets": total_tickets,
            "resolution_rate": (tickets_resolved / total_tickets * 100) if total_tickets > 0 else 0,
            "avg_resolution_time_minutes": round(avg_resolution_time / 60, 2),
            "customer_satisfaction": round(avg_satisfaction, 2),
            "current_status": agent["current_status"],
            "skills": agent["skills"],
            "languages": agent["languages"]
        }
        
        return performance
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch performance metrics: {str(e)}"
        )

@router.put("/status")
async def update_agent_status(
    status: str,
    current_user: User = Depends(require_agent)
):
    """Update agent status (available, busy, offline)."""
    try:
        db = get_database()
        
        # Get agent info
        agent = await db.agents.find_one({"user_id": current_user.id})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent profile not found"
            )
        
        # Update status
        await db.agents.update_one(
            {"user_id": current_user.id},
            {"$set": {"current_status": status}}
        )
        
        return {"message": f"Status updated to {status}"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update status: {str(e)}"
        )

@router.get("/dashboard", response_model=Dict[str, Any])
async def get_agent_dashboard(current_user: User = Depends(require_agent)):
    """Get AI-augmented agent dashboard with contextual insights."""
    try:
        db = get_database()
        
        # Get agent's assigned tickets
        tickets = await db.tickets.find({"agent_id": current_user.id}).to_list(length=50)
        
        # Get recent conversations
        conversations = await db.conversations.find({"agent_id": current_user.id}).to_list(length=20)
        
        # Calculate performance metrics
        resolved_tickets = [t for t in tickets if t["status"] == "resolved"]
        avg_resolution_time = 0
        if resolved_tickets:
            total_time = sum(
                (datetime.fromisoformat(t["resolved_at"]) - datetime.fromisoformat(t["created_at"])).total_seconds() / 60
                for t in resolved_tickets if t.get("resolved_at")
            )
            avg_resolution_time = total_time / len(resolved_tickets)
        
        # Get AI insights for agent
        ai_insights = await _generate_agent_insights(current_user.id, tickets, conversations)
        
        # Get real-time recommendations
        recommendations = await _get_agent_recommendations(current_user.id, tickets)
        
        return {
            "agent_id": current_user.id,
            "assigned_tickets": len(tickets),
            "pending_tickets": len([t for t in tickets if t["status"] == "open"]),
            "resolved_today": len([t for t in resolved_tickets if 
                                 datetime.fromisoformat(t["resolved_at"]).date() == datetime.utcnow().date()]),
            "average_resolution_time": round(avg_resolution_time, 2),
            "customer_satisfaction": 4.2,  # This would come from actual feedback
            "ai_insights": ai_insights,
            "recommendations": recommendations,
            "recent_activities": await _get_recent_activities(current_user.id),
            "performance_trend": await _get_performance_trend(current_user.id)
        }
    except Exception as e:
        logger.error(f"Error getting agent dashboard: {e}")
        raise HTTPException(status_code=500, detail="Failed to get dashboard")

@router.get("/tickets/assigned", response_model=List[Dict[str, Any]])
async def get_assigned_tickets(current_user: User = Depends(require_agent)):
    """Get tickets assigned to agent with AI-enhanced context."""
    try:
        db = get_database()
        tickets = await db.tickets.find({"agent_id": current_user.id}).to_list(length=100)
        
        # Enhance tickets with AI insights
        enhanced_tickets = []
        for ticket in tickets:
            # Get customer context
            customer = await db.customers.find_one({"customer_id": ticket["customer_id"]})
            
            # Get conversation history
            conversation = await db.conversations.find_one({"customer_id": ticket["customer_id"]})
            
            # Generate AI insights for this ticket
            ai_context = await _generate_ticket_insights(ticket, customer, conversation)
            
            enhanced_ticket = {
                **ticket,
                "customer_context": customer,
                "ai_insights": ai_context,
                "recommended_actions": ai_context.get("recommended_actions", []),
                "sentiment_analysis": ai_context.get("sentiment_analysis", {}),
                "priority_score": ai_context.get("priority_score", 0.5)
            }
            enhanced_tickets.append(enhanced_ticket)
        
        # Sort by priority score
        enhanced_tickets.sort(key=lambda x: x["priority_score"], reverse=True)
        
        return enhanced_tickets
    except Exception as e:
        logger.error(f"Error getting assigned tickets: {e}")
        raise HTTPException(status_code=500, detail="Failed to get tickets")

@router.get("/knowledge/search", response_model=List[Dict[str, Any]])
async def search_knowledge_base(
    query: str,
    category: Optional[str] = None,
    current_user: User = Depends(require_agent)
):
    """AI-powered knowledge base search with contextual relevance."""
    try:
        db = get_database()
        
        # Build search filter
        filter_query = {"is_active": True}
        if category:
            filter_query["category"] = category
        
        # Get all knowledge articles
        articles = await db.knowledge_articles.find(filter_query).to_list(length=100)
        
        if not ai_engine:
            raise HTTPException(status_code=500, detail="AI engine not available")
        
        # Use AI to rank articles by relevance
        ranked_articles = []
        for article in articles:
            relevance_score = await _calculate_article_relevance(query, article)
            ranked_articles.append({
                **article,
                "relevance_score": relevance_score
            })
        
        # Sort by relevance score
        ranked_articles.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        # Return top 10 most relevant articles
        return ranked_articles[:10]
    except Exception as e:
        logger.error(f"Error searching knowledge base: {e}")
        raise HTTPException(status_code=500, detail="Failed to search knowledge base")

@router.get("/customer/{customer_id}/insights", response_model=Dict[str, Any])
async def get_customer_insights(
    customer_id: str,
    current_user: User = Depends(require_agent)
):
    """Get comprehensive customer insights with AI analysis."""
    try:
        db = get_database()
        
        # Get customer data
        customer = await db.customers.find_one({"customer_id": customer_id})
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Get conversation history
        conversations = await db.conversations.find({"customer_id": customer_id}).to_list(length=50)
        
        # Get ticket history
        tickets = await db.tickets.find({"customer_id": customer_id}).to_list(length=50)
        
        # Get banking actions
        actions = await db.banking_actions.find({"customer_id": customer_id}).to_list(length=50)
        
        # Generate AI insights
        insights = await _generate_customer_insights(customer, conversations, tickets, actions)
        
        return {
            "customer": customer,
            "insights": insights,
            "recent_interactions": await _get_recent_customer_interactions(customer_id),
            "recommendations": await _get_customer_recommendations(customer_id),
            "risk_assessment": await _assess_customer_risk(customer_id)
        }
    except Exception as e:
        logger.error(f"Error getting customer insights: {e}")
        raise HTTPException(status_code=500, detail="Failed to get customer insights")

@router.post("/tickets/{ticket_id}/ai-assist", response_model=Dict[str, Any])
async def get_ai_assistance(
    ticket_id: str,
    current_user: User = Depends(require_agent)
):
    """Get AI assistance for ticket resolution."""
    try:
        db = get_database()
        
        # Get ticket details
        ticket = await db.tickets.find_one({"_id": ticket_id})
        if not ticket:
            raise HTTPException(status_code=404, detail="Ticket not found")
        
        # Get customer context
        customer = await db.customers.find_one({"customer_id": ticket["customer_id"]})
        
        # Get conversation history
        conversation = await db.conversations.find_one({"customer_id": ticket["customer_id"]})
        
        if not ai_engine:
            raise HTTPException(status_code=500, detail="AI engine not available")
        
        # Generate AI assistance
        assistance = await _generate_ai_assistance(ticket, customer, conversation)
        
        return {
            "ticket_id": ticket_id,
            "ai_assistance": assistance,
            "recommended_resolution": assistance.get("recommended_resolution"),
            "knowledge_articles": assistance.get("knowledge_articles", []),
            "next_best_actions": assistance.get("next_best_actions", [])
        }
    except Exception as e:
        logger.error(f"Error getting AI assistance: {e}")
        raise HTTPException(status_code=500, detail="Failed to get AI assistance")

@router.post("/conversations/{conversation_id}/join")
async def join_conversation(
    conversation_id: str,
    current_user: User = Depends(require_agent)
):
    """Join a customer conversation with AI-enhanced context."""
    try:
        db = get_database()
        
        # Get conversation
        conversation = await db.conversations.find_one({"_id": conversation_id})
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Update conversation with agent
        await db.conversations.update_one(
            {"_id": conversation_id},
            {
                "$set": {
                    "agent_id": current_user.id,
                    "status": "agent_joined",
                    "updated_at": datetime.utcnow().isoformat()
                }
            }
        )
        
        # Get AI context for the conversation
        ai_context = await _get_conversation_context(conversation)
        
        return {
            "conversation_id": conversation_id,
            "customer_id": conversation["customer_id"],
            "ai_context": ai_context,
            "conversation_summary": ai_context.get("summary"),
            "customer_sentiment": ai_context.get("sentiment"),
            "recommended_approach": ai_context.get("recommended_approach")
        }
    except Exception as e:
        logger.error(f"Error joining conversation: {e}")
        raise HTTPException(status_code=500, detail="Failed to join conversation")

# Helper functions
async def _generate_agent_insights(agent_id: str, tickets: List[Dict], conversations: List[Dict]) -> Dict[str, Any]:
    """Generate AI insights for agent performance."""
    try:
        # Analyze ticket patterns
        ticket_categories = {}
        for ticket in tickets:
            category = ticket.get("category", "general")
            ticket_categories[category] = ticket_categories.get(category, 0) + 1
        
        # Analyze conversation patterns
        avg_conversation_length = 0
        if conversations:
            total_messages = sum(len(conv.get("messages", [])) for conv in conversations)
            avg_conversation_length = total_messages / len(conversations)
        
        return {
            "top_categories": sorted(ticket_categories.items(), key=lambda x: x[1], reverse=True)[:3],
            "avg_conversation_length": round(avg_conversation_length, 2),
            "performance_trend": "improving",  # This would be calculated from historical data
            "strengths": ["Technical issues", "Customer empathy", "Quick resolution"],
            "areas_for_improvement": ["Documentation", "Proactive recommendations"]
        }
    except Exception as e:
        logger.error(f"Error generating agent insights: {e}")
        return {}

async def _get_agent_recommendations(agent_id: str, tickets: List[Dict]) -> List[Dict[str, Any]]:
    """Get AI-powered recommendations for agent."""
    recommendations = []
    
    # Analyze pending tickets
    pending_tickets = [t for t in tickets if t["status"] == "open"]
    if len(pending_tickets) > 5:
        recommendations.append({
            "type": "workload",
            "title": "High Ticket Volume",
            "description": f"You have {len(pending_tickets)} pending tickets. Consider prioritizing by urgency.",
            "priority": "high"
        })
    
    # Check for escalation opportunities
    urgent_tickets = [t for t in pending_tickets if t.get("priority") == "urgent"]
    if urgent_tickets:
        recommendations.append({
            "type": "escalation",
            "title": "Urgent Tickets Require Attention",
            "description": f"You have {len(urgent_tickets)} urgent tickets that need immediate attention.",
            "priority": "critical"
        })
    
    return recommendations

async def _generate_ticket_insights(ticket: Dict, customer: Dict, conversation: Dict) -> Dict[str, Any]:
    """Generate AI insights for a specific ticket."""
    try:
        # Analyze ticket content
        content = f"{ticket.get('title', '')} {ticket.get('description', '')}"
        
        # Calculate priority score based on multiple factors
        priority_score = 0.5
        
        # Factor in ticket priority
        priority_weights = {"low": 0.3, "medium": 0.5, "high": 0.7, "urgent": 0.9}
        priority_score += priority_weights.get(ticket.get("priority", "medium"), 0.5) * 0.3
        
        # Factor in customer risk profile
        if customer:
            risk_weights = {"low": 0.3, "medium": 0.5, "high": 0.7}
            priority_score += risk_weights.get(customer.get("risk_profile", "medium"), 0.5) * 0.2
        
        # Factor in conversation sentiment if available
        if conversation and conversation.get("sentiment_trend"):
            recent_sentiment = conversation["sentiment_trend"][-1] if conversation["sentiment_trend"] else "neutral"
            sentiment_weights = {"positive": 0.3, "neutral": 0.5, "negative": 0.7}
            priority_score += sentiment_weights.get(recent_sentiment, 0.5) * 0.2
        
        # Generate recommended actions
        recommended_actions = []
        if "card" in content.lower():
            recommended_actions.append("Verify card status and recent transactions")
        if "fraud" in content.lower() or "suspicious" in content.lower():
            recommended_actions.append("Review security logs and transaction history")
        if "balance" in content.lower():
            recommended_actions.append("Check account balance and recent transactions")
        
        return {
            "priority_score": min(priority_score, 1.0),
            "recommended_actions": recommended_actions,
            "sentiment_analysis": {"overall": "neutral", "confidence": 0.7},
            "estimated_resolution_time": "15-30 minutes",
            "complexity_level": "medium"
        }
    except Exception as e:
        logger.error(f"Error generating ticket insights: {e}")
        return {"priority_score": 0.5, "recommended_actions": []}

async def _calculate_article_relevance(query: str, article: Dict) -> float:
    """Calculate relevance score for knowledge article."""
    try:
        # Simple keyword matching for now
        # In production, this would use more sophisticated NLP
        query_words = set(query.lower().split())
        article_words = set(f"{article.get('title', '')} {article.get('content', '')}".lower().split())
        
        intersection = query_words.intersection(article_words)
        union = query_words.union(article_words)
        
        if union:
            return len(intersection) / len(union)
        return 0.0
    except Exception as e:
        logger.error(f"Error calculating article relevance: {e}")
        return 0.0

async def _generate_customer_insights(customer: Dict, conversations: List[Dict], tickets: List[Dict], actions: List[Dict]) -> Dict[str, Any]:
    """Generate comprehensive customer insights."""
    try:
        # Analyze interaction patterns
        total_interactions = len(conversations) + len(tickets)
        
        # Analyze sentiment trend
        sentiment_trend = []
        for conv in conversations:
            if conv.get("sentiment_trend"):
                sentiment_trend.extend(conv["sentiment_trend"])
        
        # Analyze frequent actions
        action_types = [action.get("action_type") for action in actions]
        frequent_actions = {}
        for action_type in action_types:
            frequent_actions[action_type] = frequent_actions.get(action_type, 0) + 1
        
        # Identify pain points
        pain_points = []
        for ticket in tickets:
            if ticket.get("priority") in ["high", "urgent"]:
                pain_points.append(ticket.get("category", "general"))
        
        return {
            "total_interactions": total_interactions,
            "sentiment_trend": sentiment_trend[-10:] if sentiment_trend else [],
            "frequent_actions": sorted(frequent_actions.items(), key=lambda x: x[1], reverse=True)[:5],
            "pain_points": list(set(pain_points)),
            "digital_adoption_score": customer.get("digital_adoption_score", 0.0),
            "risk_level": customer.get("risk_profile", "medium"),
            "preferred_language": customer.get("preferred_language", "en")
        }
    except Exception as e:
        logger.error(f"Error generating customer insights: {e}")
        return {}

async def _generate_ai_assistance(ticket: Dict, customer: Dict, conversation: Dict) -> Dict[str, Any]:
    """Generate AI assistance for ticket resolution."""
    try:
        # Analyze ticket content
        content = f"{ticket.get('title', '')} {ticket.get('description', '')}"
        
        # Generate recommended resolution based on ticket type
        recommended_resolution = "Based on the ticket content, I recommend the following approach:"
        
        if "card" in content.lower():
            recommended_resolution += "\n1. Verify card status and recent transactions\n2. Check for any security alerts\n3. Guide customer through card management options"
        elif "balance" in content.lower():
            recommended_resolution += "\n1. Check account balance and recent transactions\n2. Verify any pending transactions\n3. Explain balance calculation if needed"
        elif "fraud" in content.lower():
            recommended_resolution += "\n1. Review security logs immediately\n2. Check for suspicious transactions\n3. Guide customer through security measures"
        else:
            recommended_resolution += "\n1. Understand the customer's specific concern\n2. Provide relevant information and solutions\n3. Follow up to ensure resolution"
        
        return {
            "recommended_resolution": recommended_resolution,
            "knowledge_articles": [],  # Would be populated with relevant articles
            "next_best_actions": [
                "Acknowledge the customer's concern",
                "Provide immediate assistance",
                "Follow up within 24 hours"
            ],
            "estimated_resolution_time": "15-30 minutes",
            "escalation_needed": ticket.get("priority") == "urgent"
        }
    except Exception as e:
        logger.error(f"Error generating AI assistance: {e}")
        return {"recommended_resolution": "Unable to generate AI assistance at this time."}

async def _get_conversation_context(conversation: Dict) -> Dict[str, Any]:
    """Get AI context for a conversation."""
    try:
        messages = conversation.get("messages", [])
        
        # Analyze conversation sentiment
        sentiment_scores = []
        for msg in messages:
            if msg.get("sentiment"):
                sentiment_scores.append(msg["sentiment"])
        
        overall_sentiment = "neutral"
        if sentiment_scores:
            positive_count = sum(1 for s in sentiment_scores if s == "positive")
            negative_count = sum(1 for s in sentiment_scores if s == "negative")
            if positive_count > negative_count:
                overall_sentiment = "positive"
            elif negative_count > positive_count:
                overall_sentiment = "negative"
        
        # Generate conversation summary
        summary = f"Conversation with {len(messages)} messages. Overall sentiment: {overall_sentiment}"
        
        # Determine recommended approach
        if overall_sentiment == "negative":
            recommended_approach = "Focus on empathy and quick resolution"
        elif overall_sentiment == "positive":
            recommended_approach = "Maintain positive engagement and offer additional services"
        else:
            recommended_approach = "Provide clear, helpful information"
        
        return {
            "summary": summary,
            "sentiment": overall_sentiment,
            "recommended_approach": recommended_approach,
            "message_count": len(messages),
            "duration": conversation.get("duration", 0)
        }
    except Exception as e:
        logger.error(f"Error getting conversation context: {e}")
        return {"summary": "Unable to analyze conversation", "sentiment": "neutral"}

async def _get_recent_activities(agent_id: str) -> List[Dict[str, Any]]:
    """Get recent activities for agent."""
    try:
        db = get_database()
        
        # Get recent tickets
        recent_tickets = await db.tickets.find(
            {"agent_id": agent_id},
            sort=[("updated_at", -1)]
        ).to_list(length=10)
        
        activities = []
        for ticket in recent_tickets:
            activities.append({
                "type": "ticket",
                "action": f"Updated ticket: {ticket.get('title', 'N/A')}",
                "timestamp": ticket.get("updated_at"),
                "status": ticket.get("status")
            })
        
        return activities
    except Exception as e:
        logger.error(f"Error getting recent activities: {e}")
        return []

async def _get_performance_trend(agent_id: str) -> List[Dict[str, Any]]:
    """Get performance trend for agent."""
    try:
        # This would calculate actual performance metrics over time
        # For now, return sample data
        return [
            {"date": "2024-01-01", "tickets_resolved": 5, "satisfaction": 4.2},
            {"date": "2024-01-02", "tickets_resolved": 7, "satisfaction": 4.5},
            {"date": "2024-01-03", "tickets_resolved": 6, "satisfaction": 4.3}
        ]
    except Exception as e:
        logger.error(f"Error getting performance trend: {e}")
        return []

async def _get_recent_customer_interactions(customer_id: str) -> List[Dict[str, Any]]:
    """Get recent customer interactions."""
    try:
        db = get_database()
        
        # Get recent conversations and tickets
        conversations = await db.conversations.find(
            {"customer_id": customer_id},
            sort=[("updated_at", -1)]
        ).to_list(length=5)
        
        tickets = await db.tickets.find(
            {"customer_id": customer_id},
            sort=[("updated_at", -1)]
        ).to_list(length=5)
        
        interactions = []
        for conv in conversations:
            interactions.append({
                "type": "conversation",
                "timestamp": conv.get("updated_at"),
                "summary": f"Conversation with {len(conv.get('messages', []))} messages"
            })
        
        for ticket in tickets:
            interactions.append({
                "type": "ticket",
                "timestamp": ticket.get("updated_at"),
                "summary": f"Ticket: {ticket.get('title', 'N/A')} - {ticket.get('status', 'N/A')}"
            })
        
        # Sort by timestamp
        interactions.sort(key=lambda x: x["timestamp"], reverse=True)
        return interactions[:10]
    except Exception as e:
        logger.error(f"Error getting recent customer interactions: {e}")
        return []

async def _get_customer_recommendations(customer_id: str) -> List[Dict[str, Any]]:
    """Get recommendations for customer."""
    try:
        db = get_database()
        
        # Get customer data
        customer = await db.customers.find_one({"customer_id": customer_id})
        if not customer:
            return []
        
        recommendations = []
        
        # Check digital adoption score
        if customer.get("digital_adoption_score", 0) < 0.5:
            recommendations.append({
                "type": "digital_adoption",
                "title": "Enhance Digital Banking Experience",
                "description": "Customer has low digital adoption. Recommend mobile app features.",
                "priority": "medium"
            })
        
        # Check risk profile
        if customer.get("risk_profile") == "high":
            recommendations.append({
                "type": "security",
                "title": "Enhanced Security Features",
                "description": "Customer has high-risk profile. Recommend additional security measures.",
                "priority": "high"
            })
        
        return recommendations
    except Exception as e:
        logger.error(f"Error getting customer recommendations: {e}")
        return []

async def _assess_customer_risk(customer_id: str) -> Dict[str, Any]:
    """Assess customer risk level."""
    try:
        db = get_database()
        
        # Get customer data and recent activities
        customer = await db.customers.find_one({"customer_id": customer_id})
        tickets = await db.tickets.find({"customer_id": customer_id}).to_list(length=50)
        actions = await db.banking_actions.find({"customer_id": customer_id}).to_list(length=50)
        
        # Calculate risk score
        risk_score = 0.5  # Base score
        
        # Factor in ticket history
        urgent_tickets = [t for t in tickets if t.get("priority") == "urgent"]
        risk_score += len(urgent_tickets) * 0.1
        
        # Factor in security-related actions
        security_actions = [a for a in actions if "security" in a.get("action_type", "").lower()]
        risk_score += len(security_actions) * 0.05
        
        # Determine risk level
        if risk_score > 0.7:
            risk_level = "high"
        elif risk_score > 0.4:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "risk_score": min(risk_score, 1.0),
            "risk_level": risk_level,
            "factors": {
                "urgent_tickets": len(urgent_tickets),
                "security_actions": len(security_actions),
                "base_risk_profile": customer.get("risk_profile", "medium") if customer else "medium"
            },
            "recommendations": [
                "Monitor account activity closely" if risk_level == "high" else "Regular account review",
                "Enable enhanced security features" if risk_level in ["medium", "high"] else "Standard security measures"
            ]
        }
    except Exception as e:
        logger.error(f"Error assessing customer risk: {e}")
        return {"risk_score": 0.5, "risk_level": "medium", "factors": {}, "recommendations": []}
