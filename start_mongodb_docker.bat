@echo off
echo Starting MongoDB with Docker...
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Docker is not installed. Please install Docker Desktop first.
    echo Download from: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM Start MongoDB container
echo Starting MongoDB container...
docker run -d --name mongodb-banking -p 27017:27017 -e MONGO_INITDB_DATABASE=banking_cx mongo:latest

echo.
echo MongoDB is now running!
echo Connection String: mongodb://localhost:27017
echo Database: banking_cx
echo.
echo You can now connect using MongoDB Compass with:
echo mongodb://localhost:27017
echo.
pause
