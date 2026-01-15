# api/logging_config.py
"""
Robust logging configuration for IntelliQuery.
"""

import os
import logging
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path

# Create logs directory
LOGS_DIR = Path(__file__).resolve().parent.parent / 'logs'
LOGS_DIR.mkdir(exist_ok=True)


def setup_logging():
    """Configure application-wide logging."""
    
    # Define log format
    detailed_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_format = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console Handler (INFO level)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_format)
    root_logger.addHandler(console_handler)
    
    # Application Log File (DEBUG level, rotating)
    app_handler = RotatingFileHandler(
        LOGS_DIR / 'app.log',
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    app_handler.setLevel(logging.DEBUG)
    app_handler.setFormatter(detailed_format)
    root_logger.addHandler(app_handler)
    
    # Error Log File (ERROR level only)
    error_handler = RotatingFileHandler(
        LOGS_DIR / 'error.log',
        maxBytes=10*1024*1024,
        backupCount=10,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_format)
    root_logger.addHandler(error_handler)
    
    # Query Log File (for tracking all queries)
    query_handler = TimedRotatingFileHandler(
        LOGS_DIR / 'queries.log',
        when='midnight',
        interval=1,
        backupCount=30,
        encoding='utf-8'
    )
    query_handler.setLevel(logging.INFO)
    query_handler.setFormatter(detailed_format)
    
    query_logger = logging.getLogger('queries')
    query_logger.addHandler(query_handler)
    query_logger.setLevel(logging.INFO)
    
    # Auth Log File (for authentication events)
    auth_handler = TimedRotatingFileHandler(
        LOGS_DIR / 'auth.log',
        when='midnight',
        interval=1,
        backupCount=90,
        encoding='utf-8'
    )
    auth_handler.setLevel(logging.INFO)
    auth_handler.setFormatter(detailed_format)
    
    auth_logger = logging.getLogger('auth')
    auth_logger.addHandler(auth_handler)
    auth_logger.setLevel(logging.INFO)
    
    # Database Log File (for database operations)
    db_handler = RotatingFileHandler(
        LOGS_DIR / 'database.log',
        maxBytes=10*1024*1024,
        backupCount=5,
        encoding='utf-8'
    )
    db_handler.setLevel(logging.DEBUG)
    db_handler.setFormatter(detailed_format)
    
    db_logger = logging.getLogger('database')
    db_logger.addHandler(db_handler)
    db_logger.setLevel(logging.DEBUG)
    
    # LLM Log File (for LLM API calls)
    llm_handler = RotatingFileHandler(
        LOGS_DIR / 'llm.log',
        maxBytes=10*1024*1024,
        backupCount=5,
        encoding='utf-8'
    )
    llm_handler.setLevel(logging.DEBUG)
    llm_handler.setFormatter(detailed_format)
    
    llm_logger = logging.getLogger('llm')
    llm_logger.addHandler(llm_handler)
    llm_logger.setLevel(logging.DEBUG)
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name."""
    return logging.getLogger(name)


# Specialized loggers
class QueryLogger:
    """Logger specifically for query operations."""
    
    def __init__(self):
        self.logger = logging.getLogger('queries')
    
    def log_query(self, user_id: int, query_type: str, input_text: str, 
                  generated_query: str = None, status: str = 'pending',
                  execution_time_ms: int = None, error: str = None):
        """Log a query operation."""
        log_data = {
            'user_id': user_id,
            'query_type': query_type,
            'input_text': input_text[:200],  # Truncate for log
            'status': status,
        }
        
        if generated_query:
            log_data['generated_query'] = generated_query[:500]
        if execution_time_ms:
            log_data['execution_time_ms'] = execution_time_ms
        if error:
            log_data['error'] = error
            self.logger.error(f"Query failed: {log_data}")
        else:
            self.logger.info(f"Query executed: {log_data}")


class AuthLogger:
    """Logger specifically for authentication events."""
    
    def __init__(self):
        self.logger = logging.getLogger('auth')
    
    def log_login(self, username: str, ip_address: str = None, success: bool = True):
        """Log a login attempt."""
        if success:
            self.logger.info(f"Login successful: user={username}, ip={ip_address}")
        else:
            self.logger.warning(f"Login failed: user={username}, ip={ip_address}")
    
    def log_logout(self, username: str, ip_address: str = None):
        """Log a logout event."""
        self.logger.info(f"Logout: user={username}, ip={ip_address}")
    
    def log_registration(self, username: str, email: str, ip_address: str = None):
        """Log a new registration."""
        self.logger.info(f"New registration: user={username}, email={email}, ip={ip_address}")
    
    def log_password_change(self, username: str, ip_address: str = None):
        """Log a password change."""
        self.logger.info(f"Password changed: user={username}, ip={ip_address}")


class DatabaseLogger:
    """Logger specifically for database operations."""
    
    def __init__(self):
        self.logger = logging.getLogger('database')
    
    def log_connection(self, user_id: int, db_type: str, host: str, 
                       database: str, success: bool = True, error: str = None):
        """Log a database connection attempt."""
        if success:
            self.logger.info(
                f"DB connection successful: user_id={user_id}, type={db_type}, "
                f"host={host}, database={database}"
            )
        else:
            self.logger.error(
                f"DB connection failed: user_id={user_id}, type={db_type}, "
                f"host={host}, database={database}, error={error}"
            )
    
    def log_query_execution(self, user_id: int, db_type: str, 
                           query: str, execution_time_ms: int = None, 
                           rows_affected: int = None, error: str = None):
        """Log a query execution."""
        if error:
            self.logger.error(
                f"Query execution failed: user_id={user_id}, type={db_type}, "
                f"query={query[:200]}, error={error}"
            )
        else:
            self.logger.info(
                f"Query executed: user_id={user_id}, type={db_type}, "
                f"time_ms={execution_time_ms}, rows={rows_affected}"
            )


class LLMLogger:
    """Logger specifically for LLM API operations."""
    
    def __init__(self):
        self.logger = logging.getLogger('llm')
    
    def log_request(self, user_id: int, prompt_type: str, 
                    input_length: int, model: str = 'deepseek-chat'):
        """Log an LLM API request."""
        self.logger.info(
            f"LLM request: user_id={user_id}, type={prompt_type}, "
            f"input_chars={input_length}, model={model}"
        )
    
    def log_response(self, user_id: int, prompt_type: str,
                     output_length: int, tokens_used: int = 0,
                     response_time_ms: int = None, error: str = None):
        """Log an LLM API response."""
        if error:
            self.logger.error(
                f"LLM error: user_id={user_id}, type={prompt_type}, error={error}"
            )
        else:
            self.logger.info(
                f"LLM response: user_id={user_id}, type={prompt_type}, "
                f"output_chars={output_length}, tokens={tokens_used}, time_ms={response_time_ms}"
            )


# Initialize loggers
query_logger = QueryLogger()
auth_logger = AuthLogger()
db_logger = DatabaseLogger()
llm_logger = LLMLogger()
