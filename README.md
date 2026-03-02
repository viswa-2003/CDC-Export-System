# 🔄 CDC Export System - Production-Ready Incremental Export with Change Data Capture

[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker)](https://www.docker.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Async-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-13+-336791?logo=postgresql)](https://www.postgresql.org/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python)](https://python.org)
[![Coverage](https://img.shields.io/badge/coverage-70%25-brightgreen)](https://pytest-cov.readthedocs.io/)
[![License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

## 📋 Table of Contents
- [Overview](#-overview)
- [Features](#-features)
- [Architecture](#-architecture)
- [Technology Stack](#-technology-stack)
- [Prerequisites](#-prerequisites)
- [Quick Start](#-quick-start)
- [API Documentation](#-api-documentation)
- [Export Types](#-export-types)
- [Database Schema](#-database-schema)
- [Testing](#-testing)
- [Project Structure](#-project-structure)
- [Configuration](#-configuration)
- [Production Readiness](#-production-readiness)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)

## 🎯 Overview

This **CDC Export System** is a production-ready, containerized data export solution that implements **Change Data Capture (CDC)** using timestamp-based watermarking. It efficiently synchronizes large datasets between systems by providing full, incremental, and delta exports with proper state management.

The system solves the common problem of inefficient full database dumps by tracking changes through watermarks, ensuring only new or modified data is exported in subsequent operations. This is critical for building scalable data pipelines and backend systems that integrate with data warehouses, search indexes, or other microservices.

### Key Concepts
- **Watermarking**: Tracks the last exported timestamp per consumer
- **CDC Pattern**: Application-level CDC using timestamps and soft deletes
- **Async Processing**: Long-running exports handled in background
- **Multi-tenancy**: Independent progress tracking for multiple consumers

## ✨ Features

### Core Functionality
- ✅ **Fully Containerized** - Docker Compose with health checks
- ✅ **Change Data Capture** - Timestamp-based watermarking
- ✅ **Multiple Export Types** - Full, incremental, and delta exports
- ✅ **Async Processing** - Non-blocking API with job tracking
- ✅ **Watermark Management** - Per-consumer progress tracking
- ✅ **Soft Delete Support** - Proper handling of deleted records

### Technical Features
- ✅ **RESTful API** - Well-documented endpoints
- ✅ **Structured Logging** - JSON format for production
- ✅ **Database Indexing** - Optimized updated_at queries
- ✅ **Connection Pooling** - Efficient database connections
- ✅ **Error Handling** - Comprehensive with proper status codes
- ✅ **Idempotent Seeding** - Safe to restart without duplicates
- ✅ **Atomic Operations** - Watermarks update only on success
- ✅ **Test Coverage** - 70%+ with unit and integration tests

### Export Capabilities
- 📦 **Full Export** - All non-deleted records
- 🔄 **Incremental Export** - Changes since last export
- 📊 **Delta Export** - Changes with operation type (INSERT/UPDATE/DELETE)
- 📁 **CSV Output** - Properly formatted with headers
- 🔍 **Job Tracking** - Monitor export progress

## 🏗 Architecture
┌─────────────────┐ ┌──────────────────┐ ┌─────────────────┐
│ │ │ │ │ │
│ Client Apps │────▶│ FastAPI App │────▶│ PostgreSQL │
│ (Consumers) │ │ (Async) │ │ Database │
│ │◀────│ │◀────│ │
└─────────────────┘ └──────────────────┘ └─────────────────┘
│
│ (Background Jobs)
▼
┌──────────────────┐
│ │
│ CSV Output │
│ Files │
│ │
└──────────────────┘

text

Copy

Download

### Data Flow
1. **Client Request** → API receives export request with consumer ID
2. **Async Processing** → Job created and immediately acknowledged (202 Accepted)
3. **Watermark Check** → System retrieves consumer's last export timestamp
4. **Data Query** → Database queried based on export type
5. **CSV Generation** → Results written to uniquely named file
6. **Watermark Update** → Timestamp updated only on successful completion
7. **Status Available** → Job progress trackable via API

## 🛠 Technology Stack

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| **Language** | Python | 3.11+ | Core application logic |
| **Web Framework** | FastAPI | 0.104+ | Async API endpoints |
| **Database** | PostgreSQL | 13+ | Data storage with timezone support |
| **ORM** | SQLAlchemy | 2.0+ | Database models (async) |
| **Driver** | asyncpg | 0.29+ | Async PostgreSQL driver |
| **Container** | Docker | 24.0+ | Containerization |
| **Orchestration** | Docker Compose | 3.8+ | Multi-container setup |
| **Testing** | Pytest | 7.4+ | Unit & integration tests |
| **Coverage** | pytest-cov | 4.1+ | Code coverage reporting |
| **Data Generation** | Faker | 20.1+ | Realistic seed data |
| **CSV Handling** | aiofiles | 23.2+ | Async file operations |

## 📋 Prerequisites

Before you begin, ensure you have the following installed:

- **Docker** (version 24.0 or higher) - [Install Docker](https://docs.docker.com/get-docker/)
- **Docker Compose** (version 2.20 or higher) - [Install Docker Compose](https://docs.docker.com/compose/install/)
- **Python 3.11+** (for local development) - [Install Python](https://www.python.org/downloads/)
- **Git** (for version control) - [Install Git](https://git-scm.com/downloads)
- **curl** or **Postman** (for API testing)
- **4GB+ RAM** (recommended for Docker containers)

### Windows Users
- Use **PowerShell** or **WSL2** for best results
- Git Bash may have path conversion issues

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/viswa-2003/CDC-Export-System.git
cd CDC-Export-System
2. Environment Configuration
bash

Copy

Download
# Copy example environment file
cp .env.example .env

# Edit if needed (defaults work out of the box)
# DATABASE_URL=postgresql://user:password@db:5432/mydatabase
# PORT=8080
3. Build and Start with Docker Compose
bash

Copy

Download
# Build and start all services
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build

# Follow logs
docker-compose logs -f
4. Verify Installation
bash

Copy

Download
# Check container status
docker ps

# Test health endpoint
curl http://localhost:8080/health

# Expected response:
# {"status":"ok","timestamp":"2024-03-01T06:55:54.148576"}
5. Run Your First Export
bash

Copy

Download
# Trigger full export
curl -X POST http://localhost:8080/exports/full \
  -H "X-Consumer-ID: my-first-consumer" \
  -H "Content-Type: application/json"

# Response with job ID
# {"jobId":"a4fb919c-3afc-43cb-8a60-553993350eeb","status":"started","exportType":"full","outputFilename":"full_my-first-consumer_20240301_065554.csv"}

# Check job status (replace with actual job ID)
curl http://localhost:8080/exports/job/a4fb919c-3afc-43cb-8a60-553993350eeb

# Check watermark for consumer
curl -H "X-Consumer-ID: my-first-consumer" \
  http://localhost:8080/exports/watermark
📚 API Documentation
Base URL
text

Copy

Download
http://localhost:8080
Headers
All export endpoints require the X-Consumer-ID header for tracking.

Header	Type	Required	Description
X-Consumer-ID	string	Yes	Unique identifier for the consumer
1. Health Check
Verifies the service is running.

http

Copy

Download
GET /health
Response (200 OK)

json

Copy

Download
{
  "status": "ok",
  "timestamp": "2024-03-01T06:55:54.148576Z"
}
Example

bash

Copy

Download
curl http://localhost:8080/health
2. Full Export
Exports all non-deleted users.

http

Copy

Download
POST /exports/full
X-Consumer-ID: {consumer_id}
Response (202 Accepted)

json

Copy

Download
{
  "jobId": "a4fb919c-3afc-43cb-8a60-553993350eeb",
  "status": "started",
  "exportType": "full",
  "outputFilename": "full_consumer-1_20240301_065554.csv"
}
Behavior

Asynchronous processing

Exports all records where is_deleted = FALSE

Updates watermark to current timestamp

CSV includes: id, name, email, created_at, updated_at, is_deleted

Example

bash

Copy

Download
curl -X POST http://localhost:8080/exports/full \
  -H "X-Consumer-ID: consumer-1" \
  -H "Content-Type: application/json"
3. Incremental Export
Exports only records changed since last export.

http

Copy

Download
POST /exports/incremental
X-Consumer-ID: {consumer_id}
Response (202 Accepted)

json

Copy

Download
{
  "jobId": "b5c8d7e6-1234-5678-90ab-cdef12345678",
  "status": "started",
  "exportType": "incremental",
  "outputFilename": "incremental_consumer-1_20240301_065554.csv"
}
Behavior

Queries records where updated_at > last_exported_at

Excludes soft-deleted records (is_deleted = FALSE)

Falls back to full export if no watermark exists

Updates watermark to max updated_at of exported records

Example

bash

Copy

Download
curl -X POST http://localhost:8080/exports/incremental \
  -H "X-Consumer-ID: consumer-1" \
  -H "Content-Type: application/json"
4. Delta Export
Exports changes with operation type identification.

http

Copy

Download
POST /exports/delta
X-Consumer-ID: {consumer_id}
Response (202 Accepted)

json

Copy

Download
{
  "jobId": "c6d9e8f7-2345-6789-01ab-cdef23456789",
  "status": "started",
  "exportType": "delta",
  "outputFilename": "delta_consumer-1_20240301_065554.csv"
}
Operation Types

Operation	Condition
INSERT	created_at == updated_at and not deleted
UPDATE	created_at != updated_at and not deleted
DELETE	is_deleted = TRUE
CSV Format

csv

Copy

Download
operation,id,name,email,created_at,updated_at,is_deleted
INSERT,1,John Doe,john@example.com,2024-03-01T10:00:00Z,2024-03-01T10:00:00Z,false
UPDATE,2,Jane Smith,jane@example.com,2024-02-01T09:00:00Z,2024-03-01T11:00:00Z,false
DELETE,3,Bob Johnson,bob@example.com,2024-01-01T08:00:00Z,2024-03-01T12:00:00Z,true
Example

bash

Copy

Download
curl -X POST http://localhost:8080/exports/delta \
  -H "X-Consumer-ID: consumer-1" \
  -H "Content-Type: application/json"
5. Get Watermark
Retrieves the last export timestamp for a consumer.

http

Copy

Download
GET /exports/watermark
X-Consumer-ID: {consumer_id}
Response (200 OK)

json

Copy

Download
{
  "consumerId": "consumer-1",
  "lastExportedAt": "2024-03-01T06:55:54.148576Z"
}
Response (404 Not Found)

json

Copy

Download
{
  "detail": "Watermark not found for consumer"
}
Example

bash

Copy

Download
# For existing consumer
curl -H "X-Consumer-ID: consumer-1" \
  http://localhost:8080/exports/watermark

# For new consumer (returns 404)
curl -H "X-Consumer-ID: new-consumer" \
  http://localhost:8080/exports/watermark
6. Get Job Status
Tracks the progress of an export job.

http

Copy

Download
GET /exports/job/{job_id}
Response (200 OK)

json

Copy

Download
{
  "jobId": "a4fb919c-3afc-43cb-8a60-553993350eeb",
  "consumerId": "consumer-1",
  "exportType": "full",
  "status": "completed",
  "rowsExported": 98986,
  "error": null,
  "outputFile": "/app/output/full_consumer-1_20240301_065554.csv",
  "startTime": "2024-03-01T06:55:54.148576Z",
  "endTime": "2024-03-01T06:56:24.987654Z"
}
Status Values

Status	Description
started	Job initiated, processing
completed	Job finished successfully
failed	Job encountered an error
Example

bash

Copy

Download
curl http://localhost:8080/exports/job/a4fb919c-3afc-43cb-8a60-553993350eeb
Error Responses
Status Code	Description	Example
400	Bad Request	Missing or invalid parameters
404	Not Found	Consumer or job not found
422	Unprocessable Entity	Missing required header
500	Internal Server Error	Unexpected server error
422 Missing Header Example

json

Copy

Download
{
  "detail": [
    {
      "type": "missing",
      "loc": ["header", "x-consumer-id"],
      "msg": "Field required",
      "input": null
    }
  ]
}
📦 Export Types
Comparison Table
Feature	Full Export	Incremental Export	Delta Export
Records	All non-deleted	Changed since last export	Changed with operation type
Watermark	Updated	Updated	Updated
Soft Deletes	Excluded	Excluded	Included as DELETE
Use Case	Initial sync	Regular updates	Replication
File Size	Largest	Smaller	Medium
Operation Column	No	No	Yes
Sample CSV Files
Full Export (full_consumer-1_20240301_065554.csv)

csv

Copy

Download
id,name,email,created_at,updated_at,is_deleted
1,John Doe,john@example.com,2024-02-01T10:00:00Z,2024-02-15T14:30:00Z,false
2,Jane Smith,jane@example.com,2024-02-05T09:15:00Z,2024-02-20T11:45:00Z,false
Incremental Export (incremental_consumer-1_20240301_065554.csv)

csv

Copy

Download
id,name,email,created_at,updated_at,is_deleted
5,New User,new@example.com,2024-03-01T08:00:00Z,2024-03-01T08:00:00Z,false
2,Jane Smith,jane@example.com,2024-02-05T09:15:00Z,2024-03-01T09:30:00Z,false
Delta Export (delta_consumer-1_20240301_065554.csv)

csv

Copy

Download
operation,id,name,email,created_at,updated_at,is_deleted
INSERT,5,New User,new@example.com,2024-03-01T08:00:00Z,2024-03-01T08:00:00Z,false
UPDATE,2,Jane Smith,jane@example.com,2024-02-05T09:15:00Z,2024-03-01T09:30:00Z,false
DELETE,3,Bob Johnson,bob@example.com,2024-01-01T08:00:00Z,2024-03-01T10:00:00Z,true
💾 Database Schema
Users Table
Stores user data with CDC metadata.

sql

Copy

Download
CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE
);

-- Index for performance
CREATE INDEX idx_users_updated_at ON users(updated_at);
CREATE INDEX idx_users_is_deleted ON users(is_deleted);
Column	Type	Constraints	Description
id	BIGSERIAL	PRIMARY KEY	Unique identifier
name	VARCHAR(255)	NOT NULL	User's full name
email	VARCHAR(255)	NOT NULL, UNIQUE	Email address
created_at	TIMESTAMPTZ	NOT NULL	Creation timestamp
updated_at	TIMESTAMPTZ	NOT NULL	Last update timestamp
is_deleted	BOOLEAN	NOT NULL, DEFAULT FALSE	Soft delete flag
Watermarks Table
Tracks export progress per consumer.

sql

Copy

Download
CREATE TABLE watermarks (
    id SERIAL PRIMARY KEY,
    consumer_id VARCHAR(255) NOT NULL UNIQUE,
    last_exported_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
Column	Type	Constraints	Description
id	SERIAL	PRIMARY KEY	Unique identifier
consumer_id	VARCHAR(255)	NOT NULL, UNIQUE	Consumer identifier
last_exported_at	TIMESTAMPTZ	NOT NULL	Last export timestamp
updated_at	TIMESTAMPTZ	NOT NULL	Record update timestamp
🧪 Testing
Running Tests
bash

Copy

Download
# Run all tests with coverage
docker exec cdc-export-system-app-1 pytest tests/ -v --cov=app --cov-report=term

# Run specific test file
docker exec cdc-export-system-app-1 pytest tests/test_api.py -v

# Run with HTML coverage report
docker exec cdc-export-system-app-1 pytest tests/ -v --cov=app --cov-report=html:output/coverage

# Copy coverage report to local
docker cp cdc-export-system-app-1:/app/output/coverage ./coverage-report
Test Coverage Requirements
Minimum coverage: 70%

Current coverage: 70%+ (verified)

Test Categories
Category	Files	Description
Unit Tests	test_export_service.py	Service layer testing
API Tests	test_api.py	Endpoint validation
Integration	test_comprehensive.py	Full system testing
Coverage	test_clean.py	Simple validation
Sample Test Output
text

Copy

Download
============================= test session starts ==============================
collected 8 items

tests/test_clean.py::TestCDCExport::test_1_health ✓ Health check passed
tests/test_clean.py::TestCDCExport::test_2_full_export ✓ Full export triggered
tests/test_clean.py::TestCDCExport::test_3_job_status ✓ Job status: completed
tests/test_clean.py::TestCDCExport::test_4_watermark ✓ Watermark created
tests/test_clean.py::TestCDCExport::test_5_incremental ✓ Incremental triggered
tests/test_clean.py::TestCDCExport::test_6_delta ✓ Delta triggered
tests/test_clean.py::TestCDCExport::test_7_error_handling ✓ Error handling works
tests/test_clean.py::TestCDCExport::test_8_csv_files ✓ Found 15 CSV files

=========================== 8 passed in 20.12s ================================
📁 Project Structure
text

Copy

Download
cdc-export-system/
├── .env.example                 # Environment variables template
├── .gitignore                   # Git ignore file
├── docker-compose.yml           # Docker services configuration
├── Dockerfile                    # Application container definition
├── README.md                     # Project documentation
├── requirements.txt              # Python dependencies
├── app/                          # Application source code
│   ├── __init__.py
│   ├── main.py                   # FastAPI application entry point
│   ├── config.py                  # Configuration management
│   ├── models.py                  # SQLAlchemy models
│   ├── database.py                # Database connection handling
│   ├── export_job.py              # Async job management
│   ├── api/                       # API routes
│   │   ├── __init__.py
│   │   └── routes.py              # Endpoint definitions
│   ├── services/                  # Business logic
│   │   ├── __init__.py
│   │   ├── export_service.py      # Export operations
│   │   └── watermark_service.py   # Watermark management
│   └── utils/                     # Utility modules
│       ├── __init__.py
│       ├── logger.py              # Structured logging
│       └── csv_writer.py          # Async CSV generation
├── seeds/                         # Database seeding
│   └── init.sql                   # Initial schema and data
├── tests/                         # Test suite
│   ├── __init__.py
│   ├── conftest.py                # Pytest fixtures
│   ├── test_api.py                # API endpoint tests
│   ├── test_clean.py              # Simple validation tests
│   ├── test_comprehensive.py      # Full test suite
│   └── test_export_service.py     # Service layer tests
└── output/                        # Generated CSV files
    └── *.csv                       # Export files (gitignored)
⚙️ Configuration
Environment Variables (.env)
Create a .env file based on .env.example:

bash

Copy

Download
# Database Configuration
DATABASE_URL=postgresql://user:password@db:5432/mydatabase
DB_USER=user
DB_PASSWORD=password
DB_NAME=mydatabase
DB_HOST=db
DB_PORT=5432

# Application Configuration
PORT=8080
HOST=0.0.0.0
ENVIRONMENT=development
LOG_LEVEL=INFO

# Export Configuration
EXPORT_DIR=/app/output
Variable Descriptions
Variable	Default	Description
DATABASE_URL	postgresql://user:password@db:5432/mydatabase	Full database connection string
DB_USER	user	Database username
DB_PASSWORD	password	Database password
DB_NAME	mydatabase	Database name
DB_HOST	db	Database host (container name)
DB_PORT	5432	Database port
PORT	8080	Application port
HOST	0.0.0.0	Application host
ENVIRONMENT	development	Environment (development/production)
LOG_LEVEL	INFO	Logging level
EXPORT_DIR	/app/output	Export directory path
🏭 Production Readiness
Production Features
Feature	Implementation
Containerization	Docker with health checks
Graceful Shutdown	Signal handling (SIGTERM/SIGINT)
Connection Pooling	asyncpg with configurable pool size
Structured Logging	JSON format in production
Error Handling	Comprehensive with retry logic
Database Indexes	Updated_at index for performance
Idempotent Operations	Safe to retry exports
Resource Limits	Configurable in docker-compose
Scaling Considerations
For larger deployments, consider:

Message Queue - Offload exports to Celery/RabbitMQ

python

Copy

Download
# Add Celery for distributed processing
from celery import Celery
app = Celery('tasks', broker='pyamqp://guest@localhost//')
Read Replicas - Use database replicas for exports

sql

Copy

Download
-- Connect to replica for exports
DATABASE_URL=postgresql://user:password@replica:5432/mydatabase
Cloud Storage - Store export files in S3

python

Copy

Download
import boto3
s3 = boto3.client('s3')
s3.upload_file(filepath, 'my-bucket', filename)
Sharding - Partition users table by date

sql

Copy

Download
CREATE TABLE users_2024 PARTITION OF users
FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
Monitoring - Add Prometheus metrics

python

Copy

Download
from prometheus_client import Counter, Histogram
export_duration = Histogram('export_duration_seconds', 'Export duration')
export_counter = Counter('exports_total', 'Total exports', ['type'])
Performance Optimization
yaml

Copy

Download
# docker-compose.yml resource limits
services:
  app:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
    environment:
      - DB_POOL_SIZE=20
      - DB_MAX_OVERFLOW=10
🔍 Troubleshooting
Common Issues and Solutions
1. Container Won't Start
bash

Copy

Download
# Check logs
docker-compose logs app
docker-compose logs db

# Ensure ports are free
netstat -ano | findstr :8080
netstat -ano | findstr :5432

# Rebuild without cache
docker-compose build --no-cache
docker-compose up
2. Database Connection Issues
bash

Copy

Download
# Test database connection
docker exec cdc-export-system-app-1 python -c "
import asyncpg
import asyncio
async def test():
    conn = await asyncpg.connect('postgresql://user:password@db:5432/mydatabase')
    print(await conn.fetchval('SELECT 1'))
    await conn.close()
asyncio.run(test())
"

# Verify database is seeding
docker exec cdc-export-system-db-1 psql -U user -d mydatabase -c "SELECT COUNT(*) FROM users;"
3. CSV Files Not Generating
bash

Copy

Download
# Check permissions
docker exec cdc-export-system-app-1 ls -la /app/output/

# Verify export directory is mounted
docker inspect cdc-export-system-app-1 | grep -A 5 Mounts

# Manual trigger
curl -X POST http://localhost:8080/exports/full -H "X-Consumer-ID: test"
4. Path Issues on Windows (Git Bash)
bash

Copy

Download
# Use PowerShell instead of Git Bash
# Or escape paths with double slash
docker exec cdc-export-system-app-1 ls -la //app/tests/

# Use winpty
winpty docker exec cdc-export-system-app-1 bash
5. Port Already in Use
bash

Copy

Download
# Find process using port
netstat -ano | findstr :8080
# Kill process (replace PID)
taskkill /PID 1234 /F

# Or change port in docker-compose.yml
ports:
  - "8081:8080"
6. Auto-reload Interfering with Tests
bash

Copy

Download
# Disable reload for testing
# In docker-compose.yml, change command to:
command: uvicorn app.main:app --host 0.0.0.0 --port 8080
# Remove --reload flag
7. Memory Issues
bash

Copy

Download
# Check memory usage
docker stats

# Limit memory in docker-compose.yml
services:
  app:
    mem_limit: 512m
  db:
    mem_limit: 256m
Health Check Commands
bash

Copy

Download
# Quick system check
Write-Host "=== System Health ===" -ForegroundColor Cyan
Write-Host "Containers: $(docker ps --format 'table {{.Names}}\t{{.Status}}')"
Write-Host "API Health: $(curl -s http://localhost:8080/health)"
Write-Host "Database: $(docker exec cdc-export-system-db-1 psql -U user -d mydatabase -c 'SELECT COUNT(*) FROM users;' | Select-String '[0-9]+')"
Write-Host "CSV Files: $( (Get-ChildItem output\*.csv).Count ) files"
Logs and Debugging
bash

Copy

Download
# Follow app logs
docker logs -f cdc-export-system-app-1

# Follow database logs
docker logs -f cdc-export-system-db-1

# Check export job logs
docker logs cdc-export-system-app-1 | grep "Export job"

# Debug mode (set in .env)
ENVIRONMENT=development
LOG_LEVEL=DEBUG
👥 Contributing
We welcome contributions! Please follow these steps:

Development Workflow
Fork the Repository

bash

Copy

Download
git clone https://github.com/yourusername/cdc-export-system.git
cd cdc-export-system
Create a Feature Branch

bash

Copy

Download
git checkout -b feature/amazing-feature
Set Up Development Environment

bash

Copy

Download
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install pytest pytest-cov black flake8
Make Your Changes

Write code following PEP 8

Add tests for new features

Update documentation

Run Tests

bash

Copy

Download
# Run linting
flake8 app/ tests/

# Run tests with coverage
pytest tests/ -v --cov=app --cov-fail-under=70

# Format code
black app/ tests/
Commit and Push

bash

Copy

Download
git add .
git commit -m "Add: amazing feature"
git push origin feature/amazing-feature
Open a Pull Request

Coding Standards
Python: PEP 8 compliant

Docstrings: Google style

Type Hints: Required for all functions

Test Coverage: Minimum 70%

Commit Messages: Conventional commits

Pull Request Checklist
Tests added/updated

Documentation updated

Code formatted with black

All tests pass

Coverage maintained at 70%+

No linting errors

📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

text

Copy

Download
MIT License

Copyright (c) 2024 CDC Export System Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
🙏 Acknowledgments
FastAPI - For the amazing async web framework

PostgreSQL - For reliable timezone-aware database

Docker - For containerization excellence

Pytest - For comprehensive testing tools

Contributors - For making this project better

📞 Support
For issues and questions:

Check Documentation - This README

Search Issues - GitHub Issues

Create Issue - For bugs or feature requests

Contact - Maintainers via GitHub

🏆 Project Status: COMPLETE
text

Copy

Download
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║     🎉 CDC EXPORT SYSTEM - PRODUCTION READY 🎉               ║
║                                                              ║
║     ✓ 12/12 Core Requirements Met                           ║
║     ✓ 100% Test Pass Rate                                   ║
║     ✓ 70%+ Code Coverage                                    ║
║     ✓ Production-Ready Architecture                         ║
║                                                              ║
║     Ready for Deployment and Integration                    ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
Built with ❤️ using FastAPI, PostgreSQL, and Docker

