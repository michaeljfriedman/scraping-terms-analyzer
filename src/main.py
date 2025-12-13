import os
from fastapi import FastAPI

from src.logging_config import setup_logging
from src.routes.analyze import router as analyze_router

log_level = os.getenv("LOG_LEVEL", "INFO")
logger = setup_logging(log_level)

app = FastAPI(
    title="Scraping Terms Analyzer API",
    description="API for analyzing scraping terms",
    version="1.0.0"
)

app.include_router(analyze_router)


@app.on_event("startup")
async def startup_event():
    logger.info("Application starting up")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Application shutting down")
