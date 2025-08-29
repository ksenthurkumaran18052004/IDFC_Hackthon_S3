#!/usr/bin/env python3
"""
Simple Startup Script for GenAI Banking CX Platform
Starts the application without loading heavy AI models initially
"""

import uvicorn
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    logger.info("Starting GenAI Banking CX Platform (Simple Mode)...")
    logger.info("AI models will load on first use to speed up startup")
    
    # Start the FastAPI application
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
