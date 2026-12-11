@echo off
cd /d "%~dp0"
python main.py 1
if errorlevel 1 pause
