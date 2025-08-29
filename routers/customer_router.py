from fastapi import APIRouter, HTTPException, Depends, status, WebSocket, WebSocketDisconnect
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from database import get_database
from auth import get_current_user
from models import *
from ai_engine import AIEngine
import json

logger = logging.getLogger(__name__)
router = APIRouter()

# Global AI engine instance (will be set from main.py)
ai_engine: Optional[AIEngine] = None

def set_ai_engine(engine: AIEngine):
    global ai_engine
    ai_engine = engine

@router.post("/register", response_model=Dict[str, Any])
async def register_customer(customer_data: Customer):
    """Register a new customer with enhanced profile."""
    try:
        db = get_database()
        
        # Check if customer already exists
        existing_customer = await db.customers.find_one({"customer_id": customer_data.customer_id})
        if existing_customer:
            raise HTTPException(status_code=400, detail="Customer already exists")
        
        # Create customer document
        customer_dict = customer_data.dict()
        customer_dict["created_at"] = datetime.utcnow().isoformat()
        customer_dict["updated_at"] = datetime.utcnow().isoformat()
        
        # Calculate initial digital adoption score
        customer_dict["digital_adoption_score"] = 0.3  # Base score for new customers
        
        result = await db.customers.insert_one(customer_dict)
        
        # Create initial customer journey
        journey = CustomerJourney(
            customer_id=customer_data.customer_id,
            journey_type="onboarding",
            steps=[{"step": "registration", "completed": True, "timestamp": datetime.utcnow().isoformat()}]
        )
        await db.customer_journeys.insert_one(journey.dict())
        
        return {
            "message": "Customer registered successfully",
            "customer_id": customer_data.customer_id,
            "digital_adoption_score": customer_dict["digital_adoption_score"]
        }
    except Exception as e:
        logger.error(f"Error registering customer: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to register customer: {str(e)}")

@router.post("/chat/start", response_model=Dict[str, Any])
async def start_chat_session(chat_request: ChatRequest):
    """Start a new chat session with AI-powered assistance."""
    try:
        db = get_database()
        
        # Use a default customer ID if not provided
        customer_id = getattr(chat_request, 'customer_id', 'CUST001')
        
        # Get customer context
        customer = await db.customers.find_one({"customer_id": customer_id})
        if not customer:
            # Create a default customer if not found
            customer = {
                "customer_id": customer_id,
                "first_name": "Demo",
                "last_name": "Customer",
                "email": "demo@example.com",
                "phone": "9876543210",
                "preferred_language": chat_request.language,
                "risk_profile": "medium",
                "account_type": "savings",
                "digital_adoption_score": 0.5
            }
            await db.customers.insert_one(customer)
        
        # Create new conversation
        conversation = Conversation(
            customer_id=customer_id,
            conversation_type=ConversationType.CHAT,
            language=chat_request.language,
            start_time=datetime.utcnow()
        )
        
        # Save conversation
        conversation_dict = conversation.dict()
        result = await db.conversations.insert_one(conversation_dict)
        
        # Generate AI response
        if not ai_engine:
            raise HTTPException(status_code=500, detail="AI engine not available")
        
        ai_response = await ai_engine.generate_response(
            chat_request.message,
            [],
            customer,
            chat_request.language
        )
        
        # Create message
        message = Message(
            sender_id=customer_id,
            sender_type="customer",
            content=chat_request.message,
            language=chat_request.language,
            timestamp=datetime.utcnow()
        )
        
        # Create AI response message
        ai_message = Message(
            sender_id="ai_assistant",
            sender_type="ai",
            content=ai_response["response"],
            language=ai_response["language"],
            sentiment=ai_response.get("sentiment", "neutral"),
            intent=ai_response.get("intent", "general_inquiry"),
            confidence=ai_response.get("confidence", 0.8),
            is_instant_action=ai_response.get("is_instant_action", False),
            action_executed=ai_response.get("action_executed"),
            action_data=ai_response.get("action_data"),
            timestamp=datetime.utcnow()
        )
        
        # Update conversation with messages
        await db.conversations.update_one(
            {"_id": result.inserted_id},
            {
                "$push": {
                    "messages": [message.dict(), ai_message.dict()]
                },
                "$set": {
                    "updated_at": datetime.utcnow().isoformat()
                }
            }
        )
        
        # If instant action was executed, save it
        if ai_response.get("is_instant_action") and ai_response.get("action_executed"):
            action = BankingAction(
                customer_id=customer_id,
                action_type=ai_response["action_executed"],
                action_data=ai_response["action_data"],
                confirmation_message=ai_response["response"]
            )
            await db.banking_actions.insert_one(action.dict())
        
        # Check for proactive recommendations
        if ai_response.get("proactive_recommendation"):
            recommendation = ProactiveRecommendation(
                customer_id=customer_id,
                recommendation_type=RecommendationType.SMART_FLEXI_LIMIT,
                title="Smart Banking Recommendation",
                description=ai_response["proactive_recommendation"],
                trigger_reason="Conversation pattern analysis"
            )
            await db.proactive_recommendations.insert_one(recommendation.dict())
        
        return {
            "conversation_id": str(result.inserted_id),
            "response": ai_response["response"],
            "sentiment": ai_response["sentiment"],
            "intent": ai_response["intent"],
            "confidence": ai_response["confidence"],
            "language": ai_response["language"],
            "is_instant_action": ai_response.get("is_instant_action", False),
            "action_executed": ai_response.get("action_executed"),
            "proactive_recommendation": ai_response.get("proactive_recommendation")
        }
    except Exception as e:
        logger.error(f"Error starting chat session: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start chat session: {str(e)}")

