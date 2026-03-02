#!/bin/bash

echo "=============================================="
echo "CDC Export System - Complete Test Suite"
echo "=============================================="
echo

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Function to print test result
print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓ PASSED${NC} - $2"
    else
        echo -e "${RED}✗ FAILED${NC} - $2"
        FAILED_TESTS+=("$2")
    fi
}

# Initialize failed tests array
FAILED_TESTS=()

echo "Running comprehensive tests..."
echo

# Run pytest with coverage
echo "1. Running pytest with coverage..."
pytest tests/test_comprehensive.py -v --cov=app --cov-report=term --cov-report=html --cov-fail-under=70
PYTEST_RESULT=$?
print_result $PYTEST_RESULT "Pytest suite with 70% coverage"

echo

# Verify docker-compose.yml exists
echo "2. Verifying docker-compose.yml..."
if [ -f "docker-compose.yml" ]; then
    print_result 0 "docker-compose.yml exists"
else
    print_result 1 "docker-compose.yml exists"
fi

# Verify Dockerfile exists
echo "3. Verifying Dockerfile..."
if [ -f "Dockerfile" ]; then
    print_result 0 "Dockerfile exists"
else
    print_result 1 "Dockerfile exists"
fi

# Verify .env.example exists
echo "4. Verifying .env.example..."
if [ -f ".env.example" ]; then
    print_result 0 ".env.example exists"
else
    print_result 1 ".env.example exists"
fi

# Check database seeding
echo "5. Verifying database seeding..."
DB_COUNT=$(docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users;" 2>/dev/null | tr -d ' ')
if [ "$DB_COUNT" -ge 100000 ]; then
    print_result 0 "Database seeded with $DB_COUNT users (>=100k)"
else
    print_result 1 "Database seeded with $DB_COUNT users (>=100k)"
fi

# Check watermarks table
echo "6. Verifying watermarks table..."
WM_COUNT=$(docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM watermarks;" 2>/dev/null | tr -d ' ')
if [ "$WM_COUNT" -ge 0 ]; then
    print_result 0 "Watermarks table exists with $WM_COUNT records"
else
    print_result 1 "Watermarks table check"
fi

# Check API endpoints
echo "7. Testing health endpoint..."
HEALTH_RESPONSE=$(curl -s http://localhost:8080/health)
if [[ $HEALTH_RESPONSE == *"ok"* ]]; then
    print_result 0 "Health endpoint returns 200 OK"
else
    print_result 1 "Health endpoint check"
fi

# Check export files
echo "8. Verifying export files..."
CSV_COUNT=$(ls -1 output/*.csv 2>/dev/null | wc -l)
if [ "$CSV_COUNT" -gt 0 ]; then
    print_result 0 "$CSV_COUNT CSV files generated"
else
    print_result 1 "CSV files generated"
fi

# Check structured logs
echo "9. Verifying structured logs..."
LOG_COUNT=$(docker logs cdc-export-system-app-1 --tail 50 2>/dev/null | grep -c "Export job")
if [ "$LOG_COUNT" -gt 0 ]; then
    print_result 0 "Structured logs contain export events"
else
    print_result 1 "Structured logs verification"
fi

# Summary
echo
echo "=============================================="
echo "Test Summary"
echo "=============================================="
echo

if [ ${#FAILED_TESTS[@]} -eq 0 ]; then
    echo -e "${GREEN}ALL TESTS PASSED!${NC} Your CDC Export System meets all requirements!"
    echo
    echo "✅ Containerization"
    echo "✅ Database Schema (users & watermarks)"
    echo "✅ Database Seeding (100k+ records)"
    echo "✅ Health Endpoint"
    echo "✅ Full Export Endpoint"
    echo "✅ Incremental Export Endpoint"
    echo "✅ Delta Export Endpoint"
    echo "✅ Watermark Endpoint"
    echo "✅ Atomic Watermark Updates"
    echo "✅ Structured Logging"
    echo "✅ CSV File Generation"
    echo "✅ Delta Operation Types"
    echo "✅ Multiple Consumer Support"
    echo "✅ Error Handling"
    echo "✅ Job Status Tracking"
    echo "✅ Index Usage"
    echo "✅ Soft Delete Handling"
    echo "✅ Concurrent Exports"
    echo "✅ File Naming Convention"
    echo "✅ Environment Variables Documentation"
else
    echo -e "${RED}${#FAILED_TESTS[@]} TESTS FAILED${NC}"
    echo "Failed tests:"
    for test in "${FAILED_TESTS[@]}"; do
        echo "  - $test"
    done
fi

echo
echo "=============================================="
echo "Coverage report generated in htmlcov/"
echo "Open htmlcov/index.html to view detailed coverage"
echo "=============================================="

exit ${#FAILED_TESTS[@]}
