from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect, status
from fastapi.responses import JSONResponse
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import logging
from pydantic import BaseModel

from database import get_database
from ai_engine import AIEngine
from models import Conversation, Message, Customer
from auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize AI engine
ai_engine = AIEngine()

class ChatMessage(BaseModel):
    message: str
    customer_id: str
    language: str = "en"

class ChatResponse(BaseModel):
    response: str
    sentiment: str
    intent: str
    fraud_score: float
    confidence: float
    conversation_id: str
    timestamp: datetime

class ConversationCreate(BaseModel):
    customer_id: str
    initial_message: str
    language: str = "en"

# Banking knowledge base
BANKING_KNOWLEDGE = {
    "account_balance": {
        "en": "To check your account balance, you can use our mobile app, internet banking, or visit any branch. You can also call our 24/7 customer service.",
        "hi": "अपना खाता शेष जांचने के लिए, आप हमारा मोबाइल ऐप, इंटरनेट बैंकिंग का उपयोग कर सकते हैं या किसी भी शाखा में जा सकते हैं। आप 24/7 ग्राहक सेवा को भी कॉल कर सकते हैं।",
        "ta": "உங்கள் கணக்கு இருப்பை சரிபார்க்க, நீங்கள் எங்கள் மொபைல் செயலி, இணைய வங்கியைப் பயன்படுத்தலாம் அல்லது எந்தவொரு கிளையையும் செல்லலாம்."
    },
    "card_blocking": {
        "en": "To block your card, immediately call our 24/7 helpline or use the mobile app. You can also visit any branch for assistance.",
        "hi": "अपना कार्ड ब्लॉक करने के लिए, तुरंत हमारी 24/7 हेल्पलाइन को कॉल करें या मोबाइल ऐप का उपयोग करें। आप सहायता के लिए किसी भी शाखा में भी जा सकते हैं।",
        "ta": "உங்கள் கார்டைத் தடுக்க, உடனடியாக எங்கள் 24/7 உதவி வரியை அழைக்கவும் அல்லது மொபைல் செயலியைப் பயன்படுத்தவும். உதவிக்காக எந்தவொரு கிளையையும் நீங்கள் செல்லலாம்."
    },
    "loan_inquiry": {
        "en": "We offer various loan products including personal loans, home loans, and business loans. Please visit our website or contact a loan officer for detailed information.",
        "hi": "हम व्यक्तिगत ऋण, गृह ऋण और व्यावसायिक ऋण सहित विभिन्न ऋण उत्पाद प्रदान करते हैं। विस्तृत जानकारी के लिए कृपया हमारी वेबसाइट पर जाएं या ऋण अधिकारी से संपर्क करें।",
        "ta": "நாங்கள் தனிப்பட்ட கடன்கள், வீட்டு கடன்கள் மற்றும் வணிக கடன்கள் உட்பட பல்வேறு கடன் பொருட்களை வழங்குகிறோம். விரிவான தகவலுக்கு எங்கள் வலைத்தளத்தைப் பார்வையிடவும் அல்லது கடன் அதிகாரியை தொடர்பு கொள்ளவும்."
    },
    "investment": {
        "en": "We provide investment options including fixed deposits, mutual funds, and government securities. Our financial advisors can help you choose the right investment based on your goals.",
        "hi": "हम निश्चित जमा, म्यूचुअल फंड और सरकारी प्रतिभूतियों सहित निवेश विकल्प प्रदान करते हैं। हमारे वित्तीय सलाहकार आपकी आकांक्षाओं के आधार पर सही निवेश चुनने में मदद कर सकते हैं।",
        "ta": "நாங்கள் நிலையான வைப்புத்தொகை, பரஸ்பர நிதிகள் மற்றும் அரசு பத்திரங்கள் உட்பட முதலீட்டு விருப்பங்களை வழங்குகிறோம். எங்கள் நிதி ஆலோசகர்கள் உங்கள் இலக்குகளின் அடிப்படையில் சரியான முதலீட்டைத் தேர்ந்தெடுக்க உதவலாம்."
    }
}

