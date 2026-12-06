@echo off
REM Double-click to start the Reserving Stock web app
cd /d "%~dp0"
where python >nul 2>nul && (python app.py) || (py app.py)
pause
