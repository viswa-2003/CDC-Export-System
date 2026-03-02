import pytest
import asyncio
from typing import Generator, AsyncGenerator
from fastapi.testclient import TestClient
from app.main import app
import asyncpg
from datetime import datetime, timedelta
import random

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def db_pool():
    """Create a database connection pool for testing"""
    pool = await asyncpg.create_pool(
        user="user",
        password="password",
        database="mydatabase",
        host="localhost",
        port=5432,
        min_size=1,
        max_size=5
    )
    yield pool
    await pool.close()

@pytest.fixture(scope="function")
async def clean_db(db_pool):
    """Clean the database before each test"""
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM watermarks")
        # Don't delete users, just ensure we have test data
    yield db_pool

@pytest.fixture
def client() -> Generator:
    """Create a test client"""
    with TestClient(app) as test_client:
        yield test_client

@pytest.fixture
def test_consumer_id() -> str:
    """Generate a test consumer ID"""
    return f"test-consumer-{random.randint(1000, 9999)}"

@pytest.fixture
async def setup_test_data(db_pool):
    """Setup test data in the database"""
    async with db_pool.acquire() as conn:
        # Insert test users
        now = datetime.utcnow()
        yesterday = now - timedelta(days=1)
        last_week = now - timedelta(days=7)
        
        await conn.execute("""
            INSERT INTO users (name, email, created_at, updated_at, is_deleted)
            VALUES 
                ('Test User 1', 'test1@example.com', $1, $1, false),
                ('Test User 2', 'test2@example.com', $2, $2, false),
                ('Test User 3', 'test3@example.com', $3, $3, true)
        """, last_week, yesterday, now)
        
    yield
