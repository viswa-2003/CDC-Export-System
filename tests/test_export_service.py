import pytest
from datetime import datetime, timedelta
from app.services.export_service import ExportService
from app.services.watermark_service import WatermarkService
import os
import asyncio

pytestmark = pytest.mark.asyncio

async def test_full_export(db_pool, test_consumer_id):
    """Test full export functionality"""
    service = ExportService(db_pool)
    filename = f"test_full_{test_consumer_id}.csv"
    
    filepath, row_count = await service.full_export(test_consumer_id, filename)
    
    assert filepath is not None
    assert row_count > 0
    assert os.path.exists(filepath)
    
    # Clean up
    os.remove(filepath)

async def test_incremental_export_without_watermark(db_pool, test_consumer_id):
    """Test incremental export without watermark (should fall back to full)"""
    service = ExportService(db_pool)
    filename = f"test_inc_{test_consumer_id}.csv"
    
    filepath, row_count = await service.incremental_export(
        test_consumer_id, filename, None
    )
    
    assert filepath is not None
    assert row_count > 0
    os.remove(filepath)

async def test_incremental_export_with_watermark(db_pool, test_consumer_id):
    """Test incremental export with watermark"""
    # Set up watermark service
    watermark_service = WatermarkService(db_pool)
    
    # Set watermark to recent timestamp
    recent = datetime.utcnow() - timedelta(hours=1)
    await watermark_service.update_watermark(test_consumer_id, recent)
    
    # Get watermark
    watermark = await watermark_service.get_watermark(test_consumer_id)
    
    # Run incremental export
    export_service = ExportService(db_pool)
    filename = f"test_inc_{test_consumer_id}.csv"
    
    filepath, row_count = await export_service.incremental_export(
        test_consumer_id, filename, watermark
    )
    
    assert filepath is not None
    os.remove(filepath)

async def test_delta_export(db_pool, test_consumer_id):
    """Test delta export functionality"""
    # Set up watermark
    watermark_service = WatermarkService(db_pool)
    await watermark_service.update_watermark(
        test_consumer_id, 
        datetime.utcnow() - timedelta(days=7)
    )
    
    watermark = await watermark_service.get_watermark(test_consumer_id)
    
    # Run delta export
    export_service = ExportService(db_pool)
    filename = f"test_delta_{test_consumer_id}.csv"
    
    filepath, row_count = await export_service.delta_export(
        test_consumer_id, filename, watermark
    )
    
    assert filepath is not None
    assert row_count >= 0
    
    # Verify CSV contains operation column
    with open(filepath, 'r') as f:
        header = f.readline().strip()
        assert 'operation' in header
        
    os.remove(filepath)

async def test_watermark_service(db_pool, test_consumer_id):
    """Test watermark service operations"""
    service = WatermarkService(db_pool)
    
    # Initially no watermark
    exists = await service.watermark_exists(test_consumer_id)
    assert not exists
    
    # Update watermark
    now = datetime.utcnow()
    await service.update_watermark(test_consumer_id, now)
    
    # Check exists
    exists = await service.watermark_exists(test_consumer_id)
    assert exists
    
    # Get watermark
    retrieved = await service.get_watermark(test_consumer_id)
    assert retrieved is not None
    
    # Update again
    later = now + timedelta(hours=1)
    await service.update_watermark(test_consumer_id, later)
    retrieved = await service.get_watermark(test_consumer_id)
    
    # Convert to naive datetime for comparison
    retrieved_naive = retrieved.replace(tzinfo=None)
    assert abs((retrieved_naive - later).total_seconds()) < 1
