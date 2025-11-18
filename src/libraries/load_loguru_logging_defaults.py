# This file is the master template for my chosen Loguru setup
from loguru import logger
import sys
import os
from pathlib import Path


def configure_logging():
    """
    Configure loguru logging with standardized settings.
    
    This function sets up console and file logging with appropriate
    levels and formatting for the AutomateTheRepetitive framework.
    """
    # Remove any existing handlers first
    logger.remove()
    
    # Ensure logs directory exists
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Get log level from environment or default to INFO
    console_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
    if console_level == 'DEBUG' and not os.environ.get('TESTING'):
        console_level = 'INFO'  # Override DEBUG in non-testing environments
    
    # Add a handler for the console that logs messages at the configured level with colorization enabled
    logger.add(
        sys.stdout, 
        level=console_level, 
        colorize=True, 
        format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>", 
        diagnose=True
    )
    
    # Add a handler for permanent storage with automatic rotation
    # Caution; This will log sensitive data from crash reports
    logger.add(
        "logs/file_processing_{time:YYYY-MM-DD}.log", 
        rotation="00:00", 
        retention="9 days",
        level="INFO",
        encoding="utf-8"
    )
    
    # Add detailed app.log for debugging with DEBUG level
    logger.add(
        "logs/app.log", 
        level="DEBUG", 
        rotation="10 MB", 
        retention=3, 
        encoding="utf-8"
    )
    
    logger.info("Loguru logging configuration complete")


# Initialize logging when module is imported
configure_logging()