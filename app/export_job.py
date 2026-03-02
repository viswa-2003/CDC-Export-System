from datetime import datetime
import uuid
import asyncio
from typing import Optional, Dict, Any
from app.utils.logger import get_logger
from app.services.export_service import ExportService
from app.services.watermark_service import WatermarkService
from app.database import get_pool
import traceback

logger = get_logger(__name__)

class ExportJob:
    def __init__(self, consumer_id: str, export_type: str):
        self.job_id = str(uuid.uuid4())
        self.consumer_id = consumer_id
        self.export_type = export_type
        self.status = "started"
        self.rows_exported = 0
        self.error = None
        self.output_file = None
        self.start_time = None
        self.end_time = None
        
    async def run(self):
        """Run the export job"""
        self.start_time = datetime.utcnow()
        pool = None
        
        # Log job started
        extra = {
            'jobId': self.job_id,
            'consumerId': self.consumer_id,
            'exportType': self.export_type
        }
        logger.info(f"Export job started", extra=extra)
        
        try:
            # Get database pool
            pool = await get_pool()
            
            # Initialize services
            export_service = ExportService(pool)
            watermark_service = WatermarkService(pool)
            
            # Get last watermark
            last_watermark = await watermark_service.get_watermark(self.consumer_id)
            
            # Execute export based on type
            if self.export_type == "full":
                filename = f"full_{self.consumer_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
                self.output_file, self.rows_exported = await export_service.full_export(
                    self.consumer_id, filename
                )
            elif self.export_type == "incremental":
                filename = f"incremental_{self.consumer_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
                self.output_file, self.rows_exported = await export_service.incremental_export(
                    self.consumer_id, filename, last_watermark
                )
            elif self.export_type == "delta":
                filename = f"delta_{self.consumer_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
                self.output_file, self.rows_exported = await export_service.delta_export(
                    self.consumer_id, filename, last_watermark
                )
                
            # Update watermark if rows were exported
            if self.rows_exported > 0 and self.export_type != "full":
                await watermark_service.update_watermark(
                    self.consumer_id, 
                    datetime.utcnow()
                )
            elif self.export_type == "full":
                # For full export, update watermark to current time
                await watermark_service.update_watermark(
                    self.consumer_id,
                    datetime.utcnow()
                )
                
            self.status = "completed"
            self.end_time = datetime.utcnow()
            duration = (self.end_time - self.start_time).total_seconds()
            
            # Log job completed
            extra.update({
                'rowsExported': self.rows_exported,
                'duration': duration
            })
            logger.info(f"Export job completed", extra=extra)
            
        except Exception as e:
            self.status = "failed"
            self.error = str(e)
            self.end_time = datetime.utcnow()
            
            # Log job failed with traceback
            extra.update({'error': self.error, 'traceback': traceback.format_exc()})
            logger.error(f"Export job failed", extra=extra)
            
        finally:
            if pool:
                await pool.close()
                
    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary"""
        return {
            "jobId": self.job_id,
            "consumerId": self.consumer_id,
            "exportType": self.export_type,
            "status": self.status,
            "rowsExported": self.rows_exported,
            "error": self.error,
            "outputFile": self.output_file,
            "startTime": self.start_time.isoformat() if self.start_time else None,
            "endTime": self.end_time.isoformat() if self.end_time else None
        }

# Job storage
jobs: Dict[str, ExportJob] = {}

async def start_export_job(consumer_id: str, export_type: str) -> str:
    """Start an export job and return job ID"""
    job = ExportJob(consumer_id, export_type)
    jobs[job.job_id] = job
    
    # Run job in background
    asyncio.create_task(job.run())
    
    return job.job_id

def get_job(job_id: str) -> Optional[ExportJob]:
    """Get job by ID"""
    return jobs.get(job_id)
