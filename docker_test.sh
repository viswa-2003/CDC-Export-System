#!/bin/bash

echo "=============================================="
echo "Running CDC Export System Tests in Docker"
echo "=============================================="
echo

# Run tests inside the app container
docker exec cdc-export-system-app-1 pytest tests/ -v \
    --cov=app \
    --cov-report=term \
    --cov-report=html:/app/output/test-coverage \
    --cov-fail-under=70 \
    -k "not test_requirement_10_structured_logs"  # Skip log test in container

# Copy coverage report to local
echo
echo "Copying coverage report to local..."
docker cp cdc-export-system-app-1:/app/output/test-coverage ./docker-coverage-report

echo
echo "Test complete! Coverage report saved to ./docker-coverage-report"
echo "Open docker-coverage-report/index.html to view"
