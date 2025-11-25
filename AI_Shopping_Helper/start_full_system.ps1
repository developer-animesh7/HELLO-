# Full System Startup Script
# Starts both Backend and Frontend servers

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AI Shopping Helper - Full System" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if backend is already running
$backendRunning = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*app.py*" }
if ($backendRunning) {
    Write-Host "[WARNING] Backend appears to be running already" -ForegroundColor Yellow
    Write-Host "          PID: $($backendRunning.Id)" -ForegroundColor Yellow
    Write-Host ""
}

# Check if frontend is already running
$frontendRunning = Get-Process node -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*next-server*" }
if ($frontendRunning) {
    Write-Host "[WARNING] Frontend appears to be running already" -ForegroundColor Yellow
    Write-Host "          PID: $($frontendRunning.Id)" -ForegroundColor Yellow
    Write-Host ""
}

Write-Host "[STEP 1] Starting Backend Server..." -ForegroundColor Green
Write-Host "         Location: C:\AI Finder App SU\AI_Shopping_Helper" -ForegroundColor Gray
Write-Host "         Command: python app.py" -ForegroundColor Gray
Write-Host ""

# Start backend in new window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'C:\AI Finder App SU\AI_Shopping_Helper'; .\venv\Scripts\Activate.ps1; Write-Host 'Backend Starting...' -ForegroundColor Green; python app.py"

Write-Host "         Waiting for backend to initialize..." -ForegroundColor Gray
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "[STEP 2] Starting Frontend Server..." -ForegroundColor Green
Write-Host "         Location: C:\AI Finder App SU\AI_Shopping_Helper\frontend-nextjs" -ForegroundColor Gray
Write-Host "         Command: npm run dev" -ForegroundColor Gray
Write-Host ""

# Start frontend in new window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'C:\AI Finder App SU\AI_Shopping_Helper\frontend-nextjs'; Write-Host 'Frontend Starting...' -ForegroundColor Green; npm run dev"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  System Status" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Backend API:  http://127.0.0.1:5000" -ForegroundColor Yellow
Write-Host "Frontend UI:  http://localhost:3000" -ForegroundColor Yellow
Write-Host ""
Write-Host "Test Upload:  http://localhost:3000/search?mode=image" -ForegroundColor Yellow
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "[INFO] Both servers are starting in separate windows" -ForegroundColor Green
Write-Host "[INFO] Wait 30-60 seconds for full initialization" -ForegroundColor Green
Write-Host "[INFO] Check the new windows for server logs" -ForegroundColor Green
Write-Host ""
Write-Host "Vocabulary: 150+ Indian E-commerce Categories" -ForegroundColor Magenta
Write-Host "Models: GroundingDINO + SAM2 + CLIP" -ForegroundColor Magenta
Write-Host "Ready for Image Upload Testing!" -ForegroundColor Magenta
Write-Host ""
