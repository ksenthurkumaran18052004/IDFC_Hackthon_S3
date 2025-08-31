from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path

from database import connect_to_mongo, close_mongo_connection
from routers import customer_router, agent_router, analytics_router
from routers.admin_router_dev import router as admin_router_dev
from routers.auth_router_dev import router as auth_router_dev
from ai_engine import AIEngine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global AI engine instance
ai_engine = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global ai_engine
    
    # Initialize database
    await connect_to_mongo()
    logger.info("Database initialized successfully")
    
    # Initialize AI engine lazily (will be loaded when first needed)
    try:
        ai_engine = AIEngine()
        # Don't load models during startup - load them on first use
        logger.info("AI engine initialized (models will load on first use)")
    except Exception as e:
        logger.error(f"Failed to initialize AI engine: {e}")
        ai_engine = None
    
    # Set AI engine in routers
    customer_router.set_ai_engine(ai_engine)
    agent_router.set_ai_engine(ai_engine)
    
    yield
    
    # Cleanup
    logger.info("Shutting down application...")
    await close_mongo_connection()

# Create FastAPI app
app = FastAPI(
    title="GenAI Banking CX Platform",
    description="Revolutionary AI-powered banking customer experience platform for IDFC Hackathon",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router_dev, prefix="/api/auth", tags=["Authentication"])
app.include_router(customer_router.router, prefix="/api/customer", tags=["Customer"])
app.include_router(agent_router.router, prefix="/api/agent", tags=["Agent"])
app.include_router(admin_router_dev, prefix="/api/admin", tags=["Admin"])
app.include_router(analytics_router.router, prefix="/api/analytics", tags=["Analytics"])

# Mount static files
app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except:
            # Remove broken connections
            self.disconnect(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                self.disconnect(connection)

manager = ConnectionManager()

# WebSocket endpoints
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"You wrote: {data}", websocket)
            await manager.broadcast(f"Client #{client_id} says: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"Client #{client_id} left the chat")

# Root endpoint
@app.get("/")
async def root():
    """Serve a simple landing page with links to the UI."""
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>GenAI Banking CX Platform - IDFC Hackathon</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; color: white; }
            .container { max-width: 800px; margin: 0 auto; background: rgba(255,255,255,0.1); padding: 40px; border-radius: 15px; backdrop-filter: blur(10px); }
            .button { background: #4CAF50; color: white; padding: 15px 30px; text-decoration: none; border-radius: 8px; display: inline-block; margin: 10px; font-weight: bold; }
            .button:hover { background: #45a049; transform: scale(1.05); }
            .feature { background: rgba(255,255,255,0.1); padding: 20px; margin: 15px 0; border-radius: 10px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🏦 GenAI Banking CX Platform</h1>
            <h2>IDFC Hackathon - Revolutionizing Banking</h2>
            
            <div style="margin: 30px 0;">
                <a href="/customer" class="button">🚀 Customer Portal</a>
                <a href="/admin" class="button">⚙️ Admin Dashboard</a>
                <a href="/docs" class="button">📚 API Docs</a>
            </div>
            
            <div class="feature">
                <h3>✨ Revolutionary Features:</h3>
                <ul>
                    <li><strong>Instant Actions:</strong> Execute banking operations through natural language</li>
                    <li><strong>Proactive Intelligence:</strong> AI-powered recommendations</li>
                    <li><strong>Multilingual Support:</strong> 10+ Indian languages</li>
                    <li><strong>Agent Empowerment:</strong> AI-augmented dashboards</li>
                    <li><strong>Real-time Analytics:</strong> Performance monitoring</li>
                </ul>
            </div>
            
            <div class="feature">
                <h3>🧪 Quick Test:</h3>
                <p>Try these commands in the Customer Portal:</p>
                <ul>
                    <li>"Freeze my debit card"</li>
                    <li>"Check my balance"</li>
                    <li>"Set transaction limit to Rs.5,000"</li>
                </ul>
            </div>
        </div>
    </body>
    </html>
    """)

# Customer portal redirect
@app.get("/customer")
async def customer_portal():
    """Redirect to customer portal."""
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Redirecting to Customer Portal...</title>
        <meta http-equiv="refresh" content="0; url=/frontend/customer/index.html">
    </head>
    <body>
        <p>Redirecting to Customer Portal...</p>
        <p>If you are not redirected automatically, <a href="/frontend/customer/index.html">click here</a>.</p>
    </body>
    </html>
    """)

# Admin dashboard redirect
@app.get("/admin")
async def admin_dashboard():
    """Redirect to admin login page."""
    return HTMLResponse(content="""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Redirecting to Admin Login...</title>
        <meta http-equiv="refresh" content="0; url=/frontend/admin/login.html">
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; color: white; display: flex; align-items: center; justify-content: center; }
            .container { max-width: 600px; margin: 0 auto; background: rgba(255,255,255,0.1); padding: 40px; border-radius: 15px; backdrop-filter: blur(10px); text-align: center; }
            .spinner { border: 4px solid rgba(255,255,255,0.3); border-radius: 50%; border-top: 4px solid white; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 20px auto; }
            @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
            .button { background: #4CAF50; color: white; padding: 15px 30px; text-decoration: none; border-radius: 8px; display: inline-block; margin: 10px; font-weight: bold; }
            .button:hover { background: #45a049; transform: scale(1.05); }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🏦 Admin Access</h1>
            <h2>Redirecting to Admin Login...</h2>
            
            <div class="spinner"></div>
            
            <p>Please wait while we redirect you to the secure admin login page.</p>
            
            <div style="margin: 30px 0;">
                <a href="/frontend/admin/login.html" class="button">🔐 Go to Admin Login</a>
                <a href="/" class="button">🏠 Back to Home</a>
            </div>
            
            <p><small>If you are not redirected automatically, click the button above.</small></p>
        </div>
    </body>
    </html>
    """)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "ai_engine": "initialized" if ai_engine else "not_loaded",
        "database": "connected",
        "timestamp": "2025-08-27T22:30:00Z"
    }

# Features endpoint
@app.get("/api/features")
async def get_features():
    return {
        "platform": "GenAI Banking CX Platform",
        "hackathon": "IDFC Hackathon",
        "revolutionary_features": {
            "instant_actions": {
                "description": "Execute banking operations through natural language",
                "examples": [
                    "Freeze my debit card",
                    "Set transaction limit to Rs.5,000", 
                    "Check my balance"
                ]
            },
            "proactive_intelligence": {
                "description": "Smart recommendations based on behavior patterns",
                "features": [
                    "Predictive alerts",
                    "Smart Flexi-Limit Plan",
                    "Behavioral insights"
                ]
            },
            "multilingual_support": {
                "description": "10+ Indian languages with cultural context",
                "languages": [
                    "Hindi", "Tamil", "Telugu", "Bengali", "Marathi",
                    "Gujarati", "Kannada", "Malayalam", "Punjabi"
                ]
            },
            "agent_empowerment": {
                "description": "AI-augmented dashboards and insights",
                "features": [
                    "Real-time customer insights",
                    "Knowledge retrieval",
                    "Performance analytics"
                ]
            },
            "advanced_ai": {
                "description": "Local TinyLlama integration with offline capabilities",
                "capabilities": [
                    "Sentiment analysis",
                    "Intent detection", 
                    "Fraud detection"
                ]
            }
        }
    }
