# MongoDB Manual Installation Script
Write-Host "Installing MongoDB Community Edition..." -ForegroundColor Green

# Download MongoDB Community Server
$mongodbUrl = "https://fastdl.mongodb.org/windows/mongodb-windows-x86_64-7.0.5-signed.msi"
$installerPath = "$env:TEMP\mongodb-installer.msi"

Write-Host "Downloading MongoDB installer..." -ForegroundColor Yellow
try {
    Invoke-WebRequest -Uri $mongodbUrl -OutFile $installerPath
    Write-Host "Download completed!" -ForegroundColor Green
} catch {
    Write-Host "Download failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Install MongoDB
Write-Host "Installing MongoDB..." -ForegroundColor Yellow
try {
    Start-Process msiexec.exe -Wait -ArgumentList "/i `"$installerPath`" /quiet /norestart"
    Write-Host "Installation completed!" -ForegroundColor Green
} catch {
    Write-Host "Installation failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Create data directory
$dataDir = "C:\data\db"
if (!(Test-Path $dataDir)) {
    New-Item -ItemType Directory -Path $dataDir -Force
    Write-Host "Created data directory: $dataDir" -ForegroundColor Green
}

# Start MongoDB service
Write-Host "Starting MongoDB service..." -ForegroundColor Yellow
try {
    Start-Service MongoDB
    Write-Host "MongoDB service started successfully!" -ForegroundColor Green
} catch {
    Write-Host "Failed to start service: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "You may need to start it manually or run as Administrator" -ForegroundColor Yellow
}

Write-Host "MongoDB installation completed!" -ForegroundColor Green
Write-Host "Connection string: mongodb://localhost:27017" -ForegroundColor Cyan
Write-Host "Data directory: $dataDir" -ForegroundColor Cyan



