# This file is the master template for my chosen Loguru setup
from loguru import logger
import sys
import os

logger.remove()  # Remove the default handler

# Get log level from environment or default to INFO
console_level = os.environ.get('LOG_LEVEL', 'INFO').upper()
if console_level == 'DEBUG' and not os.environ.get('TESTING'):
    console_level = 'INFO'  # Override DEBUG in non-testing environments

# Add a handler for the console that logs messages at the INFO level with colorization enabled and live data in crashes
logger.add(sys.stdout, level=console_level, 
           colorize=True, 
           format="<green>{time}</green> <level>{message}</level>", 
           diagnose=True)

# Add a handler for permanent storage with automatic rotation.  Caution; This will log sensitive data from crash reports
logger.add("LOGS/file_processing_{time:YYYY-MM-DD}.log", rotation="00:00", retention="9 days")

# Add detailed app.log for debugging with DEBUG level - fix the path
logger.add("LOGS/app.log", level="DEBUG", rotation="10 MB", retention=3, encoding="utf-8")