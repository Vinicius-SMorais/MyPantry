@echo off
cd /d "%~dp0"
call setup_env.bat
if errorlevel 1 ( pause & exit /b 1 )
python main.py
