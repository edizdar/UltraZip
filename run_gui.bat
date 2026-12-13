@echo off
cd /d "%~dp0"
python "%~dp0main.py" --gui
if errorlevel 1 pause
