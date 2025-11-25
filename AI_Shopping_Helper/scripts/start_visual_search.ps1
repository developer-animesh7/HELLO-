# 🚀 HypeLens AI - Visual Search System Complete Setup
# This script starts both backend (CLIP + FastAPI) and frontend (Next.js)

Write-Host "`n" -ForegroundColor Cyan
Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Blue
Write-Host "║                                                            ║" -ForegroundColor Blue
Write-Host "║           🚀 HYPELENS AI - VISUAL SEARCH SYSTEM 🚀         ║" -ForegroundColor Blue
Write-Host "║                                                            ║" -ForegroundColor Blue
Write-Host "║  CLIP-Powered Image Search + Next.js Frontend             ║" -ForegroundColor Blue
Write-Host "║                                                            ║" -ForegroundColor Blue
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Blue
Write-Host "`n"

# Configuration
$BACKEND_PORT = 5000
$FRONTEND_PORT = 3002
$ROOT_DIR = "C:\AI Finder App SU\AI_Shopping_Helper"

# Step 1: Check if ports are available
Write-Host "📡 Checking ports availability..." -ForegroundColor Yellow

function Test-Port {
    param($port)
    $connection = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    return $null -ne $connection
}

if (Test-Port $BACKEND_PORT) {
    Write-Host "⚠️  Port $BACKEND_PORT is already in use!" -ForegroundColor Red
    Write-Host "   Attempting to free port..." -ForegroundColor Yellow
    Get-Process -Id (Get-NetTCPConnection -LocalPort $BACKEND_PORT).OwningProcess -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
}

if (Test-Port $FRONTEND_PORT) {
    Write-Host "⚠️  Port $FRONTEND_PORT is already in use!" -ForegroundColor Red
    Write-Host "   Attempting to free port..." -ForegroundColor Yellow
    Get-Process -Id (Get-NetTCPConnection -LocalPort $FRONTEND_PORT).OwningProcess -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
}

Write-Host "✅ Ports are ready!`n" -ForegroundColor Green

# Step 2: Start Backend (FastAPI + CLIP)
Write-Host "🔧 Starting Backend Server (FastAPI + CLIP)..." -ForegroundColor Cyan
Write-Host "   Port: $BACKEND_PORT" -ForegroundColor Gray
Write-Host "   Features:" -ForegroundColor Gray
Write-Host "   - CLIP Visual Search (ViT-L/14)" -ForegroundColor Gray
Write-Host "   - FAISS Index" -ForegroundColor Gray
Write-Host "   - Hybrid Search" -ForegroundColor Gray
Write-Host ""

$backendProcess = Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$ROOT_DIR'; python app.py"
) -PassThru

Start-Sleep -Seconds 3
Write-Host "✅ Backend started (PID: $($backendProcess.Id))`n" -ForegroundColor Green

# Step 3: Start Frontend (Next.js)
Write-Host "🎨 Starting Frontend Server (Next.js)..." -ForegroundColor Cyan
Write-Host "   Port: $FRONTEND_PORT" -ForegroundColor Gray
Write-Host "   Features:" -ForegroundColor Gray
Write-Host "   - Modern Dark UI" -ForegroundColor Gray
Write-Host "   - Visual Search Page" -ForegroundColor Gray
Write-Host "   - Real-time Results" -ForegroundColor Gray
Write-Host ""

$frontendProcess = Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$ROOT_DIR\frontend-nextjs'; npm run dev -- -p $FRONTEND_PORT"
) -PassThru

Write-Host "✅ Frontend starting (PID: $($frontendProcess.Id))`n" -ForegroundColor Green

# Step 4: Wait for services to be ready
Write-Host "⏳ Waiting for services to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Step 5: Display Access Information
Write-Host "`n"
Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║                    🎉 SYSTEM READY! 🎉                     ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host "`n"

Write-Host "📍 Access Points:" -ForegroundColor Cyan
Write-Host "   🌐 Frontend:  http://localhost:$FRONTEND_PORT" -ForegroundColor White
Write-Host "   🔧 Backend:   http://localhost:$BACKEND_PORT" -ForegroundColor White
Write-Host "   📚 API Docs:  http://localhost:$BACKEND_PORT/docs" -ForegroundColor White
Write-Host "`n"

Write-Host "🎯 Visual Search Page:" -ForegroundColor Cyan
Write-Host "   http://localhost:$FRONTEND_PORT/visual-search" -ForegroundColor Yellow
Write-Host "`n"

Write-Host "📋 Technology Stack:" -ForegroundColor Cyan
Write-Host "   Backend:  FastAPI + CLIP (ViT-L/14) + FAISS" -ForegroundColor Gray
Write-Host "   Frontend: Next.js 14 + React 18 + Framer Motion" -ForegroundColor Gray
Write-Host "   Database: SQLite with 1M+ products" -ForegroundColor Gray
Write-Host "`n"

Write-Host "🔧 Process IDs:" -ForegroundColor Cyan
Write-Host "   Backend:  $($backendProcess.Id)" -ForegroundColor Gray
Write-Host "   Frontend: $($frontendProcess.Id)" -ForegroundColor Gray
Write-Host "`n"

Write-Host "⚡ Quick Commands:" -ForegroundColor Cyan
Write-Host "   Stop Backend:  Stop-Process -Id $($backendProcess.Id)" -ForegroundColor Gray
Write-Host "   Stop Frontend: Stop-Process -Id $($frontendProcess.Id)" -ForegroundColor Gray
Write-Host "   Stop Both:     Stop-Process -Id $($backendProcess.Id),$($frontendProcess.Id)" -ForegroundColor Gray
Write-Host "`n"

Write-Host "💡 Tips:" -ForegroundColor Cyan
Write-Host "   • Make sure CLIP index is built (run build_index.py)" -ForegroundColor Gray
Write-Host "   • Upload clear product images for best results" -ForegroundColor Gray
Write-Host "   • Use category hints for more accurate matches" -ForegroundColor Gray
Write-Host "   • Check backend logs for search performance" -ForegroundColor Gray
Write-Host "`n"

Write-Host "🎨 Press any key to open Visual Search in browser..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

Start-Process "http://localhost:$FRONTEND_PORT/visual-search"

Write-Host "`n✨ Happy Searching! ✨`n" -ForegroundColor Magenta
