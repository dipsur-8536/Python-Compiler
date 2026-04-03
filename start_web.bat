@echo off
echo ========================================
echo   Code Review Assistant - Web Interface
echo ========================================
echo.
echo Starting web server...
echo.
echo The web interface will be available at:
echo   http://localhost:8000
echo.
echo Press CTRL+C to stop the server
echo.
echo ========================================
echo.

cd /d "%~dp0"
python web/app.py

pause
