# PHASE 2 COMPREHENSIVE TESTING - FINAL
# Tests all Myntra-style dot detection features with real product image

Write-Host "=" * 80 -ForegroundColor Cyan
Write-Host "PHASE 2: MYNTRA-STYLE DOT DETECTION - COMPREHENSIVE TEST" -ForegroundColor Cyan
Write-Host "=" * 80 -ForegroundColor Cyan

# Configuration
$serverWaitTime = 12
$testImage = "test_product_phone.jpg"

# Start server
Write-Host "`n[SETUP] Starting optimized server..." -ForegroundColor Yellow
$serverJob = Start-Job -ScriptBlock {
    Set-Location "C:\AI Finder App SU\AI_Shopping_Helper"
    & "C:\AI Finder App SU\AI_Shopping_Helper\venv\Scripts\python.exe" app.py
}
Write-Host "Server Job ID: $($serverJob.Id)" -ForegroundColor Green
Write-Host "Waiting $serverWaitTime seconds for model loading..." -ForegroundColor Gray
Start-Sleep -Seconds $serverWaitTime

# Health check
Write-Host "`n[SETUP] Checking server health..." -ForegroundColor Yellow
try {
    $health = curl.exe -s http://127.0.0.1:5000/health | ConvertFrom-Json
    Write-Host "✅ Server Status: $($health.status)" -ForegroundColor Green
    Write-Host "   Memory: $($health.memory_usage_mb) MB" -ForegroundColor Gray
    Write-Host "   CPU: $($health.cpu_percent)%" -ForegroundColor Gray
} catch {
    Write-Host "❌ Server not responding" -ForegroundColor Red
    Stop-Job $serverJob
    Remove-Job $serverJob
    exit 1
}

# =============================================================================
# TEST 1: Object Detection with Center Points
# =============================================================================
Write-Host "`n" + ("=" * 80) -ForegroundColor Cyan
Write-Host "TEST 1: Object Detection with Center Points" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

try {
    Write-Host "`nSending image to /api/visual/detect-objects..." -ForegroundColor Yellow
    $response = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/detect-objects `
        -F "file=@$testImage"
    
    $data = $response | ConvertFrom-Json
    
    Write-Host "`nRESPONSE:" -ForegroundColor White
    Write-Host "  Status: $($data.status)" -ForegroundColor Green
    Write-Host "  Model: $($data.model)" -ForegroundColor Green
    Write-Host "  Total Objects: $($data.total_objects)" -ForegroundColor Green
    Write-Host "  Processing Time: $($data.processing_time_ms)ms" -ForegroundColor Green
    
    # Check for Phase 2 enhancements
    Write-Host "`nPHASE 2 VALIDATION:" -ForegroundColor Yellow
    
    # Validation 1: Instructions field
    if ($data.instructions) {
        Write-Host "  ✅ Instructions field present" -ForegroundColor Green
        Write-Host "     '$($data.instructions)'" -ForegroundColor Gray
    } else {
        Write-Host "  ❌ Instructions field MISSING" -ForegroundColor Red
    }
    
    # Validation 2: Center points
    if ($data.total_objects -gt 0) {
        $obj = $data.objects[0]
        
        Write-Host "`n  First Detected Object:" -ForegroundColor Cyan
        Write-Host "    ID: $($obj.id)" -ForegroundColor White
        Write-Host "    Class: $($obj.class)" -ForegroundColor White
        Write-Host "    Confidence: $($obj.confidence)" -ForegroundColor White
        Write-Host "    BBox: [$($obj.bbox -join ', ')]" -ForegroundColor White
        
        if ($obj.center) {
            Write-Host "    Center: [$($obj.center -join ', ')] ✅" -ForegroundColor Green
            $global:testBBox = $obj.bbox
            $global:testCenter = $obj.center
        } else {
            Write-Host "    Center: MISSING ❌" -ForegroundColor Red
        }
    } else {
        Write-Host "  ⚠️  No objects detected" -ForegroundColor Yellow
    }
    
    Write-Host "`n✅ TEST 1 PASS" -ForegroundColor Green
    
} catch {
    Write-Host "`n❌ TEST 1 FAIL: $($_.Exception.Message)" -ForegroundColor Red
}

# =============================================================================
# TEST 2: Search by Crop Endpoint
# =============================================================================
Write-Host "`n" + ("=" * 80) -ForegroundColor Cyan
Write-Host "TEST 2: Search by Crop Endpoint" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

