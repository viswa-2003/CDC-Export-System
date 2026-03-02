Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "CDC Export System - Working Verification" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host ""

 = 0
 = 0

# Test 1: Health
++
try {
     = Invoke-WebRequest -Uri "http://localhost:8080/health" -Method Get -UseBasicParsing
     = .Content | ConvertFrom-Json
    if (.status -eq "ok") {
        Write-Host "✓ Health Check: PASSED" -ForegroundColor Green
        ++
    } else {
        Write-Host "✗ Health Check: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "✗ Health Check: ERROR - " -ForegroundColor Red
}

# Test 2: Full Export
++
try {
     = @{
        "X-Consumer-ID" = "test-ps"
        "Content-Type" = "application/json"
    }
     = Invoke-WebRequest -Uri "http://localhost:8080/exports/full" -Method Post -Headers  -UseBasicParsing
     = .Content | ConvertFrom-Json
    if (.jobId) {
        Write-Host "✓ Full Export: PASSED (Job ID: )" -ForegroundColor Green
        ++
         = .jobId
    } else {
        Write-Host "✗ Full Export: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "✗ Full Export: ERROR - " -ForegroundColor Red
}

# Test 3: Incremental Export
++
try {
     = @{
        "X-Consumer-ID" = "test-ps"
        "Content-Type" = "application/json"
    }
     = Invoke-WebRequest -Uri "http://localhost:8080/exports/incremental" -Method Post -Headers  -UseBasicParsing
     = .Content | ConvertFrom-Json
    if (.jobId) {
        Write-Host "✓ Incremental Export: PASSED" -ForegroundColor Green
        ++
    } else {
        Write-Host "✗ Incremental Export: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "✗ Incremental Export: ERROR - " -ForegroundColor Red
}

# Test 4: Delta Export
++
try {
     = @{
        "X-Consumer-ID" = "test-ps"
        "Content-Type" = "application/json"
    }
     = Invoke-WebRequest -Uri "http://localhost:8080/exports/delta" -Method Post -Headers  -UseBasicParsing
     = .Content | ConvertFrom-Json
    if (.jobId) {
        Write-Host "✓ Delta Export: PASSED" -ForegroundColor Green
        ++
    } else {
        Write-Host "✗ Delta Export: FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host "✗ Delta Export: ERROR - " -ForegroundColor Red
}

# Test 5: Watermark (should be 404 for new consumer)
++
try {
     = @{
        "X-Consumer-ID" = "test-ps"
    }
     = Invoke-WebRequest -Uri "http://localhost:8080/exports/watermark" -Method Get -Headers  -UseBasicParsing
    # If we get here, it's 200 which means watermark exists - that's fine too
    Write-Host "✓ Watermark: PASSED (exists)" -ForegroundColor Green
    ++
} catch {
    if (.Exception.Response.StatusCode -eq 404) {
        Write-Host "✓ Watermark: PASSED (404 expected for new consumer)" -ForegroundColor Green
        ++
    } else {
        Write-Host "✗ Watermark: FAILED - " -ForegroundColor Red
    }
}

# Test 6: Check CSV Files
++
 = Get-ChildItem -Path "output" -Filter "*.csv" -ErrorAction SilentlyContinue
if (.Count -gt 0) {
    Write-Host "✓ CSV Files: PASSED (0 files found)" -ForegroundColor Green
    ++
    Write-Host "  Recent files:" -ForegroundColor Gray
     | Sort-Object LastWriteTime -Descending | Select-Object -First 3 | ForEach-Object {
        Write-Host "     (0 bytes)" -ForegroundColor Gray
    }
} else {
    Write-Host "✗ CSV Files: FAILED (no CSV files found)" -ForegroundColor Red
}

# Test 7: Database Records
++
try {
     = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users;" 2>
     = .Trim()
    if ( -ge 100000) {
        Write-Host "✓ Database: PASSED ( users)" -ForegroundColor Green
        ++
    } else {
        Write-Host "✗ Database: FAILED (only  users)" -ForegroundColor Red
    }
} catch {
    Write-Host "✗ Database: ERROR - " -ForegroundColor Red
}

# Test 8: Soft Deletes
++
try {
     = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users WHERE is_deleted = true;" 2>
     = .Trim()
    if ( -ge 1000) {
        Write-Host "✓ Soft Deletes: PASSED ( deleted)" -ForegroundColor Green
        ++
    } else {
        Write-Host "✗ Soft Deletes: FAILED (only  deleted)" -ForegroundColor Red
    }
} catch {
    Write-Host "✗ Soft Deletes: ERROR - " -ForegroundColor Red
}

# Summary
Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "SUMMARY: / tests passed" -ForegroundColor Yellow
if ( -eq ) {
    Write-Host "✓ ALL TESTS PASSED! System is ready for submission." -ForegroundColor Green
} else {
    Write-Host "✗ Some tests failed (0 failures)." -ForegroundColor Red
}
Write-Host "==============================================" -ForegroundColor Cyan
