from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.utils.logger import setup_logger
from app.config import settings
import asyncio
import signal
import logging

# Setup logging
logger = setup_logger()

# Create FastAPI app
app = FastAPI(
    title="CDC Export System",
    description="Production-ready incremental export system with Change Data Capture",
    version="1.0.0"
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
app.include_router(router)

@app.on_event("startup")
async def startup_event():
    """Startup event handler"""
    logger.info(f"Starting CDC Export System in {settings.environment} mode")
    logger.info(f"Database URL: {settings.database_url}")

@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event handler"""
    logger.info("Shutting down CDC Export System")

# Graceful shutdown
def handle_exit(sig, frame):
    """Handle exit signals"""
    logger.info(f"Received signal {sig}, shutting down...")
    asyncio.create_task(shutdown_event())
    
signal.signal(signal.SIGINT, handle_exit)
signal.signal(signal.SIGTERM, handle_exit)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development"
    )
