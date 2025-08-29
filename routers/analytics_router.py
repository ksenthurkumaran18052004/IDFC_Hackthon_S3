from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import uuid

from auth import get_current_user, require_admin_or_supervisor
from models import User, UserRole, Customer, Agent, Ticket, Conversation
from database import get_database
from ai_engine import AIEngine

router = APIRouter()

class AnalyticsRequest(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    category: Optional[str] = None
    agent_id: Optional[str] = None

class CustomerJourneyAnalytics(BaseModel):
    customer_id: str
    total_interactions: int
    avg_sentiment: float
    pain_points: List[Dict[str, Any]]
    next_best_action: str
    engagement_score: float

class PerformanceMetrics(BaseModel):
    metric_name: str
    current_value: float
    previous_value: float
    change_percentage: float
    trend: str

class CustomerExperienceKPIs(BaseModel):
    csat: float
    nps: float
    digital_adoption_rate: float

class OperationalEfficiencyKPIs(BaseModel):
    aht_minutes: float
    fcr_rate: float
    cost_to_serve: float

class ComplianceRiskKPIs(BaseModel):
    data_privacy_incidents: int
    audit_log_coverage: float
    ethical_ai_compliance: float
    pii_in_requests_rate: float

# Initialize AI engine
ai_engine = AIEngine()

@router.get("/overview", response_model=Dict[str, Any])
async def get_analytics_overview(
    current_user: User = Depends(require_admin_or_supervisor()),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Get comprehensive analytics overview."""
    try:
        db = get_database()
        
        # Set default date range if not provided
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        # Get conversation analytics
        conversations = await db.conversations.find({
            "start_time": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        total_conversations = len(conversations)
        avg_conversation_duration = 0
        if conversations:
            total_duration = sum(conv.get("duration", 0) for conv in conversations)
            avg_conversation_duration = total_duration / len(conversations)
        
        # Get sentiment analysis
        sentiment_data = []
        for conv in conversations:
            for msg in conv.get("sentiment_trend", []):
                sentiment_data.append(msg)
        
        positive_sentiment = len([s for s in sentiment_data if s.get("sentiment") == "positive"])
        negative_sentiment = len([s for s in sentiment_data if s.get("sentiment") == "negative"])
        neutral_sentiment = len([s for s in sentiment_data if s.get("sentiment") == "neutral"])
        
        # Get ticket analytics
        tickets = await db.tickets.find({
            "created_at": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        total_tickets = len(tickets)
        resolved_tickets = len([t for t in tickets if t.get("status") == "resolved"])
        resolution_rate = (resolved_tickets / total_tickets * 100) if total_tickets > 0 else 0
        
        # Get customer satisfaction
        feedback = await db.feedback.find({
            "created_at": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        avg_satisfaction = 0
        if feedback:
            avg_satisfaction = sum(f["rating"] for f in feedback) / len(feedback)
        
        overview = {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            },
            "conversations": {
                "total": total_conversations,
                "avg_duration_minutes": round(avg_conversation_duration / 60, 2),
                "sentiment_breakdown": {
                    "positive": positive_sentiment,
                    "negative": negative_sentiment,
                    "neutral": neutral_sentiment
                }
            },
            "tickets": {
                "total": total_tickets,
                "resolved": resolved_tickets,
                "resolution_rate": round(resolution_rate, 2)
            },
            "customer_satisfaction": round(avg_satisfaction, 2)
        }
        
        return overview
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch analytics overview: {str(e)}"
        )

@router.get("/customer-journey/{customer_id}", response_model=CustomerJourneyAnalytics)
async def get_customer_journey_analytics(
    customer_id: str,
    current_user: User = Depends(require_admin_or_supervisor())
):
    """Get detailed customer journey analytics."""
    try:
        db = get_database()
        
        # Get customer info
        customer = await db.customers.find_one({"customer_id": customer_id})
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Customer not found"
            )
        
        # Get all interactions for the customer
        conversations = await db.conversations.find({"customer_id": customer_id}).to_list(length=1000)
        tickets = await db.tickets.find({"customer_id": customer_id}).to_list(length=1000)
        feedback = await db.feedback.find({"customer_id": customer_id}).to_list(length=1000)
        
        # Analyze interactions
        total_interactions = len(conversations) + len(tickets)
        
        # Calculate average sentiment
        sentiment_scores = []
        for conv in conversations:
            for msg in conv.get("sentiment_trend", []):
                if msg.get("sentiment") == "positive":
                    sentiment_scores.append(1.0)
                elif msg.get("sentiment") == "negative":
                    sentiment_scores.append(0.0)
                else:
                    sentiment_scores.append(0.5)
        
        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0.5
        
        # Identify pain points
        pain_points = []
        for conv in conversations:
            if conv.get("customer_satisfaction", 5) < 3:
                pain_points.append({
                    "timestamp": conv.get("start_time"),
                    "type": "conversation",
                    "issue": "Low satisfaction",
                    "score": conv.get("customer_satisfaction")
                })
        
        for ticket in tickets:
            if ticket.get("status") in ["escalated", "open"]:
                pain_points.append({
                    "timestamp": ticket.get("created_at"),
                    "type": "ticket",
                    "issue": f"Ticket {ticket.get('status')}",
                    "ticket_id": ticket.get("ticket_id")
                })
        
        # Predict next best action
        if avg_sentiment < 0.3:
            next_best_action = "proactive_support"
        elif avg_sentiment < 0.6:
            next_best_action = "follow_up"
        else:
            next_best_action = "upsell_opportunity"
        
        # Calculate engagement score
        recent_interactions = len([c for c in conversations if c.get("start_time") > datetime.utcnow() - timedelta(days=7)])
        engagement_score = min(recent_interactions / 7.0, 1.0)  # Normalize to 0-1
        
        analytics = CustomerJourneyAnalytics(
            customer_id=customer_id,
            total_interactions=total_interactions,
            avg_sentiment=round(avg_sentiment, 2),
            pain_points=pain_points,
            next_best_action=next_best_action,
            engagement_score=round(engagement_score, 2)
        )
        
        return analytics
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch customer journey analytics: {str(e)}"
        )

@router.get("/performance-trends", response_model=List[PerformanceMetrics])
async def get_performance_trends(
    current_user: User = Depends(require_admin_or_supervisor()),
    days: int = 30
):
    """Get performance trends over time."""
    try:
        db = get_database()
        
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        mid_date = start_date + timedelta(days=days//2)
        
        # Get current period data
        current_conversations = await db.conversations.find({
            "start_time": {"$gte": mid_date, "$lte": end_date}
        }).to_list(length=10000)
        
        current_tickets = await db.tickets.find({
            "created_at": {"$gte": mid_date, "$lte": end_date}
        }).to_list(length=10000)
        
        current_feedback = await db.feedback.find({
            "created_at": {"$gte": mid_date, "$lte": end_date}
        }).to_list(length=10000)
        
        # Get previous period data
        previous_conversations = await db.conversations.find({
            "start_time": {"$gte": start_date, "$lt": mid_date}
        }).to_list(length=10000)
        
        previous_tickets = await db.tickets.find({
            "created_at": {"$gte": start_date, "$lt": mid_date}
        }).to_list(length=10000)
        
        previous_feedback = await db.feedback.find({
            "created_at": {"$gte": start_date, "$lt": mid_date}
        }).to_list(length=10000)
        
        # Calculate metrics
        metrics = []
        
        # Conversation duration
        current_avg_duration = 0
        if current_conversations:
            total_duration = sum(conv.get("duration", 0) for conv in current_conversations)
            current_avg_duration = total_duration / len(current_conversations)
        
        previous_avg_duration = 0
        if previous_conversations:
            total_duration = sum(conv.get("duration", 0) for conv in previous_conversations)
            previous_avg_duration = total_duration / len(previous_conversations)
        
        duration_change = ((current_avg_duration - previous_avg_duration) / previous_avg_duration * 100) if previous_avg_duration > 0 else 0
        
        metrics.append(PerformanceMetrics(
            metric_name="Average Conversation Duration (minutes)",
            current_value=round(current_avg_duration / 60, 2),
            previous_value=round(previous_avg_duration / 60, 2),
            change_percentage=round(duration_change, 2),
            trend="improving" if duration_change < 0 else "declining"
        ))
        
        # Ticket resolution rate
        current_resolved = len([t for t in current_tickets if t.get("status") == "resolved"])
        current_resolution_rate = (current_resolved / len(current_tickets) * 100) if current_tickets else 0
        
        previous_resolved = len([t for t in previous_tickets if t.get("status") == "resolved"])
        previous_resolution_rate = (previous_resolved / len(previous_tickets) * 100) if previous_tickets else 0
        
        resolution_change = ((current_resolution_rate - previous_resolution_rate) / previous_resolution_rate * 100) if previous_resolution_rate > 0 else 0
        
        metrics.append(PerformanceMetrics(
            metric_name="Ticket Resolution Rate (%)",
            current_value=round(current_resolution_rate, 2),
            previous_value=round(previous_resolution_rate, 2),
            change_percentage=round(resolution_change, 2),
            trend="improving" if resolution_change > 0 else "declining"
        ))
        
        # Customer satisfaction
        current_satisfaction = 0
        if current_feedback:
            current_satisfaction = sum(f["rating"] for f in current_feedback) / len(current_feedback)
        
        previous_satisfaction = 0
        if previous_feedback:
            previous_satisfaction = sum(f["rating"] for f in previous_feedback) / len(previous_feedback)
        
        satisfaction_change = ((current_satisfaction - previous_satisfaction) / previous_satisfaction * 100) if previous_satisfaction > 0 else 0
        
        metrics.append(PerformanceMetrics(
            metric_name="Customer Satisfaction (1-5)",
            current_value=round(current_satisfaction, 2),
            previous_value=round(previous_satisfaction, 2),
            change_percentage=round(satisfaction_change, 2),
            trend="improving" if satisfaction_change > 0 else "declining"
        ))
        
        return metrics
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch performance trends: {str(e)}"
        )

@router.get("/agent-performance/{agent_id}", response_model=Dict[str, Any])
async def get_agent_performance_analytics(
    agent_id: str,
    current_user: User = Depends(require_admin_or_supervisor()),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Get detailed performance analytics for a specific agent."""
    try:
        db = get_database()
        
        # Verify agent exists
        agent = await db.agents.find_one({"agent_id": agent_id})
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found"
            )
        
        # Set default date range
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        # Get agent's tickets
        tickets = await db.tickets.find({
            "agent_id": agent_id,
            "created_at": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        # Get agent's conversations
        conversations = await db.conversations.find({
            "agent_id": agent_id,
            "start_time": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        # Calculate metrics
        total_tickets = len(tickets)
        resolved_tickets = len([t for t in tickets if t.get("status") == "resolved"])
        resolution_rate = (resolved_tickets / total_tickets * 100) if total_tickets > 0 else 0
        
        # Calculate average resolution time
        resolved_tickets_with_time = [t for t in tickets if t.get("status") == "resolved" and t.get("resolved_at") and t.get("assigned_at")]
        total_resolution_time = 0
        for ticket in resolved_tickets_with_time:
            resolution_time = (ticket["resolved_at"] - ticket["assigned_at"]).total_seconds()
            total_resolution_time += resolution_time
        
        avg_resolution_time = total_resolution_time / len(resolved_tickets_with_time) if resolved_tickets_with_time else 0
        
        # Get customer satisfaction
        feedback = await db.feedback.find({
            "ticket_id": {"$in": [t["ticket_id"] for t in tickets]}
        }).to_list(length=1000)
        
        avg_satisfaction = 0
        if feedback:
            avg_satisfaction = sum(f["rating"] for f in feedback) / len(feedback)
        
        # Get conversation metrics
        total_conversations = len(conversations)
        avg_conversation_duration = 0
        if conversations:
            total_duration = sum(conv.get("duration", 0) for conv in conversations)
            avg_conversation_duration = total_duration / len(conversations)
        
        # Get sentiment analysis
        sentiment_data = []
        for conv in conversations:
            for msg in conv.get("sentiment_trend", []):
                sentiment_data.append(msg)
        
        positive_sentiment = len([s for s in sentiment_data if s.get("sentiment") == "positive"])
        negative_sentiment = len([s for s in sentiment_data if s.get("sentiment") == "negative"])
        
        # Calculate efficiency score
        efficiency_score = 0
        if total_tickets > 0 and avg_resolution_time > 0:
            # Higher score for faster resolution and higher resolution rate
            time_score = max(0, 100 - (avg_resolution_time / 3600))  # Normalize to hours
            resolution_score = resolution_rate
            efficiency_score = (time_score + resolution_score) / 2
        
        analytics = {
            "agent_id": agent_id,
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            },
            "ticket_metrics": {
                "total_tickets": total_tickets,
                "resolved_tickets": resolved_tickets,
                "resolution_rate": round(resolution_rate, 2),
                "avg_resolution_time_minutes": round(avg_resolution_time / 60, 2)
            },
            "conversation_metrics": {
                "total_conversations": total_conversations,
                "avg_duration_minutes": round(avg_conversation_duration / 60, 2),
                "sentiment_breakdown": {
                    "positive": positive_sentiment,
                    "negative": negative_sentiment
                }
            },
            "customer_satisfaction": round(avg_satisfaction, 2),
            "efficiency_score": round(efficiency_score, 2),
            "skills": agent.get("skills", []),
            "languages": agent.get("languages", [])
        }
        
        return analytics
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch agent performance analytics: {str(e)}"
        )

@router.get("/fraud-detection", response_model=Dict[str, Any])
async def get_fraud_detection_analytics(
    current_user: User = Depends(require_admin_or_supervisor()),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Get fraud detection analytics and patterns."""
    try:
        db = get_database()
        
        # Set default date range
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        # Get fraud alerts
        fraud_alerts = await db.fraud_alerts.find({
            "detected_at": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=1000)
        
        # Get conversations with high fraud scores
        conversations = await db.conversations.find({
            "start_time": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        # Analyze fraud patterns
        total_alerts = len(fraud_alerts)
        resolved_alerts = len([a for a in fraud_alerts if a.get("status") == "resolved"])
        false_positives = len([a for a in fraud_alerts if a.get("status") == "resolved" and "false_positive" in a.get("resolution_notes", "").lower()])
        
        # Get fraud by severity
        severity_breakdown = {}
        for alert in fraud_alerts:
            severity = alert.get("severity", "unknown")
            severity_breakdown[severity] = severity_breakdown.get(severity, 0) + 1
        
        # Get fraud by type
        type_breakdown = {}
        for alert in fraud_alerts:
            alert_type = alert.get("alert_type", "unknown")
            type_breakdown[alert_type] = type_breakdown.get(alert_type, 0) + 1
        
        # Calculate detection accuracy
        accuracy = ((resolved_alerts - false_positives) / resolved_alerts * 100) if resolved_alerts > 0 else 0
        
        analytics = {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            },
            "overview": {
                "total_alerts": total_alerts,
                "resolved_alerts": resolved_alerts,
                "false_positives": false_positives,
                "detection_accuracy": round(accuracy, 2)
            },
            "severity_breakdown": severity_breakdown,
            "type_breakdown": type_breakdown,
            "recent_alerts": fraud_alerts[:10]  # Last 10 alerts
        }
        
        return analytics
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch fraud detection analytics: {str(e)}"
        )

@router.get("/multilingual-support", response_model=Dict[str, Any])
async def get_multilingual_support_analytics(
    current_user: User = Depends(require_admin_or_supervisor()),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Get multilingual support analytics."""
    try:
        db = get_database()
        
        # Set default date range
        if not start_date:
            start_date = datetime.utcnow() - timedelta(days=30)
        if not end_date:
            end_date = datetime.utcnow()
        
        # Get customers by language preference
        customers = await db.customers.find({
            "created_at": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        # Get conversations by language
        conversations = await db.conversations.find({
            "start_time": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        
        # Analyze language distribution
        language_distribution = {}
        for customer in customers:
            language = customer.get("preferred_language", "en")
            language_distribution[language] = language_distribution.get(language, 0) + 1
        
        # Get language-specific satisfaction
        language_satisfaction = {}
        for language in language_distribution.keys():
            # Get feedback for customers with this language preference
            customer_ids = [c["customer_id"] for c in customers if c.get("preferred_language") == language]
            
            feedback = await db.feedback.find({
                "customer_id": {"$in": customer_ids},
                "created_at": {"$gte": start_date, "$lte": end_date}
            }).to_list(length=1000)
            
            if feedback:
                avg_satisfaction = sum(f["rating"] for f in feedback) / len(feedback)
                language_satisfaction[language] = round(avg_satisfaction, 2)
        
        # Get agent language capabilities
        agents = await db.agents.find({}).to_list(length=1000)
        agent_languages = {}
        for agent in agents:
            for language in agent.get("languages", []):
                agent_languages[language] = agent_languages.get(language, 0) + 1
        
        analytics = {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            },
            "language_distribution": language_distribution,
            "language_satisfaction": language_satisfaction,
            "agent_language_capabilities": agent_languages,
            "total_languages_supported": len(language_distribution),
            "most_common_language": max(language_distribution.items(), key=lambda x: x[1])[0] if language_distribution else "en"
        }
        
        return analytics
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch multilingual support analytics: {str(e)}"
        )

@router.get("/kpis/customer-experience", response_model=CustomerExperienceKPIs)
async def get_customer_experience_kpis(
    current_user: User = Depends(require_admin_or_supervisor()),
    days: int = 30
):
    try:
        db = get_database()
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # CSAT from feedback ratings (1-5)
        feedback = await db.feedback.find({
            "created_at": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        csat = round(sum(f.get("rating", 0) for f in feedback) / len(feedback), 2) if feedback else 0

        # NPS from feedback.nps_score (-100..100) or fallback mapping from rating
        promoters = passives = detractors = 0
        for f in feedback:
            score = f.get("nps_score")
            if score is None:
                # Map 5->promoter, 4->passive, <=3 detractor
                r = f.get("rating", 0)
                score = 10 if r == 5 else (7 if r == 4 else 3)
            if score >= 9:
                promoters += 1
            elif score >= 7:
                passives += 1
            else:
                detractors += 1
        total = promoters + passives + detractors
        nps = round(((promoters - detractors) / total * 100), 2) if total > 0 else 0.0

        # Digital adoption: share of interactions that are digital (app/chat) vs voice
        conversations = await db.conversations.find({
            "start_time": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        digital = len([c for c in conversations if c.get("conversation_type") in ["chat", "app"]])
        digital_adoption_rate = round((digital / len(conversations) * 100), 2) if conversations else 0.0

        return CustomerExperienceKPIs(csat=csat, nps=nps, digital_adoption_rate=digital_adoption_rate)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compute customer experience KPIs: {e}")

@router.get("/kpis/operational-efficiency", response_model=OperationalEfficiencyKPIs)
async def get_operational_efficiency_kpis(
    current_user: User = Depends(require_admin_or_supervisor()),
    days: int = 30
):
    try:
        db = get_database()
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # AHT: average conversation duration in minutes
        conversations = await db.conversations.find({
            "start_time": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        aht_seconds = 0
        if conversations:
            aht_seconds = sum(c.get("duration", 0) for c in conversations) / len(conversations)
        aht_minutes = round(aht_seconds / 60, 2)

        # FCR: tickets resolved without any prior ticket within X days (proxy via conversations with no follow-up ticket)
        tickets = await db.tickets.find({
            "created_at": {"$gte": start_date, "$lte": end_date}
        }).to_list(length=10000)
        # Proxy heuristic: resolved tickets that have no additional tickets by same customer within 7 days
        resolved = [t for t in tickets if t.get("status") == "resolved"]
        fcr_hits = 0
        for t in resolved:
            follow_up = await db.tickets.find_one({
                "customer_id": t.get("customer_id"),
                "created_at": {"$gt": t.get("created_at"), "$lte": t.get("created_at") + timedelta(days=7)}
            })
            if not follow_up:
                fcr_hits += 1
        fcr_rate = round((fcr_hits / len(resolved) * 100), 2) if resolved else 0.0

        # Cost-to-serve: proxy model combining avg conversation time and ticket volume
        # cost = base_cost_per_contact * volume + time_cost_factor * avg_duration_minutes
        base_cost_per_contact = 0.25  # demo constant (USD)
        time_cost_factor = 0.05       # demo constant per minute
        volume = len(conversations) + len(tickets)
        cost_to_serve = round(base_cost_per_contact * volume + time_cost_factor * aht_minutes * volume, 2)

        return OperationalEfficiencyKPIs(aht_minutes=aht_minutes, fcr_rate=fcr_rate, cost_to_serve=cost_to_serve)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compute operational efficiency KPIs: {e}")

@router.get("/kpis/compliance-risk", response_model=ComplianceRiskKPIs)
async def get_compliance_risk_kpis(
    current_user: User = Depends(require_admin_or_supervisor()),
    days: int = 30
):
    try:
        db = get_database()
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Data privacy incidents: count of fraud alerts with type/privacy_violation or audit_logs with severity
        privacy_alerts = await db.audit_logs.count_documents({
            "created_at": {"$gte": start_date, "$lte": end_date},
            "category": "privacy",
            "level": {"$in": ["error", "critical"]}
        })

        # Audit log coverage: fraction of API requests that have an audit entry
        total_requests = await db.analytics.count_documents({
            "metric_name": "request_count",
            "timestamp": {"$gte": start_date, "$lte": end_date}
        })
        audited_requests = await db.audit_logs.count_documents({
            "created_at": {"$gte": start_date, "$lte": end_date},
            "category": "api_request"
        })
        audit_log_coverage = round((audited_requests / total_requests * 100), 2) if total_requests else 0.0

        # Ethical AI compliance: percentage of AI decisions with explanation metadata present
        ai_events = await db.analytics.count_documents({
            "metric_name": "ai_decision",
            "timestamp": {"$gte": start_date, "$lte": end_date}
        })
        ai_explained = await db.analytics.count_documents({
            "metric_name": "ai_decision_explained",
            "timestamp": {"$gte": start_date, "$lte": end_date}
        })
        ethical_ai_compliance = round((ai_explained / ai_events * 100), 2) if ai_events else 0.0

        # PII in requests rate: proxy via audit logs flagged as pii_detected
        pii_flags = await db.audit_logs.count_documents({
            "created_at": {"$gte": start_date, "$lte": end_date},
            "pii_detected": True
        })
        pii_in_requests_rate = round((pii_flags / max(audited_requests, 1) * 100), 2)

        return ComplianceRiskKPIs(
            data_privacy_incidents=int(privacy_alerts),
            audit_log_coverage=audit_log_coverage,
            ethical_ai_compliance=ethical_ai_compliance,
            pii_in_requests_rate=pii_in_requests_rate
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compute compliance & risk KPIs: {e}")
