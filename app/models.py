from sqlalchemy import Column, BigInteger, String, Boolean, DateTime, Integer, Index
from sqlalchemy.sql import func
from app.database import Base
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

# SQLAlchemy Models
class User(Base):
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    is_deleted = Column(Boolean, nullable=False, default=False)

class Watermark(Base):
    __tablename__ = "watermarks"
    
    id = Column(Integer, primary_key=True, index=True)
    consumer_id = Column(String(255), nullable=False, unique=True)
    last_exported_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

# Pydantic Models for API
class HealthResponse(BaseModel):
    status: str
    timestamp: datetime

class ExportResponse(BaseModel):
    jobId: str
    status: str
    exportType: str
    outputFilename: str

class WatermarkResponse(BaseModel):
    consumerId: str
    lastExportedAt: Optional[datetime] = None

class JobStatus(BaseModel):
    jobId: str
    consumerId: str
    exportType: str
    status: str
    rowsExported: Optional[int] = None
    error: Optional[str] = None
    outputFile: Optional[str] = None
