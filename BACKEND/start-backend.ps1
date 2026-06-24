#!/usr/bin/env pwsh
<#
    Quick startup script for LexiChain Backend
    Checks if MongoDB is running, starts it if needed, then starts the backend
#>

Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   LexiChain Backend Quick Start                         ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

# Check if MongoDB is running
Write-Host "🔍 Checking MongoDB on localhost:27017..." -ForegroundColor Yellow

$mongoCheck = Test-NetConnection -ComputerName localhost -Port 27017 -WarningAction SilentlyContinue
if ($mongoCheck.TcpTestSucceeded) {
    Write-Host "✅ MongoDB is already running`n" -ForegroundColor Green
} else {
    Write-Host "❌ MongoDB is not running`n" -ForegroundColor Red
    
    # Try to start MongoDB with Docker
    Write-Host "🚀 Attempting to start MongoDB with Docker..." -ForegroundColor Yellow
    
    # Check if Docker is running
    try {
        $dockerCheck = docker ps 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            # Check if container already exists
            $containerExists = docker ps -a --filter "name=lexichain-mongo" --format "{{.Names}}" 2>&1
            
            if ($containerExists -contains "lexichain-mongo") {
                Write-Host "   Container exists, starting it..." -ForegroundColor Yellow
                docker start lexichain-mongo | Out-Null
            } else {
                Write-Host "   Creating new MongoDB container..." -ForegroundColor Yellow
                docker run -d -p 27017:27017 --name lexichain-mongo mongo:latest | Out-Null
            }
            
            Write-Host "✅ MongoDB started successfully`n" -ForegroundColor Green
            Start-Sleep -Seconds 3 # Give MongoDB time to start
        } else {
            Write-Host "❌ Docker is not running. Please start Docker or MongoDB manually." -ForegroundColor Red
            exit 1
        }
    } catch {
        Write-Host "❌ Docker error: $_" -ForegroundColor Red
        exit 1
    }
}

# Verify MongoDB is accessible
Write-Host "✅ Verifying MongoDB connection..." -ForegroundColor Yellow
$mongoRetry = 0
while ($mongoRetry -lt 5) {
    $mongoCheck = Test-NetConnection -ComputerName localhost -Port 27017 -WarningAction SilentlyContinue
    if ($mongoCheck.TcpTestSucceeded) {
        Write-Host "✅ MongoDB is accessible`n" -ForegroundColor Green
        break
    }
    $mongoRetry++
    Start-Sleep -Seconds 1
}

if ($mongoRetry -eq 5) {
    Write-Host "❌ MongoDB is still not responding after retries" -ForegroundColor Red
    exit 1
}

# Check Ollama
Write-Host "🔍 Checking Ollama on localhost:11434..." -ForegroundColor Yellow
$ollamaCheck = Test-NetConnection -ComputerName localhost -Port 11434 -WarningAction SilentlyContinue
if ($ollamaCheck.TcpTestSucceeded) {
    Write-Host "✅ Ollama is running (local LLM fallback ready)`n" -ForegroundColor Green
} else {
    Write-Host "⚠️  Ollama is not running (will use Gemini API if configured)`n" -ForegroundColor Yellow
}

# Start the backend
Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   Starting Backend Server                               ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

Write-Host "🚀 Starting FastAPI server on http://localhost:8000" -ForegroundColor Green
Write-Host "   📚 API Docs:  http://localhost:8000/docs" -ForegroundColor Green
Write-Host "   📖 ReDoc:     http://localhost:8000/redoc`n" -ForegroundColor Green

python run.py
