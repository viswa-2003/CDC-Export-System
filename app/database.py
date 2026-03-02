from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings
import asyncpg
import logging
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

# Get database URL
database_url = settings.get_database_url()

# Create async engine
engine = create_async_engine(
    database_url,
    echo=settings.environment == "development",
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True  # Verify connections before using
)

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
async def get_pool():
    """Create a connection pool for raw asyncpg connections"""
    try:
        # Parse the database URL
        db_url = settings.database_url
        
        # Handle different URL formats
        if db_url.startswith('postgresql://'):
            db_url = db_url.replace('postgresql://', '')
        
        # Split user:pass@host:port/db
        parts = db_url.split('@')
        if len(parts) != 2:
            raise ValueError(f"Invalid database URL format: {db_url}")
            
        auth_part, host_part = parts
        user_pass = auth_part.split(':')
        if len(user_pass) != 2:
            raise ValueError(f"Invalid auth part: {auth_part}")
            
        user, password = user_pass
        
        # Handle host:port/db
        if '/' in host_part:
            host_port, db = host_part.split('/', 1)
            if ':' in host_port:
                host, port_str = host_port.split(':')
                port = int(port_str)
            else:
                host = host_port
                port = 5432
        else:
            host = host_part
            port = 5432
            db = settings.db_name
            
        # Remove any query parameters from db name
        db = db.split('?')[0]
        
        logger.info(f"Connecting to database at {host}:{port}/{db}")
        
        # Create connection pool
        pool = await asyncpg.create_pool(
            user=user,
            password=password,
            database=db,
            host=host,
            port=port,
            min_size=2,
            max_size=10,
            command_timeout=60,
            max_queries=50000,
            max_inactive_connection_lifetime=300
        )
        
        # Test connection
        async with pool.acquire() as conn:
            await conn.execute('SELECT 1')
            
        logger.info(f"Successfully connected to database at {host}:{port}/{db}")
        return pool
        
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        raise
