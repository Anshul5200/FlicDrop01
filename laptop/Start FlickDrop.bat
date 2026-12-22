@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py flickdrop.py) || (python flickdrop.py)
pause