@router.post("/chat/{conversation_id}/message", response_model=Dict[str, Any])
async def send_message(
    conversation_id: str,
    message_data: ChatRequest
):
    """Send a message in an existing conversation with enhanced AI capabilities."""
    try:
        db = get_database()
        
        # Get conversation
        conversation = await db.conversations.find_one({"_id": conversation_id})
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Use conversation customer_id or default
        customer_id = conversation.get("customer_id", "CUST001")
        
        # Get customer context
        customer = await db.customers.find_one({"customer_id": customer_id})
        if not customer:
            # Create a default customer if not found
            customer = {
                "customer_id": customer_id,
                "first_name": "Demo",
                "last_name": "Customer",
                "email": "demo@example.com",
                "phone": "9876543210",
                "preferred_language": message_data.language,
                "risk_profile": "medium",
                "account_type": "savings",
                "digital_adoption_score": 0.5
            }
            await db.customers.insert_one(customer)
        
        # Create customer message
        customer_message = Message(
            sender_id=customer_id,
            sender_type="customer",
            content=message_data.message,
            language=message_data.language,
            timestamp=datetime.utcnow()
        )
        
        # Generate AI response
        if not ai_engine:
            raise HTTPException(status_code=500, detail="AI engine not available")
        
        # Get conversation history
        conversation_history = conversation.get("messages", [])
        
        ai_response = await ai_engine.generate_response(
            message_data.message,
            conversation_history,
            customer,
            message_data.language
        )
        
        # Create AI response message
        ai_message = Message(
            sender_id="ai_assistant",
            sender_type="ai",
            content=ai_response["response"],
            language=ai_response["language"],
            sentiment=ai_response.get("sentiment", "neutral"),
            intent=ai_response.get("intent", "general_inquiry"),
            confidence=ai_response.get("confidence", 0.8),
            is_instant_action=ai_response.get("is_instant_action", False),
            action_executed=ai_response.get("action_executed"),
            action_data=ai_response.get("action_data"),
            timestamp=datetime.utcnow()
        )
        
        # Update conversation
        await db.conversations.update_one(
            {"_id": conversation_id},
            {
                "$push": {
                    "messages": [customer_message.dict(), ai_message.dict()]
                },
                "$set": {
                    "updated_at": datetime.utcnow().isoformat(),
                    "language": message_data.language
                }
            }
        )
        
        # Handle instant actions
        if ai_response.get("is_instant_action") and ai_response.get("action_executed"):
            action = BankingAction(
                customer_id=customer_id,
                action_type=ai_response["action_executed"],
                action_data=ai_response["action_data"],
                confirmation_message=ai_response["response"]
            )
            await db.banking_actions.insert_one(action.dict())
            
            # Update conversation with action record
            await db.conversations.update_one(
                {"_id": conversation_id},
                {
                    "$push": {
                        "instant_actions_executed": {
                            "action": ai_response["action_executed"],
                            "data": ai_response["action_data"],
                            "timestamp": datetime.utcnow().isoformat()
                        }
                    }
                }
            )
        
        # Handle proactive recommendations
        if ai_response.get("proactive_recommendation"):
            recommendation = ProactiveRecommendation(
                customer_id=customer_id,
                recommendation_type=RecommendationType.SMART_FLEXI_LIMIT,
                title="Smart Banking Recommendation",
                description=ai_response["proactive_recommendation"],
                trigger_reason="Conversation pattern analysis",
                presented_at=datetime.utcnow()
            )
            await db.proactive_recommendations.insert_one(recommendation.dict())
            
            # Update conversation with recommendation
            await db.conversations.update_one(
                {"_id": conversation_id},
                {
                    "$push": {
                        "proactive_recommendations": {
                            "recommendation": ai_response["proactive_recommendation"],
                            "timestamp": datetime.utcnow().isoformat()
                        }
                    }
                }
            )
        
        return {
            "conversation_id": conversation_id,
            "response": ai_response["response"],
            "sentiment": ai_response["sentiment"],
            "intent": ai_response["intent"],
            "confidence": ai_response["confidence"],
            "language": ai_response["language"],
            "is_instant_action": ai_response.get("is_instant_action", False),
            "action_executed": ai_response.get("action_executed"),
            "proactive_recommendation": ai_response.get("proactive_recommendation")
        }
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to send message: {str(e)}")