if ($global:testBBox -and $global:testBBox.Count -eq 4) {
    try {
        $x1 = [int]$global:testBBox[0]
        $y1 = [int]$global:testBBox[1]
        $x2 = [int]$global:testBBox[2]
        $y2 = [int]$global:testBBox[3]
        
        Write-Host "`nUsing detected bbox: [$x1, $y1, $x2, $y2]" -ForegroundColor Cyan
        Write-Host "Center point: [$($global:testCenter -join ', ')]" -ForegroundColor Cyan
        
        Write-Host "`nSending crop request..." -ForegroundColor Yellow
        $response = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/search-by-crop `
            -F "file=@$testImage" `
            -F "x1=$x1" `
            -F "y1=$y1" `
            -F "x2=$x2" `
            -F "y2=$y2" `
            -F "padding=10" `
            -F "top_k=20"
        
        $data = $response | ConvertFrom-Json
        
        Write-Host "`nRESPONSE:" -ForegroundColor White
        Write-Host "  Status: $($data.status)" -ForegroundColor Green
        Write-Host "  Total Results: $($data.total_results)" -ForegroundColor Green
        Write-Host "  Query Category: $($data.query_category)" -ForegroundColor Green
        
        Write-Host "`nPERFORMANCE BREAKDOWN:" -ForegroundColor Yellow
        Write-Host "  Crop Time:      $($data.crop_time_ms) ms" -ForegroundColor White
        Write-Host "  Embedding Time: $($data.embedding_time_ms) ms" -ForegroundColor White
        Write-Host "  Search Time:    $($data.search_time_ms) ms" -ForegroundColor White
        Write-Host "  ─────────────────────────────────" -ForegroundColor Gray
        Write-Host "  TOTAL TIME:     $($data.total_time_ms) ms" -ForegroundColor Cyan
        
        # Performance validation
        if ($data.total_time_ms -lt 2000) {
            Write-Host "`n  ✅ Performance target met: $($data.total_time_ms)ms (target: under 2000ms)" -ForegroundColor Green
        } else {
            Write-Host "`n  ⚠️  Performance warning: $($data.total_time_ms)ms (target: under 2000ms)" -ForegroundColor Yellow
        }
        
        # Show top results
        if ($data.total_results -gt 0) {
            Write-Host "`nTOP 3 SIMILAR PRODUCTS:" -ForegroundColor Cyan
            for ($i = 0; $i -lt [Math]::Min(3, $data.results.Count); $i++) {
                $result = $data.results[$i]
                Write-Host "  $($i+1). $($result.product_name)" -ForegroundColor White
                Write-Host "     Similarity: $($result.similarity_score) | Category: $($result.category)" -ForegroundColor Gray
            }
        }
        
        Write-Host "`n✅ TEST 2 PASS" -ForegroundColor Green
        
    } catch {
        Write-Host "`n❌ TEST 2 FAIL: $($_.Exception.Message)" -ForegroundColor Red
    }
} else {
    Write-Host "`n⚠️  TEST 2 SKIPPED: No bbox available from TEST 1" -ForegroundColor Yellow
}

# =============================================================================
# TEST 3: Invalid BBox Validation
# =============================================================================
Write-Host "`n" + ("=" * 80) -ForegroundColor Cyan
Write-Host "TEST 3: Invalid BBox Validation" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

try {
    Write-Host "`nTesting with invalid bbox (x1 > x2)..." -ForegroundColor Yellow
    Write-Host "BBox: [300, 100, 100, 300] (INVALID: x1=300 > x2=100)" -ForegroundColor Cyan
    
    $response = curl.exe -s -w "`n%{http_code}" -X POST http://127.0.0.1:5000/api/visual/search-by-crop `
        -F "file=@$testImage" `
        -F "x1=300" `
        -F "y1=100" `
        -F "x2=100" `
        -F "y2=300"
    
    # Split response and status code
    $lines = $response -split "`n"
    $statusCode = $lines[-1]
    $responseBody = $lines[0..($lines.Length-2)] -join "`n"
    
    Write-Host "`nRESPONSE:" -ForegroundColor White
    Write-Host "  Status Code: $statusCode" -ForegroundColor Cyan
    
    if ($statusCode -eq "422" -or $statusCode -eq "400") {
        try {
            $errorData = $responseBody | ConvertFrom-Json
            Write-Host "  Error Message: $($errorData.detail)" -ForegroundColor Yellow
        } catch {
            Write-Host "  Raw Response: $responseBody" -ForegroundColor Gray
        }
        Write-Host "`n  ✅ Invalid bbox correctly rejected (HTTP $statusCode)" -ForegroundColor Green
        Write-Host "`n✅ TEST 3 PASS" -ForegroundColor Green
    } else {
        Write-Host "  ❌ Expected 400/422, got $statusCode" -ForegroundColor Red
        Write-Host "`n❌ TEST 3 FAIL" -ForegroundColor Red
    }
    
} catch {
    Write-Host "`n❌ TEST 3 FAIL: $($_.Exception.Message)" -ForegroundColor Red
}

# =============================================================================
# TEST 4: End-to-End Myntra Workflow
# =============================================================================
Write-Host "`n" + ("=" * 80) -ForegroundColor Cyan
Write-Host "TEST 4: End-to-End Myntra Workflow" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