@router.post("/start-conversation", response_model=ChatResponse)
async def start_conversation(conversation_data: ConversationCreate):
    """Start a new banking conversation."""
    try:
        db = get_database()
        
        # Create new conversation
        conversation = Conversation(
            customer_id=conversation_data.customer_id,
            conversation_type="chat",
            status="active",
            start_time=datetime.utcnow(),
            language=conversation_data.language
        )
        
        # Insert conversation
        result = await db.conversations.insert_one(conversation.dict())
        inserted_id = result.inserted_id  # Mongo ObjectId
        
        # Generate AI response
        ai_response = await ai_engine.generate_response(
            user_message=conversation_data.initial_message,
            conversation_history=[],
            customer_context={"customer_id": conversation_data.customer_id},
            language=conversation_data.language
        )
        
        # Create and save message
        message = Message(
            sender_id=conversation_data.customer_id,
            sender_type="customer",
            content=conversation_data.initial_message,
            content_type="text",
            timestamp=datetime.utcnow()
        )
        
        # Save message to conversation
        await db.conversations.update_one(
            {"_id": inserted_id},
            {"$push": {"messages": message.dict()}}
        )
        
        # Create AI response message
        ai_message = Message(
            sender_id="ai_assistant",
            sender_type="ai",
            content=ai_response["response"],
            content_type="text",
            timestamp=datetime.utcnow()
        )
        
        # Save AI message
        await db.conversations.update_one(
            {"_id": inserted_id},
            {"$push": {"messages": ai_message.dict()}}
        )
        
        # Normalize fields whether dict or string
        sentiment_value = ai_response.get("sentiment")
        if isinstance(sentiment_value, dict):
            sentiment_value = sentiment_value.get("sentiment", "neutral")
        intent_value = ai_response.get("intent")
        if isinstance(intent_value, dict):
            intent_value = intent_value.get("intent", "general_inquiry")

        return ChatResponse(
            response=ai_response["response"],
            sentiment=sentiment_value,
            intent=intent_value,
            fraud_score=ai_response["fraud_score"],
            confidence=ai_response["confidence"],
            conversation_id=str(inserted_id),
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"Error starting conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start conversation: {str(e)}"
        )

@router.post("/send-message", response_model=ChatResponse)
async def send_message(message_data: ChatMessage):
    """Send a message in an existing conversation."""
    try:
        db = get_database()
        
        # Find active conversation for customer
        conversation = await db.conversations.find_one({
            "customer_id": message_data.customer_id,
            "status": "active"
        })
        
        if not conversation:
            # Create new conversation if none exists
            conversation = Conversation(
                customer_id=message_data.customer_id,
                conversation_type="chat",
                status="active",
                start_time=datetime.utcnow(),
                language=message_data.language
            )
            result = await db.conversations.insert_one(conversation.dict())
            conversation_id = result.inserted_id
        else:
            # Existing conversation is a dict from Mongo
            conversation_id = conversation.get("_id")
        
        # Get conversation history
        conversation_history = conversation.get("messages", [])
        
        # Create customer message
        customer_message = Message(
            sender_id=message_data.customer_id,
            sender_type="customer",
            content=message_data.message,
            content_type="text",
            timestamp=datetime.utcnow()
        )
        
        # Save customer message
        await db.conversations.update_one(
            {"_id": conversation_id},
            {"$push": {"messages": customer_message.dict()}}
        )
        
        # Generate AI response
        ai_response = await ai_engine.generate_response(
            user_message=message_data.message,
            conversation_history=conversation_history,
            customer_context={"customer_id": message_data.customer_id},
            language=message_data.language
        )
        
        # Create AI response message
        ai_message = Message(
            sender_id="ai_assistant",
            sender_type="ai",
            content=ai_response["response"],
            content_type="text",
            timestamp=datetime.utcnow()
        )
        
        # Save AI message
        await db.conversations.update_one(
            {"_id": conversation_id},
            {"$push": {"messages": ai_message.dict()}}
        )
        
        sentiment_value = ai_response.get("sentiment")
        if isinstance(sentiment_value, dict):
            sentiment_value = sentiment_value.get("sentiment", "neutral")
        intent_value = ai_response.get("intent")
        if isinstance(intent_value, dict):
            intent_value = intent_value.get("intent", "general_inquiry")

        return ChatResponse(
            response=ai_response["response"],
            sentiment=sentiment_value,
            intent=intent_value,
            fraud_score=ai_response["fraud_score"],
            confidence=ai_response["confidence"],
            conversation_id=str(conversation_id),
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send message: {str(e)}"
        )

@router.get("/conversation/{conversation_id}/history")
async def get_conversation_history(conversation_id: str):
    """Get conversation history."""
    try:
        db = get_database()
        conversation = await db.conversations.find_one({"_id": conversation_id})
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return {
            "conversation_id": conversation_id,
            "customer_id": conversation["customer_id"],
            "status": conversation["status"],
            "start_time": conversation["start_time"],
            "messages": conversation.get("messages", [])
        }
        
    except Exception as e:
        logger.error(f"Error getting conversation history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get conversation history: {str(e)}"
        )

@router.get("/knowledge/{topic}")
async def get_banking_knowledge(topic: str, language: str = "en"):
    """Get banking knowledge for specific topics."""
    if topic in BANKING_KNOWLEDGE:
        return {
            "topic": topic,
            "content": BANKING_KNOWLEDGE[topic].get(language, BANKING_KNOWLEDGE[topic]["en"]),
            "language": language
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Topic not found"
        )

@router.get("/topics")
async def get_available_topics():
    """Get list of available banking topics."""
    return {
        "topics": list(BANKING_KNOWLEDGE.keys()),
        "languages": ["en", "hi", "ta"]
    }