@router.post("/actions/execute", response_model=ActionResponse)
async def execute_banking_action(action_request: ActionRequest):
    """Execute banking actions directly."""
    try:
        db = get_database()
        
        # Verify customer exists
        customer = await db.customers.find_one({"customer_id": action_request.customer_id})
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Execute action based on type
        if action_request.action_type == ActionType.FREEZE_CARD:
            confirmation_message = f"✅ Your card has been frozen successfully. You can unfreeze it anytime through the app."
        elif action_request.action_type == ActionType.SET_TRANSACTION_LIMIT:
            limit = action_request.action_data.get("new_limit", "₹5,000")
            confirmation_message = f"✅ Your transaction limit has been updated to {limit}. This will be effective immediately."
        elif action_request.action_type == ActionType.CHECK_BALANCE:
            balance = "₹25,430.50"  # This would come from actual banking API
            confirmation_message = f"💰 Your current account balance is {balance}"
        else:
            confirmation_message = "✅ Action completed successfully."
        
        # Create action record
        action = BankingAction(
            customer_id=action_request.customer_id,
            action_type=action_request.action_type,
            action_data=action_request.action_data,
            confirmation_message=confirmation_message
        )
        
        await db.banking_actions.insert_one(action.dict())
        
        return ActionResponse(
            success=True,
            action_type=action_request.action_type,
            confirmation_message=confirmation_message,
            action_data=action_request.action_data,
            requires_verification=False
        )
    except Exception as e:
        logger.error(f"Error executing action: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to execute action: {str(e)}")

