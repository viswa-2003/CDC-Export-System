from datetime import datetime
from typing import Optional
import asyncpg
from app.utils.logger import get_logger

logger = get_logger(__name__)

class WatermarkService:
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool
        
    async def get_watermark(self, consumer_id: str) -> Optional[datetime]:
        """Get the last exported at timestamp for a consumer"""
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT last_exported_at FROM watermarks WHERE consumer_id = $1",
                consumer_id
            )
            return row['last_exported_at'] if row else None
            
    async def update_watermark(self, consumer_id: str, last_exported_at: datetime):
        """Update the watermark for a consumer"""
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute("""
                    INSERT INTO watermarks (consumer_id, last_exported_at, updated_at)
                    VALUES ($1, $2, NOW())
                    ON CONFLICT (consumer_id) 
                    DO UPDATE SET 
                        last_exported_at = $2,
                        updated_at = NOW()
                """, consumer_id, last_exported_at)
                
        logger.info(f"Updated watermark for consumer {consumer_id} to {last_exported_at}")
        
    async def watermark_exists(self, consumer_id: str) -> bool:
        """Check if watermark exists for consumer"""
        async with self.pool.acquire() as conn:
            row = await conn.fetchval(
                "SELECT COUNT(*) FROM watermarks WHERE consumer_id = $1",
                consumer_id
            )
            return row > 0
