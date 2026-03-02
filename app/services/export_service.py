from datetime import datetime
from typing import Optional, Tuple, AsyncGenerator
import asyncpg
from app.utils.csv_writer import write_export_file
from app.utils.logger import get_logger

logger = get_logger(__name__)

class ExportService:
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool
        
    async def full_export(self, consumer_id: str, filename: str) -> Tuple[str, int]:
        """Export all non-deleted users"""
        logger.info(f"Starting full export for consumer {consumer_id}")
        
        async def row_generator():
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    async for row in conn.cursor(
                        "SELECT id, name, email, created_at, updated_at, is_deleted "
                        "FROM users WHERE is_deleted = FALSE "
                        "ORDER BY id"
                    ):
                        yield dict(row)
                        
        headers = ["id", "name", "email", "created_at", "updated_at", "is_deleted"]
        filepath, row_count = await write_export_file(filename, headers, row_generator())
        
        logger.info(f"Full export completed: {row_count} rows written to {filename}")
        return filepath, row_count
        
    async def incremental_export(self, consumer_id: str, filename: str, 
                                last_watermark: Optional[datetime]) -> Tuple[str, int]:
        """Export only records updated since last watermark"""
        logger.info(f"Starting incremental export for consumer {consumer_id}")
        
        if not last_watermark:
            # If no watermark, do full export
            return await self.full_export(consumer_id, filename)
            
        async def row_generator():
            async with self.pool.acquire() as conn:
                async with conn.transaction():
                    async for row in conn.cursor(
                        "SELECT id, name, email, created_at, updated_at, is_deleted "
                        "FROM users WHERE updated_at > $1 AND is_deleted = FALSE "
                        "ORDER BY updated_at",
                        last_watermark
                    ):
                        yield dict(row)
                        
        headers = ["id", "name", "email", "created_at", "updated_at", "is_deleted"]
        filepath, row_count = await write_export_file(filename, headers, row_generator())
        
        logger.info(f"Incremental export completed: {row_count} rows written to {filename}")
        return filepath, row_count
        
    async def delta_export(self, consumer_id: str, filename: str, 
                          last_watermark: Optional[datetime]) -> Tuple[str, int]:
        """Export delta changes with operation type"""
        logger.info(f"Starting delta export for consumer {consumer_id}")
        
        if not last_watermark:
            # If no watermark, treat all as INSERT
            async def row_generator():
                async with self.pool.acquire() as conn:
                    async with conn.transaction():
                        async for row in conn.cursor(
                            "SELECT id, name, email, created_at, updated_at, is_deleted "
                            "FROM users WHERE is_deleted = FALSE "
                            "ORDER BY id"
                        ):
                            row_dict = dict(row)
                            row_dict['operation'] = 'INSERT'
                            yield row_dict
        else:
            async def row_generator():
                async with self.pool.acquire() as conn:
                    async with conn.transaction():
                        # Get all changes since last watermark
                        async for row in conn.cursor(
                            "SELECT id, name, email, created_at, updated_at, is_deleted "
                            "FROM users WHERE updated_at > $1 "
                            "ORDER BY updated_at",
                            last_watermark
                        ):
                            row_dict = dict(row)
                            
                            # Determine operation type
                            if row_dict['is_deleted']:
                                row_dict['operation'] = 'DELETE'
                            elif row_dict['created_at'] == row_dict['updated_at']:
                                row_dict['operation'] = 'INSERT'
                            else:
                                row_dict['operation'] = 'UPDATE'
                                
                            # For DELETE operations, we only need ID and operation
                            if row_dict['operation'] == 'DELETE':
                                yield {
                                    'operation': 'DELETE',
                                    'id': row_dict['id']
                                }
                            else:
                                yield row_dict
                                
        headers = ["operation", "id", "name", "email", "created_at", "updated_at", "is_deleted"]
        filepath, row_count = await write_export_file(filename, headers, row_generator())
        
        logger.info(f"Delta export completed: {row_count} rows written to {filename}")
        return filepath, row_count
