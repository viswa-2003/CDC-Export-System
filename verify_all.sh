#!/bin/bash

echo "=================================================="
echo "CDC Export System - Complete Verification"
echo "=================================================="
echo

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Test 1: Health Check
echo -n "1. Health Check: "
HEALTH=$(curl -s http://localhost:8080/health)
if [[ $HEALTH == *"ok"* ]]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Test 2: Full Export
echo -n "2. Full Export: "
FULL=$(curl -s -X POST http://localhost:8080/exports/full -H "X-Consumer-ID: verify-consumer" -H "Content-Type: application/json")
if [[ $FULL == *"jobId"* ]]; then
    echo -e "${GREEN}✓${NC}"
    JOB_ID=$(echo $FULL | grep -o '"jobId":"[^"]*' | cut -d'"' -f4)
else
    echo -e "${RED}✗${NC}"
fi

# Test 3: Job Status
echo -n "3. Job Status: "
sleep 3
JOB=$(curl -s http://localhost:8080/exports/job/$JOB_ID)
if [[ $JOB == *"completed"* ]] || [[ $JOB == *"started"* ]]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Test 4: Watermark
echo -n "4. Watermark Creation: "
sleep 2
WM=$(curl -s -H "X-Consumer-ID: verify-consumer" http://localhost:8080/exports/watermark)
if [[ $WM == *"lastExportedAt"* ]]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${YELLOW}⚠ (still processing)${NC}"
fi

# Test 5: CSV Files
echo -n "5. CSV Files Generated: "
CSV_COUNT=$(ls -1 output/*.csv 2>/dev/null | wc -l)
if [ "$CSV_COUNT" -gt 0 ]; then
    echo -e "${GREEN}✓ ($CSV_COUNT files)${NC}"
    
    # Show file sizes
    echo -e "\n   Generated files:"
    ls -lh output/*.csv | sed 's/^/   /'
else
    echo -e "${RED}✗ (no files)${NC}"
fi

# Test 6: Incremental Export
echo -n "6. Incremental Export: "
INC=$(curl -s -X POST http://localhost:8080/exports/incremental -H "X-Consumer-ID: verify-consumer" -H "Content-Type: application/json")
if [[ $INC == *"jobId"* ]]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Test 7: Delta Export
echo -n "7. Delta Export: "
DELTA=$(curl -s -X POST http://localhost:8080/exports/delta -H "X-Consumer-ID: verify-consumer" -H "Content-Type: application/json")
if [[ $DELTA == *"jobId"* ]]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

# Test 8: Database Records
echo -n "8. Database Records (100k+): "
USER_COUNT=$(docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users;" 2>/dev/null | tr -d ' ')
if [ "$USER_COUNT" -ge 100000 ]; then
    echo -e "${GREEN}✓ ($USER_COUNT users)${NC}"
else
    echo -e "${RED}✗ (only $USER_COUNT users)${NC}"
fi

# Test 9: Soft Deletes
echo -n "9. Soft Deletes (1%+): "
DELETED_COUNT=$(docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users WHERE is_deleted = true;" 2>/dev/null | tr -d ' ')
if [ "$DELETED_COUNT" -ge 1000 ]; then
    echo -e "${GREEN}✓ ($DELETED_COUNT deleted)${NC}"
else
    echo -e "${YELLOW}⚠ ($DELETED_COUNT deleted)${NC}"
fi

# Test 10: Logs
echo -n "10. Structured Logs: "
LOG_CHECK=$(docker logs cdc-export-system-app-1 --tail 20 2>/dev/null | grep -c "Export job")
if [ "$LOG_CHECK" -gt 0 ]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗${NC}"
fi

echo
echo "=================================================="
echo "Verification Complete"
echo "=================================================="
