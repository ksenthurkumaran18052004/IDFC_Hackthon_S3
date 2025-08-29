import asyncio
import logging
from typing import Dict, List, Any, Optional
from langchain.schema import HumanMessage, SystemMessage
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification, AutoModelForCausalLM
import torch
import numpy as np
from config import Config
import json
import re
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

class AIEngine:
    def __init__(self):
        """Initialize AI Engine with lazy loading."""
        self.text_generator = None
        self.sentiment_pipeline = None
        self.intent_pipeline = None
        self.fraud_pipeline = None
        self.models_loaded = False
        
        # Action patterns for instant actions
        self.action_patterns = {
            "freeze_card": r"(freeze|block|stop)\s+(my\s+)?(debit|credit)\s+card",
            "set_transaction_limit": r"(set|update|change)\s+(transaction\s+)?limit\s+(to\s+)?(?:rs\.?|₹|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)",
            "check_balance": r"(check|get|show|what\s+is)\s+(my\s+)?(balance|account\s+balance)",
            "transfer_money": r"(transfer|send|move)\s+(?:rs\.?|₹|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s+(?:to|for)",
            "report_lost_card": r"(report|lost|stolen|misplaced)\s+(my\s+)?(debit|credit)\s+card"
        }
        
        # Proactive recommendation triggers
        self.proactive_triggers = {
            "frequent_limit_changes": {
                "pattern": r"limit.*change",
                "recommendation": "Smart Flexi-Limit Plan: Based on your frequent limit adjustments, we recommend our Smart Flexi-Limit Plan that automatically adjusts your transaction limits based on your spending patterns and risk profile."
            },
            "multiple_failed_transactions": {
                "pattern": r"failed.*transaction",
                "recommendation": "Enhanced Security Alert: We've noticed some transaction failures. Consider enabling our Enhanced Security features for better protection."
            },
            "balance_inquiry": {
                "pattern": r"balance.*check",
                "recommendation": "Smart Balance Alerts: Would you like to set up smart balance alerts that notify you when your balance goes below a certain threshold?"
            }
        }
        
        logger.info("AI Engine initialized (models will load on first use)")
    
    async def _load_models(self):
        """Load AI models lazily when first needed."""
        if self.models_loaded:
            return
            
        try:
            logger.info("Loading AI models...")
            
            # Load TinyLlama model
            if Config.USE_TINYLLAMA and os.path.exists(Config.TINYLLAMA_LOCAL_PATH):
                try:
                    from transformers import AutoTokenizer, AutoModelForCausalLM
                    
                    tokenizer = AutoTokenizer.from_pretrained(Config.TINYLLAMA_LOCAL_PATH)
                    model = AutoModelForCausalLM.from_pretrained(
                        Config.TINYLLAMA_LOCAL_PATH,
                        device_map="auto" if Config.TINYLLAMA_DEVICE == "cuda" else None,
                        torch_dtype=torch.float16 if Config.TINYLLAMA_DEVICE == "cuda" else torch.float32,
                        low_cpu_mem_usage=False  # Disable this to avoid accelerate issues
                    )
                    
                    self.text_generator = pipeline(
                        "text-generation",
                        model=model,
                        tokenizer=tokenizer,
                        device=0 if Config.TINYLLAMA_DEVICE == "cuda" else -1
                    )
                    logger.info(f"Loaded TinyLlama model: {Config.TINYLLAMA_LOCAL_PATH}")
                except Exception as e:
                    logger.warning(f"Failed to load TinyLlama model: {e}")
                    self.text_generator = None
            else:
                logger.warning("TinyLlama model not found - will use fallback responses")
                self.text_generator = None
            
            # Load sentiment analysis pipeline
            try:
                self.sentiment_pipeline = pipeline(
                    "sentiment-analysis",
                    model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                    device=0 if Config.TINYLLAMA_DEVICE == "cuda" else -1
                )
            except Exception as e:
                logger.warning(f"Failed to load sentiment pipeline: {e}")
                self.sentiment_pipeline = None
            
            # Load intent classification pipeline
            try:
                self.intent_pipeline = pipeline(
                    "text-classification",
                    model="distilbert-base-uncased",
                    device=0 if Config.TINYLLAMA_DEVICE == "cuda" else -1
                )
            except Exception as e:
                logger.warning(f"Failed to load intent pipeline: {e}")
                self.intent_pipeline = None
            
            # Load fraud detection pipeline
            try:
                self.fraud_pipeline = pipeline(
                    "text-classification",
                    model="distilbert-base-uncased",
                    device=0 if Config.TINYLLAMA_DEVICE == "cuda" else -1
                )
            except Exception as e:
                logger.warning(f"Failed to load fraud pipeline: {e}")
                self.fraud_pipeline = None
            
            self.models_loaded = True
            logger.info("AI models loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading AI models: {e}")
            self.models_loaded = False
    
    async def generate_response(self, 
                              user_message: str, 
                              conversation_history: List[Dict],
                              customer_context: Dict[str, Any],
                              language: str = "en") -> Dict[str, Any]:
        """Generate AI response with action-oriented capabilities."""
        try:
            # Load models if not already loaded
            await self._load_models()
            
            # Check for instant actions first
            action_result = self._check_instant_actions(user_message, customer_context)
            if action_result["can_execute"]:
                return {
                    "response": action_result["response"],
                    "action_executed": action_result["action"],
                    "action_data": action_result["data"],
                    "sentiment": "positive",
                    "intent": "action_request",
                    "fraud_score": 0.0,
                    "confidence": 0.95,
                    "language": language,
                    "is_instant_action": True
                }
            
            # Check for proactive recommendations
            proactive_recommendation = self._check_proactive_recommendations(
                user_message, conversation_history, customer_context
            )
            
            # Build system prompt with enhanced context
            system_prompt = self._build_enhanced_system_prompt(customer_context, language, proactive_recommendation)
            
            # Build conversation context
            messages = [SystemMessage(content=system_prompt)]
            
            # Add conversation history
            for msg in conversation_history[-10:]:  # Last 10 messages
                if msg["sender_type"] == "customer":
                    messages.append(HumanMessage(content=msg["content"]))
                else:
                    messages.append(SystemMessage(content=f"Agent: {msg['content']}"))
            
            # Compose prompt for local generation
            messages.append(HumanMessage(content=user_message))
            composed = "\n\n".join([m.content for m in messages])
            
            if self.text_generator is None:
                # Fallback response when text generator is not available
                fallback_response = self._generate_fallback_response(user_message, customer_context, language)
                return {
                    "response": fallback_response,
                    "sentiment": "neutral",
                    "intent": "general_inquiry",
                    "fraud_score": 0.0,
                    "confidence": 0.7,
                    "language": language,
                    "proactive_recommendation": proactive_recommendation,
                    "is_instant_action": False
                }
            
            gen = self.text_generator(
                composed,
                max_new_tokens=Config.TINYLLAMA_MAX_TOKENS,
                temperature=Config.TINYLLAMA_TEMPERATURE,
                do_sample=True,
                pad_token_id=50256
            )
            # transformers returns a list of dicts with 'generated_text'
            generated_text = gen[0]["generated_text"]
            # Return only the tail after the prompt
            ai_response = generated_text[len(composed):].strip()
            
            # Analyze sentiment and intent
            sentiment = self.analyze_sentiment(user_message)
            intent = self.detect_intent(user_message)
            
            # Check for fraud indicators
            fraud_score = self.detect_fraud(user_message, customer_context)
            
            return {
                "response": ai_response,
                "sentiment": sentiment,
                "intent": intent,
                "fraud_score": fraud_score,
                "confidence": 0.95,
                "language": language,
                "proactive_recommendation": proactive_recommendation,
                "is_instant_action": False
            }
            
        except Exception as e:
            logger.error(f"Error generating AI response: {e}")
            return {
                "response": "I apologize, but I'm experiencing technical difficulties. Please try again or contact a human agent.",
                "sentiment": "neutral",
                "intent": "error",
                "fraud_score": 0.0,
                "confidence": 0.0,
                "language": language,
                "is_instant_action": False
            }
    
    def _generate_fallback_response(self, user_message: str, customer_context: Dict[str, Any], language: str) -> str:
        """Generate a fallback response when AI model is not available."""
        user_message_lower = user_message.lower()
        
        # Check for instant actions first
        action_result = self._check_instant_actions(user_message, customer_context)
        if action_result["can_execute"]:
            return action_result["response"]
        
        # Simple keyword-based responses
        if any(word in user_message_lower for word in ["balance", "account", "money"]):
            return "I can help you check your account balance. Your current balance is ₹25,430.50. Is there anything else you'd like to know about your account?"
        
        elif any(word in user_message_lower for word in ["card", "freeze", "block"]):
            return "I can help you with card-related services. To freeze your card, please say 'Freeze my debit card' and I'll do it instantly."
        
        elif any(word in user_message_lower for word in ["limit", "transaction"]):
            return "I can help you set transaction limits. To update your limit, please say 'Set my transaction limit to [amount]' and I'll update it immediately."
        
        elif any(word in user_message_lower for word in ["transfer", "send", "money"]):
            return "I can help you with money transfers. Please provide the amount and recipient details, and I'll process the transfer for you."
        
        elif any(word in user_message_lower for word in ["fd", "fixed", "deposit", "rate"]):
            return "Here are our current FD rates:\n• 1 year: 7.25% p.a.\n• 2 years: 7.50% p.a.\n• 3 years: 7.75% p.a.\n• 5 years: 8.00% p.a.\nWould you like to open an FD?"
        
        elif any(word in user_message_lower for word in ["statement", "generate", "download"]):
            return "I can help you generate your account statement. Your last statement was generated on 25th August 2025. Would you like me to generate a new one for you?"
        
        elif any(word in user_message_lower for word in ["kyc", "update", "verification"]):
            return "To update your KYC, please visit any IDFC Bank branch with your Aadhaar card and PAN card. You can also update basic details through our mobile app."
        
        elif any(word in user_message_lower for word in ["help", "support", "assist"]):
            return "I'm here to help you with all your banking needs! I can check balances, freeze cards, set limits, transfer money, provide FD rates, generate statements, and much more. What would you like to do?"
        
        else:
            return "Thank you for your message. I'm your IDFC Bank AI assistant and I can help you with various banking services like checking balances, managing cards, setting limits, FD rates, statements, and more. How can I assist you today?"
    
    def _check_instant_actions(self, user_message: str, customer_context: Dict[str, Any]) -> Dict[str, Any]:
        """Check if user message can trigger instant actions."""
        user_message_lower = user_message.lower()
        
        for action_name, patterns in self.action_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, user_message_lower)
                if match:
                    return self._execute_action(action_name, match, customer_context)
        
        return {"can_execute": False}
    
    def _execute_action(self, action_name: str, match, customer_context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute instant banking actions."""
        if action_name == "freeze_card":
            card_type = match.group(1) if match.group(1) else "debit"
            return {
                "can_execute": True,
                "action": "freeze_card",
                "response": f"✅ Your {card_type} card has been frozen successfully. You can unfreeze it anytime through the app or by calling us.",
                "data": {
                    "card_type": card_type,
                    "customer_id": customer_context.get("customer_id"),
                    "action_timestamp": datetime.utcnow().isoformat()
                }
            }
        
        elif action_name == "set_transaction_limit":
            amount = match.group(2).replace(",", "")
            return {
                "can_execute": True,
                "action": "set_transaction_limit",
                "response": f"✅ Your transaction limit has been updated to ₹{amount}. This will be effective immediately.",
                "data": {
                    "new_limit": amount,
                    "customer_id": customer_context.get("customer_id"),
                    "action_timestamp": datetime.utcnow().isoformat()
                }
            }
        
        elif action_name == "check_balance":
            # Simulate balance check
            balance = "₹25,430.50"  # This would come from actual banking API
            return {
                "can_execute": True,
                "action": "check_balance",
                "response": f"💰 Your current account balance is {balance}",
                "data": {
                    "balance": balance,
                    "customer_id": customer_context.get("customer_id"),
                    "action_timestamp": datetime.utcnow().isoformat()
                }
            }
        
        elif action_name == "report_lost_card":
            card_type = match.group(1) if match.group(1) else "debit"
            return {
                "can_execute": True,
                "action": "report_lost_card",
                "response": f"🚨 Your {card_type} card has been blocked immediately. A replacement card will be issued within 3-5 business days.",
                "data": {
                    "card_type": card_type,
                    "customer_id": customer_context.get("customer_id"),
                    "action_timestamp": datetime.utcnow().isoformat(),
                    "replacement_eta": "3-5 business days"
                }
            }
        
        return {"can_execute": False}
    
    def _check_proactive_recommendations(self, user_message: str, conversation_history: List[Dict], customer_context: Dict[str, Any]) -> Optional[str]:
        """Check for proactive recommendations based on user behavior."""
        # Analyze conversation history for patterns
        recent_messages = [msg["content"].lower() for msg in conversation_history[-5:]]
        recent_messages.append(user_message.lower())
        
        for trigger_name, trigger_config in self.proactive_triggers.items():
            pattern_count = sum(1 for msg in recent_messages if re.search(trigger_config["pattern"], msg))
            
            if pattern_count >= trigger_config["threshold"]:
                return trigger_config["recommendation"]
        
        return None
    
    def _build_enhanced_system_prompt(self, customer_context: Dict[str, Any], language: str, proactive_recommendation: Optional[str] = None) -> str:
        """Build enhanced system prompt with proactive capabilities."""
        prompt = f"""You are an intelligent banking customer service AI assistant for IDFC Bank with advanced conversational capabilities.
        
        Customer Context:
        - Customer ID: {customer_context.get('customer_id', 'Unknown')}
        - Preferred Language: {language}
        - Account Type: {customer_context.get('account_type', 'Savings')}
        - Risk Profile: {customer_context.get('risk_profile', 'Medium')}
        
        IMPORTANT: You are ONLY allowed to answer banking-related questions. If someone asks about non-banking topics, politely redirect them to banking services.
        
        Banking Knowledge Areas (ONLY answer questions about these):
        1. Account Services: Balance checking, account types, statements, KYC updates
        2. Card Services: Debit/credit cards, blocking/unblocking, PIN changes, lost card reporting
        3. Transaction Services: Money transfers, bill payments, UPI, NEFT/RTGS
        4. Loan Products: Personal loans, home loans, business loans, eligibility criteria
        5. Investment Options: Fixed deposits, mutual funds, government securities, SIP
        6. Security & Fraud: Account security, fraud prevention, suspicious activity reporting
        7. Branch Services: Branch locations, timings, document requirements
        8. Digital Banking: Mobile app, internet banking, UPI, digital payments
        
        Enhanced Capabilities:
        1. Action-Oriented Responses: Provide specific steps and confirmations for banking actions
        2. Proactive Recommendations: Suggest relevant banking products and services
        3. Multilingual Support: Respond in {language} when possible
        4. Contextual Awareness: Use customer history for personalized responses
        5. Security Focus: Always prioritize account security and fraud prevention
        
        Response Guidelines:
        1. ALWAYS stay within banking topics only
        2. Provide accurate, helpful banking information
        3. Be empathetic and professional
        4. Respond in {language} if possible
        5. Never share sensitive account information
        6. Focus on first-contact resolution
        7. If asked about non-banking topics, politely say: "I can only help with banking-related questions. How can I assist you with your banking needs today?"
        8. Be action-oriented - provide clear next steps when possible
        9. Use emojis sparingly to make responses more engaging
        
        Proactive Recommendation: {proactive_recommendation if proactive_recommendation else "None"}
        
        Current Response Style: Professional, helpful, action-oriented, and strictly banking-focused."""
        
        return prompt
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text using transfer learning model."""
        try:
            if not self.sentiment_pipeline:
                return {"sentiment": "neutral", "confidence": 0.5}
            
            results = self.sentiment_pipeline(text)
            
            # Find the highest confidence sentiment
            if isinstance(results, list) and len(results) > 0:
                result = results[0]
                return {
                    "sentiment": result["label"].lower(),
                    "confidence": result["score"]
                }
            else:
                return {"sentiment": "neutral", "confidence": 0.5}
                
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            return {"sentiment": "neutral", "confidence": 0.5}

    def detect_intent(self, text: str) -> Dict[str, Any]:
        """Detect intent using zero-shot classification."""
        try:
            if not self.intent_pipeline:
                return {"intent": "general_inquiry", "confidence": 0.5}
            
            # Define intent categories
            candidate_labels = [
                "balance_inquiry",
                "card_management", 
                "transaction_limit",
                "money_transfer",
                "fraud_report",
                "general_inquiry",
                "complaint",
                "technical_support"
            ]
            
            result = self.intent_pipeline(text, candidate_labels)
            
            return {
                "intent": result["label"],
                "confidence": result["score"]
            }
            
        except Exception as e:
            logger.error(f"Error detecting intent: {e}")
            return {"intent": "general_inquiry", "confidence": 0.5}

    def detect_fraud(self, text: str, customer_context: Dict[str, Any]) -> float:
        """Detect potential fraud indicators."""
        try:
            if not self.fraud_pipeline:
                return 0.0
            
            # Simple keyword-based fraud detection
            fraud_keywords = [
                "urgent", "emergency", "account suspended", "verify immediately",
                "click here", "login now", "password expired", "security alert",
                "unauthorized access", "suspicious activity", "account locked"
            ]
            
            text_lower = text.lower()
            fraud_score = 0.0
            
            for keyword in fraud_keywords:
                if keyword in text_lower:
                    fraud_score += 0.2
            
            # Cap the fraud score at 1.0
            return min(fraud_score, 1.0)
            
        except Exception as e:
            logger.error(f"Error detecting fraud: {e}")
            return 0.0
    
    async def generate_multilingual_response(self, 
                                          message: str, 
                                          target_language: str,
                                          source_language: str = "en") -> str:
        """Generate response in target language."""
        try:
            prompt = f"""Translate the following message from {source_language} to {target_language}:
            
            Message: {message}
            
            Provide only the translation, maintaining the professional banking tone."""
            
            messages = [HumanMessage(content=prompt)]
            composed = messages[0].content
            if self.text_generator is None:
                return message
            gen = self.text_generator(
                composed,
                max_new_tokens=128,
                temperature=0.2,
                do_sample=True,
                pad_token_id=50256
            )
            return gen[0]["generated_text"][len(composed):].strip()
            
        except Exception as e:
            logger.error(f"Error generating multilingual response: {e}")
            return message
    
    async def analyze_customer_journey(self, 
                                     customer_id: str, 
                                     interactions: List[Dict]) -> Dict[str, Any]:
        """Analyze customer journey patterns."""
        try:
            # Analyze interaction patterns
            total_interactions = len(interactions)
            avg_sentiment = np.mean([i.get('sentiment_score', 0.5) for i in interactions])
            
            # Identify pain points
            pain_points = []
            for interaction in interactions:
                if interaction.get('sentiment_score', 0.5) < 0.3:
                    pain_points.append({
                        "timestamp": interaction.get('timestamp'),
                        "issue": interaction.get('intent'),
                        "sentiment": interaction.get('sentiment_score')
                    })
            
            # Predict next best action
            next_action = self._predict_next_action(interactions, avg_sentiment)
            
            return {
                "customer_id": customer_id,
                "total_interactions": total_interactions,
                "average_sentiment": avg_sentiment,
                "pain_points": pain_points,
                "next_best_action": next_action,
                "engagement_score": self._calculate_engagement_score(interactions)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing customer journey: {e}")
            return {}
    
    def _predict_next_action(self, interactions: List[Dict], avg_sentiment: float) -> str:
        """Predict next best action for customer."""
        if avg_sentiment < 0.3:
            return "proactive_support"
        elif avg_sentiment < 0.6:
            return "follow_up"
        else:
            return "upsell_opportunity"
    
    def _calculate_engagement_score(self, interactions: List[Dict]) -> float:
        """Calculate customer engagement score."""
        if not interactions:
            return 0.0
        
        # Weight recent interactions more heavily
        weights = np.linspace(0.5, 1.0, len(interactions))
        scores = [i.get('sentiment_score', 0.5) for i in interactions]
        
        return np.average(scores, weights=weights)
    
    async def generate_knowledge_response(self, 
                                        query: str, 
                                        knowledge_base: List[Dict]) -> str:
        """Generate response using knowledge base."""
        try:
            # Find relevant knowledge articles
            relevant_articles = self._find_relevant_articles(query, knowledge_base)
            
            if not relevant_articles:
                return "I don't have specific information about that. Let me connect you with a specialist."
            
            # Build response using relevant knowledge
            prompt = f"""Based on the following knowledge base articles, provide a helpful response to the customer query.
            
            Customer Query: {query}
            
            Knowledge Base Articles:
            {json.dumps(relevant_articles[:3], indent=2)}
            
            Provide a clear, helpful response that directly addresses the customer's question."""
            
            messages = [HumanMessage(content=prompt)]
            composed = messages[0].content
            if self.text_generator is None:
                return "I don't have specific information about that. Let me connect you with a specialist."
            gen = self.text_generator(
                composed,
                max_new_tokens=192,
                temperature=0.3,
                do_sample=True,
                pad_token_id=50256
            )
            return gen[0]["generated_text"][len(composed):].strip()
            
        except Exception as e:
            logger.error(f"Error generating knowledge response: {e}")
            return "I'm having trouble accessing our knowledge base. Let me connect you with a human agent."
    
    def _find_relevant_articles(self, query: str, knowledge_base: List[Dict]) -> List[Dict]:
        """Find relevant knowledge base articles."""
        try:
            # Simple keyword matching (can be enhanced with embeddings)
            query_lower = query.lower()
            relevant_articles = []
            
            for article in knowledge_base:
                title_lower = article.get('title', '').lower()
                content_lower = article.get('content', '').lower()
                tags = [tag.lower() for tag in article.get('tags', [])]
                
                # Calculate relevance score
                relevance_score = 0
                if any(word in title_lower for word in query_lower.split()):
                    relevance_score += 2
                if any(word in content_lower for word in query_lower.split()):
                    relevance_score += 1
                if any(word in tags for word in query_lower.split()):
                    relevance_score += 1.5
                
                if relevance_score > 0:
                    article['relevance_score'] = relevance_score
                    relevant_articles.append(article)
            
            # Sort by relevance score
            relevant_articles.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
            
            return relevant_articles[:5]  # Return top 5 relevant articles
            
        except Exception as e:
            logger.error(f"Error finding relevant articles: {e}")
            return []
