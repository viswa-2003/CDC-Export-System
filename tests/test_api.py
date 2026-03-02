import pytest
from fastapi.testclient import TestClient
from datetime import datetime
import os
import time

def test_health_check(client: TestClient):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "timestamp" in data

def test_full_export(client: TestClient, test_consumer_id: str):
    """Test full export endpoint"""
    response = client.post(
        "/exports/full",
        headers={"X-Consumer-ID": test_consumer_id}
    )
    assert response.status_code == 202
    data = response.json()
    assert data["jobId"] is not None
    assert data["status"] == "started"
    assert data["exportType"] == "full"
    assert data["outputFilename"].startswith(f"full_{test_consumer_id}")

def test_incremental_export(client: TestClient, test_consumer_id: str):
    """Test incremental export endpoint"""
    # First do full export to set watermark
    client.post("/exports/full", headers={"X-Consumer-ID": test_consumer_id})
    time.sleep(2)  # Wait for job to complete
    
    # Then test incremental
    response = client.post(
        "/exports/incremental",
        headers={"X-Consumer-ID": test_consumer_id}
    )
    assert response.status_code == 202
    data = response.json()
    assert data["exportType"] == "incremental"

def test_delta_export(client: TestClient, test_consumer_id: str):
    """Test delta export endpoint"""
    # First do full export to set watermark
    client.post("/exports/full", headers={"X-Consumer-ID": test_consumer_id})
    time.sleep(2)  # Wait for job to complete
    
    # Then test delta
    response = client.post(
        "/exports/delta",
        headers={"X-Consumer-ID": test_consumer_id}
    )
    assert response.status_code == 202
    data = response.json()
    assert data["exportType"] == "delta"

def test_watermark_endpoint(client: TestClient, test_consumer_id: str):
    """Test watermark endpoint"""
    # Should return 404 for new consumer
    response = client.get(
        "/exports/watermark",
        headers={"X-Consumer-ID": test_consumer_id}
    )
    assert response.status_code == 404
    
    # Do export to create watermark
    client.post("/exports/full", headers={"X-Consumer-ID": test_consumer_id})
    time.sleep(2)  # Wait for job to complete
    
    # Should now return watermark
    response = client.get(
        "/exports/watermark",
        headers={"X-Consumer-ID": test_consumer_id}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["consumerId"] == test_consumer_id
    assert data["lastExportedAt"] is not None

def test_job_status(client: TestClient, test_consumer_id: str):
    """Test job status endpoint"""
    # Start export
    response = client.post(
        "/exports/full",
        headers={"X-Consumer-ID": test_consumer_id}
    )
    data = response.json()
    job_id = data["jobId"]
    
    # Check job status
    time.sleep(1)
    response = client.get(f"/exports/job/{job_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["jobId"] == job_id
    assert data["consumerId"] == test_consumer_id
    assert data["exportType"] == "full"
    assert data["status"] in ["started", "completed", "failed"]

def test_missing_consumer_header(client: TestClient):
    """Test endpoints without consumer header"""
    endpoints = [
        "/exports/full",
        "/exports/incremental",
        "/exports/delta",
        "/exports/watermark"
    ]
    
    for endpoint in endpoints:
        response = client.post(endpoint) if "watermark" not in endpoint else client.get(endpoint)
        assert response.status_code == 422  # Unprocessable Entity (missing header)
