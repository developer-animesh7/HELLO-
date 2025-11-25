# PHASE 1: Optimized Server Startup Script
# Single worker to prevent duplicate model loading

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "  PHASE 1: Starting Optimized Server" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Optimizations:" -ForegroundColor Yellow
Write-Host "  ✓ Single worker (no duplicate models)" -ForegroundColor Green
Write-Host "  ✓ CPU threads limited to 2" -ForegroundColor Green
Write-Host "  ✓ Singleton model loading" -ForegroundColor Green
Write-Host "  ✓ Aggressive memory cleanup" -ForegroundColor Green
Write-Host ""

# Activate venv
& "C:/AI Finder App SU/AI_Shopping_Helper/venv/Scripts/Activate.ps1"

# Start server with SINGLE worker (prevents RAM doubling)
Write-Host "Starting uvicorn with worker=1..." -ForegroundColor Yellow
python -m uvicorn app:app --host 127.0.0.1 --port 5000 --workers 1 --timeout-keep-alive 65 --log-level info