@router.get("/recommendations", response_model=RecommendationResponse)
async def get_customer_recommendations(customer_id: str):
    """Get personalized recommendations for customer."""
    try:
        db = get_database()
        
        # Get customer data
        customer = await db.customers.find_one({"customer_id": customer_id})
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Get recent interactions
        conversations = await db.conversations.find({"customer_id": customer_id}).to_list(length=10)
        actions = await db.banking_actions.find({"customer_id": customer_id}).to_list(length=20)
        
        # Generate recommendations based on behavior
        recommendations = []
        
        # Check digital adoption
        if customer.get("digital_adoption_score", 0) < 0.5:
            recommendations.append(ProactiveRecommendation(
                customer_id=customer_id,
                recommendation_type=RecommendationType.DIGITAL_ADOPTION,
                title="Enhance Your Digital Banking Experience",
                description="Discover our mobile app features to make banking easier and more convenient.",
                trigger_reason="Low digital adoption score",
                priority="medium"
            ))
        
        # Check for frequent limit changes
        limit_changes = [a for a in actions if a.get("action_type") == "set_transaction_limit"]
        if len(limit_changes) >= 3:
            recommendations.append(ProactiveRecommendation(
                customer_id=customer_id,
                recommendation_type=RecommendationType.SMART_FLEXI_LIMIT,
                title="Smart Flexi-Limit Plan",
                description="Based on your usage patterns, our Smart Flexi-Limit Plan could save you time and provide better control.",
                trigger_reason="Frequent limit changes",
                priority="high"
            ))
        
        # Check for security concerns
        security_actions = [a for a in actions if "security" in a.get("action_type", "").lower()]
        if security_actions:
            recommendations.append(ProactiveRecommendation(
                customer_id=customer_id,
                recommendation_type=RecommendationType.ENHANCED_SECURITY,
                title="Enhanced Security Features",
                description="Consider enabling additional security features to protect your account.",
                trigger_reason="Security-related actions",
                priority="high"
            ))
        
        return RecommendationResponse(
            recommendations=recommendations,
            total_count=len(recommendations)
        )
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get recommendations: {str(e)}")

@router.get("/profile/{customer_id}", response_model=Dict[str, Any])
async def get_customer_profile(customer_id: str):
    """Get comprehensive customer profile with insights."""
    try:
        db = get_database()
        
        # Get customer data
        customer = await db.customers.find_one({"customer_id": customer_id})
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # Get recent interactions
        conversations = await db.conversations.find({"customer_id": customer_id}).to_list(length=10)
        actions = await db.banking_actions.find({"customer_id": customer_id}).to_list(length=20)
        recommendations = await db.proactive_recommendations.find({"customer_id": customer_id}).to_list(length=10)
        
        # Calculate insights
        total_interactions = len(conversations) + len(actions)
        instant_actions_count = len([a for a in actions if a.get("action_type") in ["freeze_card", "set_transaction_limit", "check_balance"]])
        
        # Get satisfaction trend
        satisfaction_trend = []
        for conv in conversations:
            if conv.get("sentiment_trend"):
                satisfaction_trend.extend(conv["sentiment_trend"])
        
        return {
            "customer": customer,
            "insights": {
                "total_interactions": total_interactions,
                "instant_actions_count": instant_actions_count,
                "digital_adoption_score": customer.get("digital_adoption_score", 0.0),
                "preferred_language": customer.get("preferred_language", "en"),
                "satisfaction_trend": satisfaction_trend[-10:] if satisfaction_trend else []
            },
            "recent_actions": actions[-5:] if actions else [],
            "recommendations": recommendations[-5:] if recommendations else [],
            "conversation_summary": {
                "total_conversations": len(conversations),
                "last_conversation": conversations[-1]["updated_at"] if conversations else None
            }
        }
    except Exception as e:
        logger.error(f"Error getting customer profile: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get customer profile: {str(e)}")

