@echo off
chcp 65001 >nul
title MEGA Bomb Detector
color 0C

echo ========================================
echo   MEGA Bomb Detector
echo ========================================
echo.

:: Switch to script's directory
cd /d "%~dp0"

:: Check if file exists
if not exist "mega_bomb_detector.py" (
    echo [Error] Cannot find mega_bomb_detector.py
    echo [Hint] Please ensure file exists in: %CD%\
    pause
    exit /b 1
)

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [Error] Python not installed or not in PATH
    pause
    exit /b 1
)

:: Start program
python mega_bomb_detector.py

if errorlevel 1 (
    echo.
    echo [Error] Program exited with error
    pause
)
