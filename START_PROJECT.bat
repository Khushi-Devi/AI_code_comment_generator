@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   JOVAC Studio - AI Code Comment Generator
echo ============================================

if exist ".venv\Scripts\activate.bat" (
    call ".venv\Scripts\activate.bat"
)

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    pause
    exit /b 1
)

echo [INFO] Starting Flask server on http://127.0.0.1:5000 ...
echo [INFO] Ensure Ollama is running locally with model qwen2.5-coder:3b
echo        If missing, run: ollama pull qwen2.5-coder:3b
echo.
start "" "http://127.0.0.1:5000"
python run.py
endlocal