@router.post("/feedback", response_model=Dict[str, Any])
async def submit_feedback(feedback_data: Dict[str, Any]):
    """Submit customer feedback for continuous improvement."""
    try:
        db = get_database()
        
        # Create feedback record
        feedback = {
            "customer_id": feedback_data.get("customer_id"),
            "conversation_id": feedback_data.get("conversation_id"),
            "rating": feedback_data.get("rating"),
            "comment": feedback_data.get("comment"),
            "category": feedback_data.get("category", "general"),
            "created_at": datetime.utcnow().isoformat()
        }
        
        await db.feedback.insert_one(feedback)
        
        # Update customer satisfaction metrics
        if feedback_data.get("customer_id"):
            await db.customers.update_one(
                {"customer_id": feedback_data["customer_id"]},
                {
                    "$set": {
                        "last_interaction": datetime.utcnow().isoformat(),
                        "updated_at": datetime.utcnow().isoformat()
                    }
                }
            )
        
        return {
            "message": "Feedback submitted successfully",
            "feedback_id": str(feedback.get("_id"))
        }
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to submit feedback: {str(e)}")

@router.get("/journey/{customer_id}", response_model=Dict[str, Any])
async def get_customer_journey(customer_id: str):
    """Get customer journey analysis."""
    try:
        db = get_database()
        
        # Get customer journey data
        journeys = await db.customer_journeys.find({"customer_id": customer_id}).to_list(length=10)
        
        # Get recent interactions
        conversations = await db.conversations.find({"customer_id": customer_id}).to_list(length=20)
        actions = await db.banking_actions.find({"customer_id": customer_id}).to_list(length=20)
        
        # Analyze journey patterns
        journey_analysis = {
            "total_journeys": len(journeys),
            "journey_types": list(set(j.get("journey_type") for j in journeys)),
            "completion_rate": sum(j.get("completion_rate", 0) for j in journeys) / len(journeys) if journeys else 0,
            "pain_points": [],
            "satisfaction_scores": []
        }
        
        # Extract pain points from conversations
        for conv in conversations:
            if conv.get("sentiment_trend"):
                negative_sentiments = [s for s in conv["sentiment_trend"] if s == "negative"]
                if negative_sentiments:
                    journey_analysis["pain_points"].append("Customer dissatisfaction in conversation")
        
        # Calculate satisfaction scores
        for journey in journeys:
            if journey.get("satisfaction_score"):
                journey_analysis["satisfaction_scores"].append(journey["satisfaction_score"])
        
        return {
            "customer_id": customer_id,
            "journey_analysis": journey_analysis,
            "recent_journeys": journeys[-5:] if journeys else [],
            "interaction_summary": {
                "total_conversations": len(conversations),
                "total_actions": len(actions),
                "instant_actions": len([a for a in actions if a.get("action_type") in ["freeze_card", "set_transaction_limit", "check_balance"]])
            }
        }
    except Exception as e:
        logger.error(f"Error getting customer journey: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get customer journey: {str(e)}")

# WebSocket endpoint for real-time chat
@router.websocket("/ws/{customer_id}")
async def websocket_endpoint(websocket: WebSocket, customer_id: str):
    """WebSocket endpoint for real-time customer chat."""
    await websocket.accept()
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Process message with AI
            if not ai_engine:
                await websocket.send_text(json.dumps({
                    "error": "AI engine not available"
                }))
                continue
            
            # Get customer context
            db = get_database()
            customer = await db.customers.find_one({"customer_id": customer_id})
            if not customer:
                await websocket.send_text(json.dumps({
                    "error": "Customer not found"
                }))
                continue
            
            # Generate AI response
            ai_response = await ai_engine.generate_response(
                message_data.get("message", ""),
                message_data.get("conversation_history", []),
                customer.dict(),
                message_data.get("language", "en")
            )
            
            # Send response back
            await websocket.send_text(json.dumps({
                "response": ai_response["response"],
                "sentiment": ai_response["sentiment"],
                "intent": ai_response["intent"],
                "is_instant_action": ai_response.get("is_instant_action", False),
                "action_executed": ai_response.get("action_executed"),
                "proactive_recommendation": ai_response.get("proactive_recommendation")
            }))
            
    except WebSocketDisconnect:
        logger.info(f"Customer {customer_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.send_text(json.dumps({
            "error": "Internal server error"
        }))
