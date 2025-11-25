# ============================================================
# AI Shopping Helper - Optimized Startup Script
# ============================================================
# This script starts the backend server with optimal settings
# for low CPU and memory usage
# ============================================================

Write-Host "================================" -ForegroundColor Cyan
Write-Host "AI Shopping Helper - Starting..." -ForegroundColor Cyan
Write-Host "OPTIMIZED FOR LOW RESOURCE USAGE" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment exists
if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "ERROR: Virtual environment not found!" -ForegroundColor Red
    Write-Host "   Please run: python -m venv venv" -ForegroundColor Yellow
    Write-Host "   Then: .\venv\Scripts\Activate.ps1" -ForegroundColor Yellow
    Write-Host "   Finally: pip install -r requirements.txt" -ForegroundColor Yellow
    exit 1
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Check if required dependencies are installed
Write-Host "Checking dependencies..." -ForegroundColor Yellow
$dependencies = @("fastapi", "uvicorn", "torch", "ultralytics", "psutil")
$missing = @()

foreach ($dep in $dependencies) {
    $result = python -c "import $dep" 2>&1
    if ($LASTEXITCODE -ne 0) {
        $missing += $dep
    }
}

if ($missing.Count -gt 0) {
    Write-Host "ERROR: Missing dependencies: $($missing -join ', ')" -ForegroundColor Red
    Write-Host "   Installing missing packages..." -ForegroundColor Yellow
    pip install -r requirements.txt
}

# Set environment variables for optimization
Write-Host "Setting optimization flags..." -ForegroundColor Yellow
$env:YOLO_MAX_IMAGE_SIZE = "1280"
$env:CLIP_MAX_IMAGE_SIZE = "1024"
$env:CLIP_BUILD_BATCH = "16"

# Display current system resources
Write-Host ""
Write-Host "Current System Status:" -ForegroundColor Cyan
$memory = Get-WmiObject Win32_OperatingSystem
$totalRAM = [math]::Round($memory.TotalVisibleMemorySize / 1MB, 2)
$freeRAM = [math]::Round($memory.FreePhysicalMemory / 1MB, 2)
$usedRAM = $totalRAM - $freeRAM
$ramPercent = [math]::Round(($usedRAM / $totalRAM) * 100, 1)

Write-Host "   Total RAM: ${totalRAM}GB" -ForegroundColor White
Write-Host "   Used RAM: ${usedRAM}GB (${ramPercent}%)" -ForegroundColor White
Write-Host "   Free RAM: ${freeRAM}GB" -ForegroundColor Green

# Check if port 5000 is available
Write-Host ""
Write-Host "Checking port 5000..." -ForegroundColor Yellow
$portInUse = Get-NetTCPConnection -LocalPort 5000 -ErrorAction SilentlyContinue
if ($portInUse) {
    Write-Host "WARNING: Port 5000 is already in use!" -ForegroundColor Red
    Write-Host "   Killing existing process..." -ForegroundColor Yellow
    $process = Get-Process -Id $portInUse.OwningProcess -ErrorAction SilentlyContinue
    if ($process) {
        Stop-Process -Id $process.Id -Force
        Start-Sleep -Seconds 2
        Write-Host "   Process terminated" -ForegroundColor Green
    }
}

# Start the server
Write-Host ""
Write-Host "Starting optimized backend server..." -ForegroundColor Green
Write-Host "   URL: http://localhost:5000" -ForegroundColor Cyan
Write-Host "   Docs: http://localhost:5000/docs" -ForegroundColor Cyan
Write-Host "   Health: http://localhost:5000/health" -ForegroundColor Cyan
Write-Host ""
Write-Host "OPTIMIZATIONS ACTIVE:" -ForegroundColor Yellow
Write-Host "   Auto-model unloading (5 min idle)" -ForegroundColor Green
Write-Host "   Periodic memory cleanup (3 min)" -ForegroundColor Green
Write-Host "   Request concurrency limit (10)" -ForegroundColor Green
Write-Host "   Image size limits (1280px/1024px)" -ForegroundColor Green
Write-Host "   Worker restart (1000 requests)" -ForegroundColor Green
Write-Host ""
Write-Host "TIP: Monitor resources at /health endpoint" -ForegroundColor Cyan
Write-Host "TIP: Press Ctrl+C to stop the server" -ForegroundColor Cyan
Write-Host ""
Write-Host "================================" -ForegroundColor Cyan

# Start the application
python app.py
