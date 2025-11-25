# PHASE 2 COMPREHENSIVE TEST - SIMPLIFIED
Write-Host ("=" * 80) -ForegroundColor Cyan
Write-Host "PHASE 2: MYNTRA-STYLE DOT DETECTION TEST" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

$testImage = "test_product_phone.jpg"

# Start server
Write-Host "`nStarting server..." -ForegroundColor Yellow
$serverJob = Start-Job -ScriptBlock {
    Set-Location "C:\AI Finder App SU\AI_Shopping_Helper"
    & ".\venv\Scripts\python.exe" app.py
}
Start-Sleep -Seconds 12

# Health check
Write-Host "Checking health..." -ForegroundColor Yellow
$health = curl.exe -s http://127.0.0.1:5000/health | ConvertFrom-Json
Write-Host "Server: $($health.status)`n" -ForegroundColor Green

# TEST 1: Detection with center points
Write-Host ("=" * 80) -ForegroundColor Cyan
Write-Host "TEST 1: Object Detection + Center Points" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

$response = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/detect-objects -F "file=@$testImage"
$data = $response | ConvertFrom-Json

Write-Host "Status: $($data.status)" -ForegroundColor Green
Write-Host "Objects: $($data.total_objects)" -ForegroundColor Green
Write-Host "Time: $($data.processing_time_ms)ms" -ForegroundColor Green

if ($data.instructions) {
    Write-Host "Instructions: YES" -ForegroundColor Green
} else {
    Write-Host "Instructions: MISSING" -ForegroundColor Red
}

if ($data.total_objects -gt 0) {
    $obj = $data.objects[0]
    Write-Host "`nFirst Object:" -ForegroundColor Cyan
    Write-Host "  Class: $($obj.class)" -ForegroundColor White
    Write-Host "  BBox: [$($obj.bbox -join ', ')]" -ForegroundColor White
    
    if ($obj.center) {
        Write-Host "  Center: [$($obj.center -join ', ')]" -ForegroundColor Green
        $global:bbox = $obj.bbox
    } else {
        Write-Host "  Center: MISSING" -ForegroundColor Red
    }
}

# TEST 2: Search by crop
Write-Host "`n$("=" * 80)" -ForegroundColor Cyan
Write-Host "TEST 2: Search By Crop" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

if ($global:bbox) {
    $x1 = [int]$global:bbox[0]
    $y1 = [int]$global:bbox[1]
    $x2 = [int]$global:bbox[2]
    $y2 = [int]$global:bbox[3]
    
    Write-Host "BBox: [$x1, $y1, $x2, $y2]`n" -ForegroundColor Cyan
    
    $response = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/search-by-crop `
        -F "file=@$testImage" `
        -F "x1=$x1" `
        -F "y1=$y1" `
        -F "x2=$x2" `
        -F "y2=$y2" `
        -F "top_k=20"
    
    $data = $response | ConvertFrom-Json
    
    Write-Host "Status: $($data.status)" -ForegroundColor Green
    Write-Host "Results: $($data.total_results)" -ForegroundColor Green
    Write-Host "`nPerformance:" -ForegroundColor Yellow
    Write-Host "  Crop: $($data.performance.crop_ms)ms" -ForegroundColor White
    Write-Host "  Embed: $($data.performance.embedding_ms)ms" -ForegroundColor White
    Write-Host "  Search: $($data.performance.search_ms)ms" -ForegroundColor White
    Write-Host "  TOTAL: $($data.performance.total_ms)ms" -ForegroundColor Cyan
    
    if ($data.performance.total_ms -lt 2000) {
        Write-Host "`nPerformance: PASS (under 2000ms)" -ForegroundColor Green
    } else {
        Write-Host "`nPerformance: SLOW (over 2000ms)" -ForegroundColor Yellow
    }
}

# TEST 3: Invalid bbox
Write-Host "`n$("=" * 80)" -ForegroundColor Cyan
Write-Host "TEST 3: Invalid BBox Validation" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

$response = curl.exe -s -w "`n%{http_code}" -X POST http://127.0.0.1:5000/api/visual/search-by-crop `
    -F "file=@$testImage" `
    -F "x1=300" `
    -F "y1=100" `
    -F "x2=100" `
    -F "y2=300"

$lines = $response -split "`n"
$statusCode = $lines[-1]

Write-Host "Status Code: $statusCode" -ForegroundColor Cyan

if ($statusCode -eq "422" -or $statusCode -eq "400") {
    Write-Host "Validation: PASS (rejected invalid bbox)" -ForegroundColor Green
} else {
    Write-Host "Validation: FAIL" -ForegroundColor Red
}

# Cleanup
Write-Host "`n$("=" * 80)" -ForegroundColor Cyan
Write-Host "Stopping server..." -ForegroundColor Yellow
Stop-Job $serverJob
Remove-Job $serverJob
Write-Host "Done!" -ForegroundColor Green
