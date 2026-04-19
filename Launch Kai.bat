@echo off
title Kai — AI Assistant
cd /d "%~dp0"

echo.
echo  Starting Kai...
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python not found.
    echo  Please install Python 3.9+ from https://python.org
    echo  Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)

python launch_kai.py
if errorlevel 1 (
    echo.
    echo  Kai exited with an error. See above for details.
    pause
)
