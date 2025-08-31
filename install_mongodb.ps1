# MongoDB Installation Script for Windows
# This script installs MongoDB Community Edition

Write-Host "Installing MongoDB Community Edition..." -ForegroundColor Green

# Check if Chocolatey is installed
try {
    choco --version | Out-Null
    Write-Host "Chocolatey is already installed" -ForegroundColor Yellow
} catch {
    Write-Host "Installing Chocolatey..." -ForegroundColor Yellow
    Set-ExecutionPolicy Bypass -Scope Process -Force
    [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
    iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
}

# Install MongoDB
Write-Host "Installing MongoDB..." -ForegroundColor Yellow
choco install mongodb -y

# Create data directory
Write-Host "Creating MongoDB data directory..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "C:\data\db"

# Start MongoDB service
Write-Host "Starting MongoDB service..." -ForegroundColor Yellow
Start-Service MongoDB

# Set MongoDB to start automatically
Write-Host "Setting MongoDB to start automatically..." -ForegroundColor Yellow
Set-Service -Name MongoDB -StartupType Automatic

Write-Host "MongoDB installation completed!" -ForegroundColor Green
Write-Host "MongoDB is now running on mongodb://localhost:27017" -ForegroundColor Green
Write-Host "You can connect using MongoDB Compass with the connection string: mongodb://localhost:27017" -ForegroundColor Green

