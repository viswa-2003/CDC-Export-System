import logging
import json
from datetime import datetime
from app.config import settings

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName
        }
        
        # Add extra fields if they exist
        if hasattr(record, 'jobId'):
            log_record['jobId'] = record.jobId
        if hasattr(record, 'consumerId'):
            log_record['consumerId'] = record.consumerId
        if hasattr(record, 'exportType'):
            log_record['exportType'] = record.exportType
        if hasattr(record, 'rowsExported'):
            log_record['rowsExported'] = record.rowsExported
        if hasattr(record, 'duration'):
            log_record['duration'] = record.duration
        if hasattr(record, 'error'):
            log_record['error'] = record.error
            
        return json.dumps(log_record)

def setup_logger():
    """Setup logger with JSON formatting"""
    logger = logging.getLogger()
    logger.setLevel(settings.log_level)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    if settings.environment == "production":
        console_handler.setFormatter(JsonFormatter())
    else:
        console_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
    
    logger.addHandler(console_handler)
    return logger

def get_logger(name):
    """Get a logger with the given name"""
    return logging.getLogger(name)
