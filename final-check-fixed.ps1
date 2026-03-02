Write-Host "╔══════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     CDC EXPORT SYSTEM - FINAL REQUIREMENTS CHECK             ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

 = 0
 = 0

function Check-Requirement {
    param(
        [string],
        [bool]
    )
     += 1
    if () {
        Write-Host "  ✓ " -ForegroundColor Green
         += 1
    } else {
        Write-Host "  ✗ " -ForegroundColor Red
    }
}

Write-Host "1. CONTAINERIZATION" -ForegroundColor Yellow
Write-Host "------------------"
# 1. Containerization
 = docker ps | Select-String "cdc-export-system-app"
 = docker ps | Select-String "cdc-export-system-db"
Check-Requirement "Docker containers running" ( -and )
Write-Host ""

Write-Host "2. DATABASE SCHEMA" -ForegroundColor Yellow
Write-Host "-----------------"
# 2. Database Schema
 = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='users';" 2>
 = .Trim()
Check-Requirement "Users table exists" ( -eq "1")

 = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='watermarks';" 2>
 = .Trim()
Check-Requirement "Watermarks table exists" ( -eq "1")
Write-Host ""

Write-Host "3. DATABASE SEEDING" -ForegroundColor Yellow
Write-Host "------------------"
# 3. 100k+ records
 = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users;" 2>
 = .Trim()
 = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users WHERE is_deleted = true;" 2>
 = .Trim()
Check-Requirement "Total users:  (>=100k required)" ([int] -ge 100000)
Check-Requirement "Soft deleted:  (>=1% required)" ([int] -ge 1000)
Write-Host ""

Write-Host "4. API ENDPOINTS" -ForegroundColor Yellow
Write-Host "---------------"
# 4. Health endpoint
try {
     = Invoke-RestMethod -Uri "http://localhost:8080/health" -Method Get
    Check-Requirement "Health endpoint (GET /health)" (.status -eq "ok")
} catch {
    Check-Requirement "Health endpoint (GET /health)" False
}

# 5. Full export
try {
     = Invoke-RestMethod -Uri "http://localhost:8080/exports/full" -Method Post -Headers @{"X-Consumer-ID" = "final-test"}
    Check-Requirement "Full export (POST /exports/full)" ( -ne .jobId)
     = .jobId
} catch {
    Check-Requirement "Full export (POST /exports/full)" False
}

# 6. Incremental export
try {
     = Invoke-RestMethod -Uri "http://localhost:8080/exports/incremental" -Method Post -Headers @{"X-Consumer-ID" = "final-test"}
    Check-Requirement "Incremental export (POST /exports/incremental)" ( -ne .jobId)
} catch {
    Check-Requirement "Incremental export (POST /exports/incremental)" False
}

# 7. Delta export
try {
     = Invoke-RestMethod -Uri "http://localhost:8080/exports/delta" -Method Post -Headers @{"X-Consumer-ID" = "final-test"}
    Check-Requirement "Delta export (POST /exports/delta)" ( -ne .jobId)
} catch {
    Check-Requirement "Delta export (POST /exports/delta)" False
}

# 8. Watermark endpoint
try {
     = Invoke-RestMethod -Uri "http://localhost:8080/exports/watermark" -Method Get -Headers @{"X-Consumer-ID" = "final-test"} -ErrorAction SilentlyContinue
    Check-Requirement "Watermark endpoint (GET /exports/watermark)" True
} catch {
    # 404 is expected for new consumer
    if (.Exception.Response.StatusCode -eq 404) {
        Check-Requirement "Watermark endpoint (GET /exports/watermark)" True
    } else {
        Check-Requirement "Watermark endpoint (GET /exports/watermark)" False
    }
}
Write-Host ""

Write-Host "5. OUTPUT FILES" -ForegroundColor Yellow
Write-Host "--------------"
# 9. CSV files
 = Get-ChildItem -Path "output" -Filter "*.csv" -ErrorAction SilentlyContinue
Check-Requirement "CSV files generated" (.Count -gt 0)
if (.Count -gt 0) {
    Write-Host "   Most recent files:" -ForegroundColor Gray
     | Sort-Object LastWriteTime -Descending | Select-Object -First 3 | ForEach-Object {
        Write-Host "      (0 bytes)" -ForegroundColor Gray
    }
}
Write-Host ""

Write-Host "6. CONFIGURATION FILES" -ForegroundColor Yellow
Write-Host "---------------------"
# 10. Configuration files
Check-Requirement ".env.example exists" (Test-Path ".env.example")
Check-Requirement "docker-compose.yml exists" (Test-Path "docker-compose.yml")
Check-Requirement "Dockerfile exists" (Test-Path "Dockerfile")
Check-Requirement "README.md exists" (Test-Path "README.md")
Write-Host ""

Write-Host "7. DOCKER STATUS" -ForegroundColor Yellow
Write-Host "---------------"
# Check if containers are healthy
 = docker inspect cdc-export-system-app-1 --format='{{.State.Health.Status}}' 2>
 = docker inspect cdc-export-system-db-1 --format='{{.State.Health.Status}}' 2>
Check-Requirement "App container healthy" ( -eq "healthy" -or  -eq "")
Check-Requirement "Database container healthy" ( -eq "healthy" -or  -eq "")
Write-Host ""

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "SUMMARY: / requirements met" -ForegroundColor Yellow
if ( -eq ) {
    Write-Host "✓ ALL REQUIREMENTS MET! System is ready for submission." -ForegroundColor Green
} else {
    Write-Host "✗ Some requirements not met (0 missing)." -ForegroundColor Red
}
Write-Host "==============================================" -ForegroundColor Cyan