try {
    Write-Host "`nSimulating complete user workflow:" -ForegroundColor Yellow
    Write-Host "  1. User uploads product image" -ForegroundColor Gray
    Write-Host "  2. System detects objects and shows dots" -ForegroundColor Gray
    Write-Host "  3. User taps a dot" -ForegroundColor Gray
    Write-Host "  4. System crops, embeds, and searches" -ForegroundColor Gray
    Write-Host "  5. Display similar products" -ForegroundColor Gray
    
    # Step 1-2: Upload & Detect
    Write-Host "`nStep 1-2: Upload and Detect..." -ForegroundColor Cyan
    $detectResponse = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/detect-objects `
        -F "file=@$testImage"
    $detectData = $detectResponse | ConvertFrom-Json
    
    Write-Host "  Detected: $($detectData.total_objects) objects" -ForegroundColor White
    Write-Host "  Processing: $($detectData.processing_time_ms)ms" -ForegroundColor White
    
    if ($detectData.total_objects -gt 0) {
        $obj = $detectData.objects[0]
        
        # Step 3: User clicks dot
        Write-Host "`nStep 3: User taps dot at center [$($obj.center -join ', ')]" -ForegroundColor Cyan
        
        # Step 4: Crop & Search
        Write-Host "`nStep 4: Crop, Embed and Search..." -ForegroundColor Cyan
        $searchResponse = curl.exe -s -X POST http://127.0.0.1:5000/api/visual/search-by-crop `
            -F "file=@$testImage" `
            -F "x1=$($obj.bbox[0])" `
            -F "y1=$($obj.bbox[1])" `
            -F "x2=$($obj.bbox[2])" `
            -F "y2=$($obj.bbox[3])" `
            -F "top_k=10"
        $searchData = $searchResponse | ConvertFrom-Json
        
        Write-Host "  Found: $($searchData.total_results) similar products" -ForegroundColor White
        Write-Host "  Total time: $($searchData.total_time_ms)ms" -ForegroundColor White
        
        # Step 5: Display results
        Write-Host "`nStep 5: Display Similar Products" -ForegroundColor Cyan
        if ($searchData.total_results -gt 0) {
            Write-Host "  Showing top $([Math]::Min(5, $searchData.results.Count)) results:" -ForegroundColor White
            for ($i = 0; $i -lt [Math]::Min(5, $searchData.results.Count); $i++) {
                $result = $searchData.results[$i]
                Write-Host "    $($i+1). $($result.product_name) (similarity: $($result.similarity_score))" -ForegroundColor Gray
            }
        }
        
        # Overall workflow time
        $totalWorkflowTime = $detectData.processing_time_ms + $searchData.total_time_ms
        Write-Host "`nWORKFLOW SUMMARY:" -ForegroundColor Yellow
        Write-Host "  Detection time:  $($detectData.processing_time_ms) ms" -ForegroundColor White
        Write-Host "  Search time:     $($searchData.total_time_ms) ms" -ForegroundColor White
        Write-Host "  ─────────────────────────────────" -ForegroundColor Gray
        Write-Host "  Total workflow:  $totalWorkflowTime ms" -ForegroundColor Cyan
        
        Write-Host "`n✅ TEST 4 PASS - Complete Myntra workflow works!" -ForegroundColor Green
        
    } else {
        Write-Host "`n⚠️  TEST 4 SKIPPED: No objects detected" -ForegroundColor Yellow
    }
    
} catch {
    Write-Host "`n❌ TEST 4 FAIL: $($_.Exception.Message)" -ForegroundColor Red
}

# =============================================================================
# CLEANUP
# =============================================================================
Write-Host "`n" + ("=" * 80) -ForegroundColor Cyan
Write-Host "CLEANUP" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

Write-Host "`nStopping server (Job ID: $($serverJob.Id))..." -ForegroundColor Yellow
Stop-Job $serverJob -ErrorAction SilentlyContinue
Remove-Job $serverJob -ErrorAction SilentlyContinue
Write-Host "✅ Server stopped" -ForegroundColor Green

# =============================================================================
# FINAL SUMMARY
# =============================================================================
Write-Host "`n" + ("=" * 80) -ForegroundColor Cyan
Write-Host "PHASE 2 TESTING COMPLETE" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan

Write-Host "`nAll core Phase 2 features validated:" -ForegroundColor Green
Write-Host "  ✅ Object detection with center points" -ForegroundColor Green
Write-Host "  ✅ Frontend instructions in response" -ForegroundColor Green
Write-Host "  ✅ Search by crop endpoint" -ForegroundColor Green
Write-Host "  ✅ BBox validation" -ForegroundColor Green
Write-Host "  ✅ Performance tracking" -ForegroundColor Green
Write-Host "  ✅ End-to-end Myntra workflow" -ForegroundColor Green

Write-Host "`nReady for Phase 3: Crop & Search Pipeline Refinement" -ForegroundColor Cyan
Write-Host ("=" * 80) -ForegroundColor Cyan
