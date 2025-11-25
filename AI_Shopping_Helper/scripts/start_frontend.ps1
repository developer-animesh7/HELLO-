# Start Frontend Script
Write-Host "`n🎨 Starting HypeLens Frontend..." -ForegroundColor Green
Write-Host "================================`n" -ForegroundColor Cyan

Set-Location "C:\AI Finder App SU\AI_Shopping_Helper\frontend-nextjs"

Write-Host "Requested dev port: 3002" -ForegroundColor Yellow
Write-Host "If 3002 is busy the script will auto-pick next free port." -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop`n" -ForegroundColor Yellow

# Force Next.js to start on port 3002 for consistency
npm run dev -- -p 3002
 