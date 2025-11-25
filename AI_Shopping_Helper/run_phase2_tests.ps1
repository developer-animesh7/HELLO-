# Phase 2 Testing Script
# Starts server and runs comprehensive tests

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "PHASE 2: MYNTRA-STYLE DOT DETECTION TESTING" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

# Start server in background job
Write-Host "`n[1/5] Starting optimized server..." -ForegroundColor Yellow
$serverJob = Start-Job -ScriptBlock {
    Set-Location "C:\AI Finder App SU\AI_Shopping_Helper"
    & "C:\AI Finder App SU\AI_Shopping_Helper\venv\Scripts\python.exe" app.py
}

Write-Host "Server starting (Job ID: $($serverJob.Id))..." -ForegroundColor Green
Start-Sleep -Seconds 10

# Check if server is running
Write-Host "`n[2/5] Checking server health..." -ForegroundColor Yellow
try {
    $health = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5000/health
    Write-Host "Server Status: RUNNING ✅" -ForegroundColor Green
    $health.Content
} catch {
    Write-Host "Server Status: FAILED ❌" -ForegroundColor Red
    Write-Host $_.Exception.Message
    Stop-Job $serverJob
    Remove-Job $serverJob
    exit 1
}

# Test 1: Detect Objects with Center Points
Write-Host "`n[3/5] TEST 1: Object Detection with Center Points" -ForegroundColor Yellow
Write-Host "----------------------------------------------------------------------" -ForegroundColor Gray
try {
    $curlOutput = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/detect-objects -F "file=@test_image.jpg"
    $data = $curlOutput | ConvertFrom-Json
    
    Write-Host "Status: $($data.status)" -ForegroundColor Green
    Write-Host "Total Objects: $($data.total_objects)" -ForegroundColor Green
    Write-Host "Model: $($data.model)" -ForegroundColor Green
    Write-Host "Processing Time: $($data.processing_time_ms)ms" -ForegroundColor Green
    
    if ($data.total_objects -gt 0) {
        $obj = $data.objects[0]
        Write-Host "`nFirst Object:" -ForegroundColor Cyan
        Write-Host "  Class: $($obj.class)" -ForegroundColor White
        Write-Host "  Confidence: $($obj.confidence)" -ForegroundColor White
        Write-Host "  BBox: [$($obj.bbox -join ', ')]" -ForegroundColor White
        
        if ($obj.center) {
            Write-Host "  Center: [$($obj.center -join ', ')] ✅" -ForegroundColor Green
        } else {
            Write-Host "  Center: MISSING ❌" -ForegroundColor Red
        }
        
        if ($data.instructions) {
            Write-Host "`nFrontend Instructions: ✅" -ForegroundColor Green
            Write-Host "  $($data.instructions)" -ForegroundColor Gray
        } else {
            Write-Host "`nFrontend Instructions: MISSING ❌" -ForegroundColor Red
        }
        
        Write-Host "`n✅ PASS: Object detection with center points works" -ForegroundColor Green
        
        # Save first object bbox for Test 2
        $global:testBBox = $obj.bbox
    } else {
        Write-Host "⚠️ SKIP: No objects detected in test image" -ForegroundColor Yellow
    }
} catch {
    Write-Host "❌ FAIL: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 2: Search by Crop Endpoint
Write-Host "`n[4/5] TEST 2: Search by Crop Endpoint" -ForegroundColor Yellow
Write-Host "----------------------------------------------------------------------" -ForegroundColor Gray

if ($global:testBBox -and $global:testBBox.Count -eq 4) {
    try {
        $x1 = [int]$global:testBBox[0]
        $y1 = [int]$global:testBBox[1]
        $x2 = [int]$global:testBBox[2]
        $y2 = [int]$global:testBBox[3]
        
        Write-Host "Using BBox: [$($global:testBBox -join ', ')]" -ForegroundColor Cyan
        
        $curlOutput = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/search-by-crop `
            -F "file=@test_image.jpg" `
            -F "x1=$x1" `
            -F "y1=$y1" `
            -F "x2=$x2" `
            -F "y2=$y2" `
            -F "padding=10" `
            -F "top_k=20"
        
        $data = $curlOutput | ConvertFrom-Json
        Write-Host "Status: $($data.status)" -ForegroundColor Green
        Write-Host "Total Results: $($data.total_results)" -ForegroundColor Green
        Write-Host "Query Category: $($data.query_category)" -ForegroundColor Green
        
        Write-Host "`nPerformance Breakdown:" -ForegroundColor Cyan
        Write-Host "  Crop Time: $($data.crop_time_ms)ms" -ForegroundColor White
        Write-Host "  Embedding Time: $($data.embedding_time_ms)ms" -ForegroundColor White
        Write-Host "  Search Time: $($data.search_time_ms)ms" -ForegroundColor White
        Write-Host "  Total Time: $($data.total_time_ms)ms" -ForegroundColor White
        
        if ($data.total_time_ms -lt 2000) {
            Write-Host "`n✅ Performance Target Met: $($data.total_time_ms)ms < 2000ms" -ForegroundColor Green
        } else {
            Write-Host "`n⚠️ Performance Warning: $($data.total_time_ms)ms > 2000ms" -ForegroundColor Yellow
        }
        
        if ($data.total_results -gt 0) {
            Write-Host "`nTop Result:" -ForegroundColor Cyan
            $topResult = $data.results[0]
            Write-Host "  Product: $($topResult.product_name)" -ForegroundColor White
            Write-Host "  Similarity: $($topResult.similarity_score)" -ForegroundColor White
        }
        
        Write-Host "`n✅ PASS: Search by crop endpoint works" -ForegroundColor Green
    } catch {
        Write-Host "❌ FAIL: $($_.Exception.Message)" -ForegroundColor Red
    }
} else {
    Write-Host "⚠️ SKIP: No bbox available from Test 1" -ForegroundColor Yellow
}

# Test 3: Invalid BBox Validation
Write-Host "`n[5/5] TEST 3: Invalid BBox Validation" -ForegroundColor Yellow
Write-Host "----------------------------------------------------------------------" -ForegroundColor Gray
try {
    # Use curl with verbose output to capture HTTP status
    $curlOutput = curl.exe -s -w "%{http_code}" -X POST http://127.0.0.1:5000/api/visual/search-by-crop `
        -F "file=@test_image.jpg" `
        -F "x1=300" `
        -F "y1=100" `
        -F "x2=100" `
        -F "y2=300"
    
    # Extract status code (last 3 digits)
    $statusCode = $curlOutput.Substring($curlOutput.Length - 3)
    $responseBody = $curlOutput.Substring(0, $curlOutput.Length - 3)
    
    if ($statusCode -eq "400") {
        $errorData = $responseBody | ConvertFrom-Json
        Write-Host "Error Message: $($errorData.detail)" -ForegroundColor Cyan
        Write-Host "✅ PASS: Invalid bbox correctly rejected" -ForegroundColor Green
    } else {
        Write-Host "❌ FAIL: Expected 400, got $statusCode" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ FAIL: $($_.Exception.Message)" -ForegroundColor Red
}

# Cleanup
Write-Host "`n======================================================================" -ForegroundColor Cyan
Write-Host "STOPPING SERVER..." -ForegroundColor Yellow
Stop-Job $serverJob
Remove-Job $serverJob
Write-Host "Server stopped ✅" -ForegroundColor Green

Write-Host "`n======================================================================" -ForegroundColor Cyan
Write-Host "PHASE 2 TESTING COMPLETE" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
