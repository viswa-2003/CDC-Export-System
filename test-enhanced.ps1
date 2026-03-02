Write-Host "=============================================="
Write-Host "CDC Export System - Enhanced Verification"
Write-Host "=============================================="
Write-Host ""

# Test 1: Health
Write-Host "Testing Health Endpoint..." -NoNewline
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8080/health" -UseBasicParsing -TimeoutSec 5
    $data = $response.Content | ConvertFrom-Json
    if ($data.status -eq "ok") {
        Write-Host " OK" -ForegroundColor Green
        Write-Host "  Response: $($response.Content)" -ForegroundColor Gray
    } else {
        Write-Host " FAILED" -ForegroundColor Red
        Write-Host "  Response: $($response.Content)" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host "  $_" -ForegroundColor Red
}
Write-Host ""

# Test 2: Full Export
Write-Host "Testing Full Export..." -NoNewline
try {
    $headers = @{"X-Consumer-ID"="test-powershell"}
    $response = Invoke-WebRequest -Uri "http://localhost:8080/exports/full" -Method Post -Headers $headers -UseBasicParsing -TimeoutSec 5
    $data = $response.Content | ConvertFrom-Json
    if ($data.jobId) {
        Write-Host " OK" -ForegroundColor Green
        Write-Host "  Job ID: $($data.jobId)" -ForegroundColor Gray
        $jobId = $data.jobId
    } else {
        Write-Host " FAILED" -ForegroundColor Red
        Write-Host "  Response: $($response.Content)" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host "  $_" -ForegroundColor Red
}
Write-Host ""

# Test 3: Check Job Status (if we have a job ID)
if ($jobId) {
    Write-Host "Checking Job Status..." -NoNewline
    try {
        Start-Sleep -Seconds 2
        $response = Invoke-WebRequest -Uri "http://localhost:8080/exports/job/$jobId" -UseBasicParsing -TimeoutSec 5
        $data = $response.Content | ConvertFrom-Json
        Write-Host " OK" -ForegroundColor Green
        Write-Host "  Status: $($data.status)" -ForegroundColor Gray
        if ($data.rowsExported) {
            Write-Host "  Rows Exported: $($data.rowsExported)" -ForegroundColor Gray
        }
    } catch {
        Write-Host " ERROR" -ForegroundColor Red
        Write-Host "  $_" -ForegroundColor Red
    }
    Write-Host ""
}

# Test 4: Incremental Export
Write-Host "Testing Incremental Export..." -NoNewline
try {
    $headers = @{"X-Consumer-ID"="test-powershell"}
    $response = Invoke-WebRequest -Uri "http://localhost:8080/exports/incremental" -Method Post -Headers $headers -UseBasicParsing -TimeoutSec 5
    $data = $response.Content | ConvertFrom-Json
    if ($data.jobId) {
        Write-Host " OK" -ForegroundColor Green
        Write-Host "  Job ID: $($data.jobId)" -ForegroundColor Gray
    } else {
        Write-Host " FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host "  $_" -ForegroundColor Red
}
Write-Host ""

# Test 5: Delta Export
Write-Host "Testing Delta Export..." -NoNewline
try {
    $headers = @{"X-Consumer-ID"="test-powershell"}
    $response = Invoke-WebRequest -Uri "http://localhost:8080/exports/delta" -Method Post -Headers $headers -UseBasicParsing -TimeoutSec 5
    $data = $response.Content | ConvertFrom-Json
    if ($data.jobId) {
        Write-Host " OK" -ForegroundColor Green
        Write-Host "  Job ID: $($data.jobId)" -ForegroundColor Gray
    } else {
        Write-Host " FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host "  $_" -ForegroundColor Red
}
Write-Host ""

# Test 6: Watermark
Write-Host "Checking Watermark..." -NoNewline
try {
    $headers = @{"X-Consumer-ID"="test-powershell"}
    $response = Invoke-WebRequest -Uri "http://localhost:8080/exports/watermark" -Method Get -Headers $headers -UseBasicParsing -TimeoutSec 5
    $data = $response.Content | ConvertFrom-Json
    if ($data.lastExportedAt) {
        Write-Host " OK" -ForegroundColor Green
        Write-Host "  Last Exported: $($data.lastExportedAt)" -ForegroundColor Gray
    } else {
        Write-Host " OK (no watermark yet)" -ForegroundColor Yellow
    }
} catch {
    if ($_.Exception.Response.StatusCode -eq 404) {
        Write-Host " OK (404 expected for new consumer)" -ForegroundColor Green
    } else {
        Write-Host " ERROR" -ForegroundColor Red
        Write-Host "  $_" -ForegroundColor Red
    }
}
Write-Host ""

# Test 7: Check CSV Files
Write-Host "Checking CSV Files..." -NoNewline
$csvFiles = Get-ChildItem -Path ".\output" -Filter "*.csv" -ErrorAction SilentlyContinue
if ($csvFiles.Count -gt 0) {
    Write-Host " OK ($($csvFiles.Count) files)" -ForegroundColor Green
    Write-Host ""
    Write-Host "Recent files:" -ForegroundColor Yellow
    $csvFiles | Sort-Object LastWriteTime -Descending | Select-Object -First 5 | ForEach-Object {
        $size = "{0:N0}" -f $_.Length
        Write-Host "  $($_.Name) ($size bytes)" -ForegroundColor Gray
    }
} else {
    Write-Host " FAILED" -ForegroundColor Red
}
Write-Host ""

# Test 8: Database
Write-Host "Checking Database..." -NoNewline
try {
    $result = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users;" 2>$null
    $userCount = $result.Trim()
    if ($userCount -ge 100000) {
        Write-Host " OK" -ForegroundColor Green
        Write-Host "  Total Users: $userCount" -ForegroundColor Gray
        
        $deleted = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users WHERE is_deleted = true;" 2>$null
        $deletedCount = $deleted.Trim()
        Write-Host "  Soft Deleted: $deletedCount" -ForegroundColor Gray
        
        $watermarks = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM watermarks;" 2>$null
        $wmCount = $watermarks.Trim()
        Write-Host "  Watermarks: $wmCount" -ForegroundColor Gray
    } else {
        Write-Host " FAILED (only $userCount users)" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host "  $_" -ForegroundColor Red
}
Write-Host ""

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "Verification Complete!" -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Cyan
