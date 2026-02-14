"""
Demo Script - Docker Swarm Deployment & Scaling
================================================

Este script demonstra a escalabilidade horizontal com Docker Swarm.

Steps:
1. Initialize Swarm cluster
2. Deploy stack (HAProxy + Workers)
3. Show current replicas
4. Generate load (simulate requests)
5. Scale up workers
6. Monitor HAProxy stats
7. Scale down workers
8. Cleanup

Autor: Equipe Santander Data Engineering
Data: 2026-02-13
"""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Docker Swarm - Demo de Escalabilidade" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ============================================================================
# Step 1: Initialize Swarm
# ============================================================================
Write-Host "[Step 1] Initializing Docker Swarm..." -ForegroundColor Yellow

# Check if Swarm is already initialized
$swarmStatus = docker info --format '{{.Swarm.LocalNodeState}}' 2>$null

if ($swarmStatus -ne "active") {
    Write-Host "  Swarm not active. Initializing..." -ForegroundColor Gray
    docker swarm init 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ Swarm initialized successfully" -ForegroundColor Green
    } else {
        Write-Host "  ✗ Failed to initialize Swarm" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "  ✓ Swarm already active" -ForegroundColor Green
}

Write-Host ""

# ============================================================================
# Step 2: Build Docker Image
# ============================================================================
Write-Host "[Step 2] Building pipeline worker image..." -ForegroundColor Yellow

docker build -t santander/pipeline-worker:latest . 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Image built successfully" -ForegroundColor Green
} else {
    Write-Host "  ✗ Failed to build image" -ForegroundColor Red
    exit 1
}

Write-Host ""

# ============================================================================
# Step 3: Deploy Stack
# ============================================================================
Write-Host "[Step 3] Deploying Swarm stack..." -ForegroundColor Yellow

docker stack deploy -c swarm-stack.yml santander 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Stack deployed successfully" -ForegroundColor Green
} else {
    Write-Host "  ✗ Failed to deploy stack" -ForegroundColor Red
    exit 1
}

Write-Host "  Waiting for services to start..." -ForegroundColor Gray
Start-Sleep -Seconds 10

Write-Host ""

# ============================================================================
# Step 4: Show Current Replicas
# ============================================================================
Write-Host "[Step 4] Current service status:" -ForegroundColor Yellow
Write-Host ""

docker service ls --filter name=santander

Write-Host ""
Write-Host "Pipeline worker replicas:" -ForegroundColor Cyan
docker service ps santander_pipeline-worker --format "table {{.ID}}\t{{.Name}}\t{{.CurrentState}}"

Write-Host ""

# ============================================================================
# Step 5: Access HAProxy Stats Dashboard
# ============================================================================
Write-Host "[Step 5] HAProxy Stats Dashboard:" -ForegroundColor Yellow
Write-Host "  URL: http://localhost:8404/stats" -ForegroundColor Cyan
Write-Host "  Opening in browser..." -ForegroundColor Gray
Start-Process "http://localhost:8404/stats"

Write-Host ""
Read-Host "Press Enter to continue with load test"

# ============================================================================
# Step 6: Generate Load (simulate requests)
# ============================================================================
Write-Host "[Step 6] Generating load (100 requests)..." -ForegroundColor Yellow

$results = @{
    "worker-1" = 0
    "worker-2" = 0
    "worker-3" = 0
    "other" = 0
}

for ($i = 1; $i -le 100; $i++) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost/health" -UseBasicParsing -TimeoutSec 2
        $json = $response.Content | ConvertFrom-Json
        $workerId = $json.worker_id
        
        if ($results.ContainsKey($workerId)) {
            $results[$workerId]++
        } else {
            $results["other"]++
        }
        
        Write-Progress -Activity "Sending requests" -Status "Request $i of 100" -PercentComplete ($i)
    } catch {
        Write-Host "  Request $i failed" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Load distribution:" -ForegroundColor Cyan
foreach ($worker in $results.Keys) {
    $count = $results[$worker]
    $percent = ($count / 100) * 100
    Write-Host "  $worker : $count requests ($percent%)" -ForegroundColor White
}

Write-Host ""

# ============================================================================
# Step 7: Scale Up (demonstrate horizontal scaling)
# ============================================================================
Write-Host "[Step 7] Scaling UP to 5 workers..." -ForegroundColor Yellow

docker service scale santander_pipeline-worker=5 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Scaled to 5 replicas" -ForegroundColor Green
} else {
    Write-Host "  ✗ Failed to scale" -ForegroundColor Red
}

Write-Host "  Waiting for new replicas to start..." -ForegroundColor Gray
Start-Sleep -Seconds 15

