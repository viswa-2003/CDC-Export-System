Write-Host "╔══════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║     CDC EXPORT SYSTEM - FINAL REQUIREMENTS CHECK             ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

 = 0
 = 0

function Check-Requirement {
    param(, )
     += 1
    if () {
        Write-Host "  ✓ " -ForegroundColor Green
         += 1
    } else {
        Write-Host "  ✗ " -ForegroundColor Red
    }
}

# 1. Containerization
 = docker ps | Select-String "cdc-export-system-app"
 = docker ps | Select-String "cdc-export-system-db"
Check-Requirement "Docker containers running" ( -and )

# 2. Database Schema
 = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='users';" 2>
Check-Requirement "Users table exists" ( -eq 1)

# 3. 100k+ records
 = docker exec cdc-export-system-db-1 psql -U user -d mydatabase -t -c "SELECT COUNT(*) FROM users;" 2>
Check-Requirement "Database seeded with  users (>=100k)" ( -ge 100000)

# 4. Health endpoint
 = curl -s http://localhost:8080/health | ConvertFrom-Json
Check-Requirement "Health endpoint" (.status -eq "ok")

# 5. Full export
 = curl -s -X POST http://localhost:8080/exports/full -H "X-Consumer-ID: final" | ConvertFrom-Json
Check-Requirement "Full export endpoint" (.jobId)

# 6. Incremental export
 = curl -s -X POST http://localhost:8080/exports/incremental -H "X-Consumer-ID: final" | ConvertFrom-Json
Check-Requirement "Incremental export endpoint" (.jobId)

# 7. Delta export
 = curl -s -X POST http://localhost:8080/exports/delta -H "X-Consumer-ID: final" | ConvertFrom-Json
Check-Requirement "Delta export endpoint" (.jobId)

# 8. Watermark endpoint
 = curl -s -H "X-Consumer-ID: final" http://localhost:8080/exports/watermark
Check-Requirement "Watermark endpoint" ( -match "not found")

# 9. CSV files
 = Get-ChildItem -Path output -Filter *.csv -ErrorAction SilentlyContinue
Check-Requirement "CSV files generated" (.Count -gt 0)

# 10. Configuration files
Check-Requirement ".env.example exists" (Test-Path ".env.example")
Check-Requirement "docker-compose.yml exists" (Test-Path "docker-compose.yml")
Check-Requirement "Dockerfile exists" (Test-Path "Dockerfile")

Write-Host ""
Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "Summary: / requirements met" -ForegroundColor Yellow
if ( -eq ) {
    Write-Host "✓ ALL REQUIREMENTS MET! System is ready for submission." -ForegroundColor Green
}
Write-Host "==============================================" -ForegroundColor Cyan
