from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

class UserRole(str, Enum):
    ADMIN = "admin"
    AGENT = "agent"
    SUPERVISOR = "supervisor"

class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ESCALATED = "escalated"

class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class ConversationType(str, Enum):
    CHAT = "chat"
    VOICE = "voice"
    EMAIL = "email"
    APP = "app"

class SentimentType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"

class ActionType(str, Enum):
    FREEZE_CARD = "freeze_card"
    SET_TRANSACTION_LIMIT = "set_transaction_limit"
    CHECK_BALANCE = "check_balance"
    TRANSFER_MONEY = "transfer_money"
    REPORT_LOST_CARD = "report_lost_card"
    UPDATE_KYC = "update_kyc"
    BLOCK_ACCOUNT = "block_account"
    GENERATE_STATEMENT = "generate_statement"

class RecommendationType(str, Enum):
    SMART_FLEXI_LIMIT = "smart_flexi_limit"
    ENHANCED_SECURITY = "enhanced_security"
    INVESTMENT_OPPORTUNITY = "investment_opportunity"
    LOAN_ELIGIBILITY = "loan_eligibility"
    DIGITAL_ADOPTION = "digital_adoption"

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    password_hash: str
    role: UserRole
    first_name: str
    last_name: str
    phone: Optional[str] = None
    department: Optional[str] = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None

class Customer(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str = Field(unique=True)
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    date_of_birth: str
    address: Dict[str, Any]
    account_numbers: List[str]
    preferred_language: str = "en"
    risk_profile: str = "medium"
    account_type: str = "savings"
    digital_adoption_score: float = 0.0
    last_interaction: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Agent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    agent_id: str = Field(unique=True)
    skills: List[str]
    languages: List[str]
    performance_metrics: Dict[str, Any]
    current_status: str = "available"
    assigned_tickets: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str
    sender_type: str  # customer, agent, ai
    content: str
    content_type: str = "text"  # text, image, file
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    sentiment: Optional[SentimentType] = None
    intent: Optional[str] = None
    confidence: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    language: Optional[str] = "en"
    is_instant_action: bool = False
    action_executed: Optional[ActionType] = None
    action_data: Optional[Dict[str, Any]] = None

class Conversation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    agent_id: Optional[str] = None
    conversation_type: ConversationType
    status: str = "active"
    messages: List[Message] = []
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    duration: Optional[int] = None
    sentiment_trend: List[Dict[str, Any]] = []
    language: str = "en"
    instant_actions_executed: List[Dict[str, Any]] = []
    proactive_recommendations: List[Dict[str, Any]] = []

class Ticket(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    agent_id: Optional[str] = None
    title: str
    description: str
    status: TicketStatus = TicketStatus.OPEN
    priority: TicketPriority = TicketPriority.MEDIUM
    category: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    resolution_time: Optional[int] = None
    customer_satisfaction: Optional[int] = None
    tags: List[str] = []

class BankingAction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    action_type: ActionType
    action_data: Dict[str, Any]
    executed_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "completed"
    confirmation_message: str
    requires_verification: bool = False
    verification_status: Optional[str] = None

class ProactiveRecommendation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    recommendation_type: RecommendationType
    title: str
    description: str
    trigger_reason: str
    priority: str = "medium"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    presented_at: Optional[datetime] = None
    customer_response: Optional[str] = None
    status: str = "pending"  # pending, presented, accepted, declined, expired

class CustomerJourney(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    journey_type: str  # onboarding, support, transaction, security
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    steps: List[Dict[str, Any]] = []
    pain_points: List[str] = []
    satisfaction_score: Optional[float] = None
    completion_rate: float = 0.0

class FraudAlert(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    alert_type: str
    severity: str  # low, medium, high, critical
    description: str
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "open"  # open, investigating, resolved, false_positive
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    fraud_score: float = 0.0

class AnalyticsData(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    metric_name: str
    metric_value: float
    customer_id: Optional[str] = None
    agent_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None

class KnowledgeArticle(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    content: str
    category: str
    tags: List[str] = []
    language: str = "en"
    created_by: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = True
    view_count: int = 0
    helpful_count: int = 0

# Request/Response Models
class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    language: str = "en"
    customer_id: Optional[str] = "CUST001"

class ChatResponse(BaseModel):
    response: str
    conversation_id: str
    message_id: str
    sentiment: Dict[str, Any]
    intent: Dict[str, Any]
    fraud_score: float
    confidence: float
    language: str
    is_instant_action: bool = False
    action_executed: Optional[ActionType] = None
    action_data: Optional[Dict[str, Any]] = None
    proactive_recommendation: Optional[str] = None

class ActionRequest(BaseModel):
    action_type: ActionType
    action_data: Dict[str, Any]
    customer_id: str

class ActionResponse(BaseModel):
    success: bool
    action_type: ActionType
    confirmation_message: str
    action_data: Dict[str, Any]
    requires_verification: bool = False

class RecommendationRequest(BaseModel):
    customer_id: str
    context: Dict[str, Any]

class RecommendationResponse(BaseModel):
    recommendations: List[ProactiveRecommendation]
    total_count: int

class CustomerInsight(BaseModel):
    customer_id: str
    risk_profile: str
    digital_adoption_score: float
    preferred_language: str
    frequent_actions: List[str]
    pain_points: List[str]
    opportunities: List[str]
    last_interaction: datetime
    total_interactions: int
    satisfaction_trend: List[float]

class PerformanceMetrics(BaseModel):
    agent_id: str
    period: str  # daily, weekly, monthly
    start_date: datetime
    end_date: datetime
    tickets_resolved: int
    average_resolution_time: float
    customer_satisfaction: float
    first_contact_resolution_rate: float
    proactive_recommendations_made: int
    instant_actions_executed: int

# WebSocket Models
class WebSocketMessage(BaseModel):
    type: str  # message, action, recommendation, status
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class WebSocketAction(BaseModel):
    action_type: ActionType
    customer_id: str
    data: Dict[str, Any]

class WebSocketRecommendation(BaseModel):
    recommendation_type: RecommendationType
    customer_id: str
    title: str
    description: str
    priority: str
