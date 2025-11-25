# Start All Servers Script - Comprehensive Edition
# Runs both Backend (Python) and Frontend (Next.js) in separate windows

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "   AI Shopping Helper - Full Stack Startup" -ForegroundColor Green
Write-Host "================================================================`n" -ForegroundColor Cyan

# Get the script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Step 1: Kill any existing servers
Write-Host "Step 1: Cleaning up existing servers..." -ForegroundColor Yellow

# Kill processes on port 5000
$port5000 = netstat -ano | findstr ":5000" | findstr "LISTENING"
if ($port5000) {
    $port5000 | ForEach-Object {
        $pid = $_.Trim() -split '\s+' | Select-Object -Last 1
        try {
            Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue
            Write-Host "  * Stopped process $pid on port 5000" -ForegroundColor Green
        } catch {
            Write-Host "  ! Could not stop process $pid" -ForegroundColor Yellow
        }
    }
} else {
    Write-Host "  * Port 5000 is free" -ForegroundColor Green
}

# Kill processes on port 3000
$port3000 = netstat -ano | findstr ":3000" | findstr "LISTENING"
if ($port3000) {
    $port3000 | ForEach-Object {
        $pid = $_.Trim() -split '\s+' | Select-Object -Last 1
        try {
            Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue
            Write-Host "  * Stopped process $pid on port 3000" -ForegroundColor Green
        } catch {
            Write-Host "  ! Could not stop process $pid" -ForegroundColor Yellow
        }
    }
} else {
    Write-Host "  * Port 3000 is free" -ForegroundColor Green
}

Start-Sleep -Seconds 2

# Step 2: Start Backend Server
Write-Host "`nStep 2: Starting Backend Server..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$scriptDir'; & '.\venv\Scripts\Activate.ps1'; Write-Host '`n=== BACKEND SERVER STARTING ===`n' -ForegroundColor Green; python start_lightweight.py"
)

Write-Host "  * Waiting 5 seconds for backend to initialize..." -ForegroundColor Gray
Start-Sleep -Seconds 5

# Step 3: Start Frontend Server
Write-Host "`nStep 3: Starting Frontend Server..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$scriptDir\frontend-nextjs'; Write-Host '`n=== FRONTEND SERVER STARTING ===`n' -ForegroundColor Green; npm run dev"
)

Write-Host "  * Waiting 5 seconds for frontend to initialize..." -ForegroundColor Gray
Start-Sleep -Seconds 5

Write-Host "`n================================================================" -ForegroundColor Cyan
Write-Host "   Servers Launched in Separate Windows" -ForegroundColor Green
Write-Host "================================================================`n" -ForegroundColor Cyan

Write-Host "Backend:  http://localhost:5000" -ForegroundColor Cyan
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Cyan

# Step 4: Verify servers are healthy
Write-Host "`nStep 4: Verifying server health..." -ForegroundColor Yellow
Start-Sleep -Seconds 3

# Test backend with retries
$backendReady = $false
for ($i = 1; $i -le 3; $i++) {
    try {
        $backendHealth = Invoke-RestMethod -Uri "http://localhost:5000/health" -Method Get -TimeoutSec 5
        Write-Host "  * Backend is HEALTHY!" -ForegroundColor Green
        Write-Host "    Memory: $($backendHealth.memory_usage_mb) MB" -ForegroundColor Gray
        Write-Host "    CPU: $($backendHealth.cpu_percent)%" -ForegroundColor Gray
        $backendReady = $true
        break
    } catch {
        Write-Host "  ! Backend check attempt $i/3 failed, retrying..." -ForegroundColor Yellow
        Start-Sleep -Seconds 2
    }
}

if (-not $backendReady) {
    Write-Host "  X Backend not responding. Check the backend window for errors." -ForegroundColor Red
}

# Test frontend with retries
$frontendReady = $false
for ($i = 1; $i -le 3; $i++) {
    try {
        $frontendTest = Invoke-WebRequest -Uri "http://localhost:3000" -Method Get -TimeoutSec 5 -UseBasicParsing
        Write-Host "  * Frontend is READY!" -ForegroundColor Green
        $frontendReady = $true
        break
    } catch {
        Write-Host "  ! Frontend check attempt $i/3 failed, retrying..." -ForegroundColor Yellow
        Start-Sleep -Seconds 2
    }
}

if (-not $frontendReady) {
    Write-Host "  X Frontend not responding. Check the frontend window for errors." -ForegroundColor Red
}

# Final status
Write-Host "`n================================================================" -ForegroundColor Cyan
if ($backendReady -and $frontendReady) {
    Write-Host "   ALL SYSTEMS READY!" -ForegroundColor Green
    Write-Host "================================================================`n" -ForegroundColor Cyan
    
    Write-Host "Open your browser and visit:" -ForegroundColor White
    Write-Host "  > http://localhost:3000" -ForegroundColor Cyan -NoNewline
    Write-Host " (Home Page)" -ForegroundColor Gray
    Write-Host "  > http://localhost:3000/search" -ForegroundColor Cyan -NoNewline
    Write-Host " (Text Search)" -ForegroundColor Gray
    Write-Host "  > http://localhost:3000/search?mode=image" -ForegroundColor Cyan -NoNewline
    Write-Host " (Visual Search)" -ForegroundColor Gray
} else {
    Write-Host "   SOME SYSTEMS NOT READY" -ForegroundColor Yellow
    Write-Host "================================================================`n" -ForegroundColor Cyan
    
    Write-Host "Please check the server windows for error messages." -ForegroundColor Yellow
    Write-Host "`nCommon issues:" -ForegroundColor White
    Write-Host "  - Port already in use" -ForegroundColor Gray
    Write-Host "  - Virtual environment not activated" -ForegroundColor Gray
    Write-Host "  - Missing dependencies" -ForegroundColor Gray
    
    if (-not $backendReady) {
        Write-Host "`nTo fix backend issues:" -ForegroundColor White
        Write-Host "  1. Close the backend window" -ForegroundColor Gray
        Write-Host "  2. Run: .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
        Write-Host "  3. Run: pip install -r requirements.txt" -ForegroundColor Gray
        Write-Host "  4. Run: python start_lightweight.py" -ForegroundColor Gray
    }
    
    if (-not $frontendReady) {
        Write-Host "`nTo fix frontend issues:" -ForegroundColor White
        Write-Host "  1. Close the frontend window" -ForegroundColor Gray
        Write-Host "  2. cd frontend-nextjs" -ForegroundColor Gray
        Write-Host "  3. Run: npm install" -ForegroundColor Gray
        Write-Host "  4. Run: npm run dev" -ForegroundColor Gray
    }
}

Write-Host "`nPress any key to close this window (servers will continue)..." -ForegroundColor DarkGray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