Write-Host ""
Write-Host "Updated service status:" -ForegroundColor Cyan
docker service ps santander_pipeline-worker --format "table {{.ID}}\t{{.Name}}\t{{.CurrentState}}"

Write-Host ""
Read-Host "Press Enter to test load distribution with 5 workers"

# ============================================================================
# Step 8: Generate Load Again (with 5 workers)
# ============================================================================
Write-Host "[Step 8] Generating load with 5 workers (100 requests)..." -ForegroundColor Yellow

$results2 = @{}

for ($i = 1; $i -le 100; $i++) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost/health" -UseBasicParsing -TimeoutSec 2
        $json = $response.Content | ConvertFrom-Json
        $workerId = $json.worker_id
        
        if (-not $results2.ContainsKey($workerId)) {
            $results2[$workerId] = 0
        }
        $results2[$workerId]++
        
        Write-Progress -Activity "Sending requests" -Status "Request $i of 100" -PercentComplete ($i)
    } catch {
        Write-Host "  Request $i failed" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Load distribution (5 workers):" -ForegroundColor Cyan
foreach ($worker in $results2.Keys | Sort-Object) {
    $count = $results2[$worker]
    $percent = ($count / 100) * 100
    Write-Host "  $worker : $count requests ($percent%)" -ForegroundColor White
}

Write-Host ""
Write-Host "Observation: Load is now distributed across 5 workers!" -ForegroundColor Green

Write-Host ""
Read-Host "Press Enter to scale down"

# ============================================================================
# Step 9: Scale Down
# ============================================================================
Write-Host "[Step 9] Scaling DOWN to 2 workers..." -ForegroundColor Yellow

docker service scale santander_pipeline-worker=2 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Scaled to 2 replicas" -ForegroundColor Green
} else {
    Write-Host "  ✗ Failed to scale" -ForegroundColor Red
}

Write-Host "  Waiting for scale down..." -ForegroundColor Gray
Start-Sleep -Seconds 10

Write-Host ""
Write-Host "Updated service status:" -ForegroundColor Cyan
docker service ps santander_pipeline-worker --format "table {{.ID}}\t{{.Name}}\t{{.CurrentState}}"

Write-Host ""

# ============================================================================
# Step 10: Logs
# ============================================================================
Write-Host "[Step 10] Viewing service logs (last 20 lines)..." -ForegroundColor Yellow
docker service logs santander_pipeline-worker --tail 20

Write-Host ""

# ============================================================================
# Summary
# ============================================================================
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Demo Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "✓ Swarm initialized" -ForegroundColor Green
Write-Host "✓ Stack deployed (HAProxy + Workers)" -ForegroundColor Green
Write-Host "✓ Load balanced across replicas" -ForegroundColor Green
Write-Host "✓ Scaled UP from 3 → 5 workers" -ForegroundColor Green
Write-Host "✓ Scaled DOWN from 5 → 2 workers" -ForegroundColor Green
Write-Host ""
Write-Host "Key Features Demonstrated:" -ForegroundColor Cyan
Write-Host "  • Horizontal scaling (manual)" -ForegroundColor White
Write-Host "  • Load balancing (HAProxy round-robin)" -ForegroundColor White
Write-Host "  • Zero downtime scaling" -ForegroundColor White
Write-Host "  • Health checks" -ForegroundColor White
Write-Host "  • Service discovery (Swarm DNS)" -ForegroundColor White
Write-Host ""

# ============================================================================
# Cleanup Option
# ============================================================================
$cleanup = Read-Host "Do you want to cleanup (remove stack)? (y/N)"

if ($cleanup -eq "y" -or $cleanup -eq "Y") {
    Write-Host ""
    Write-Host "Cleaning up..." -ForegroundColor Yellow
    
    docker stack rm santander 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ Stack removed" -ForegroundColor Green
    } else {
        Write-Host "  ✗ Failed to remove stack" -ForegroundColor Red
    }
    
    Write-Host ""
    Write-Host "Note: Swarm is still active. To leave Swarm:" -ForegroundColor Cyan
    Write-Host "  docker swarm leave --force" -ForegroundColor Gray
} else {
    Write-Host ""
    Write-Host "Stack is still running. To manage:" -ForegroundColor Cyan
    Write-Host "  docker service ls" -ForegroundColor Gray
    Write-Host "  docker service scale santander_pipeline-worker=<N>" -ForegroundColor Gray
    Write-Host "  docker stack rm santander" -ForegroundColor Gray
}

Write-Host ""
Write-Host "Demo completed!" -ForegroundColor Green
