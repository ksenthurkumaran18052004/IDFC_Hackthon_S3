@echo off
echo Starting MongoDB...
echo.

REM Create data directory if it doesn't exist
if not exist "C:\data\db" (
    echo Creating data directory...
    mkdir "C:\data\db"
)

REM Start MongoDB
echo Starting MongoDB server...
echo MongoDB will be available at: mongodb://localhost:27017
echo.
echo Press Ctrl+C to stop MongoDB
echo.

REM Start mongod (MongoDB server)
mongod --dbpath "C:\data\db"

pause

