from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://user:password@db:5432/mydatabase"
    db_user: str = "user"
    db_password: str = "password"
    db_name: str = "mydatabase"
    db_host: str = "db"
    db_port: int = 5432
    
    # Application
    port: int = 8080
    host: str = "0.0.0.0"
    environment: str = "development"
    log_level: str = "INFO"
    
    # Export
    export_dir: str = "/app/output"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        
    def get_database_url(self) -> str:
        """Get database URL for asyncpg"""
        # Use environment variables if available
        if os.getenv('DATABASE_URL'):
            url = os.getenv('DATABASE_URL')
        else:
            url = f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"
        
        # Convert to asyncpg format
        if url.startswith('postgresql://'):
            url = url.replace('postgresql://', 'postgresql+asyncpg://', 1)
        return url

settings = Settings()
