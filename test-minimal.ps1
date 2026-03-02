Write-Host "=============================================="
Write-Host "CDC Export System - Minimal Verification"
Write-Host "=============================================="
Write-Host ""

# Test 1: Health
Write-Host "Testing Health Endpoint..." -NoNewline
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8080/health" -UseBasicParsing
    $data = $response.Content | ConvertFrom-Json
    if ($data.status -eq "ok") {
        Write-Host " OK" -ForegroundColor Green
    } else {
        Write-Host " FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host "  $_" -ForegroundColor Red
}

# Test 2: Full Export
Write-Host "Testing Full Export..." -NoNewline
try {
    $headers = @{"X-Consumer-ID"="test-powershell"}
    $response = Invoke-WebRequest -Uri "http://localhost:8080/exports/full" -Method Post -Headers $headers -UseBasicParsing
    $data = $response.Content | ConvertFrom-Json
    if ($data.jobId) {
        Write-Host " OK (Job ID: $($data.jobId))" -ForegroundColor Green
    } else {
        Write-Host " FAILED" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
    Write-Host "  $_" -ForegroundColor Red
}

# Test 3: Check CSV Files
Write-Host "Checking CSV Files..." -NoNewline
$csvFiles = Get-ChildItem -Path ".\output" -Filter "*.csv" -ErrorAction SilentlyContinue
if ($csvFiles.Count -gt 0) {
    Write-Host " OK ($($csvFiles.Count) files)" -ForegroundColor Green
    Write-Host ""
    Write-Host "Recent files:" -ForegroundColor Yellow
    $csvFiles | Sort-Object LastWriteTime -Descending | Select-Object -First 3 | ForEach-Object {
        Write-Host "  $($_.Name) ($($_.Length) bytes)" -ForegroundColor Gray
    }
} else {
    Write-Host " FAILED" -ForegroundColor Red
}

# Test 4: Database
Write-Host ""
Write-Host "Checking Database..." -NoNewline
try {
    $result = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users;" 2>$null
    $userCount = $result.Trim()
    if ($userCount -ge 100000) {
        Write-Host " OK ($userCount users)" -ForegroundColor Green
    } else {
        Write-Host " FAILED (only $userCount users)" -ForegroundColor Red
    }
} catch {
    Write-Host " ERROR" -ForegroundColor Red
}

Write-Host ""
Write-Host "=============================================="
