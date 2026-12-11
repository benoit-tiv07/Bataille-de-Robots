@echo off
cd /d "%~dp0"
python main.py 2
if errorlevel 1 pause
