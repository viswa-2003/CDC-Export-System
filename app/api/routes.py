from fastapi import APIRouter, Header, HTTPException, BackgroundTasks, Request
from datetime import datetime
from typing import Optional
from app.models import HealthResponse, ExportResponse, WatermarkResponse
from app.export_job import start_export_job, get_job
from app.services.watermark_service import WatermarkService
from app.database import get_pool
import asyncio

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="ok",
        timestamp=datetime.utcnow()
    )

@router.post("/exports/full", response_model=ExportResponse, status_code=202)
async def full_export(
    x_consumer_id: str = Header(..., alias="X-Consumer-ID")
):
    """Trigger a full export"""
    job_id = await start_export_job(x_consumer_id, "full")
    
    return ExportResponse(
        jobId=job_id,
        status="started",
        exportType="full",
        outputFilename=f"full_{x_consumer_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    )

@router.post("/exports/incremental", response_model=ExportResponse, status_code=202)
async def incremental_export(
    x_consumer_id: str = Header(..., alias="X-Consumer-ID")
):
    """Trigger an incremental export"""
    job_id = await start_export_job(x_consumer_id, "incremental")
    
    return ExportResponse(
        jobId=job_id,
        status="started",
        exportType="incremental",
        outputFilename=f"incremental_{x_consumer_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    )

@router.post("/exports/delta", response_model=ExportResponse, status_code=202)
async def delta_export(
    x_consumer_id: str = Header(..., alias="X-Consumer-ID")
):
    """Trigger a delta export"""
    job_id = await start_export_job(x_consumer_id, "delta")
    
    return ExportResponse(
        jobId=job_id,
        status="started",
        exportType="delta",
        outputFilename=f"delta_{x_consumer_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    )

@router.get("/exports/watermark", response_model=WatermarkResponse)
async def get_watermark(
    x_consumer_id: str = Header(..., alias="X-Consumer-ID")
):
    """Get watermark for a consumer"""
    pool = None
    try:
        pool = await get_pool()
        service = WatermarkService(pool)
        last_exported_at = await service.get_watermark(x_consumer_id)
        
        if not last_exported_at:
            raise HTTPException(status_code=404, detail="Watermark not found for consumer")
            
        return WatermarkResponse(
            consumerId=x_consumer_id,
            lastExportedAt=last_exported_at
        )
    finally:
        if pool:
            await pool.close()

@router.get("/exports/job/{job_id}")
async def get_job_status(job_id: str):
    """Get job status"""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return job.to_dict()
