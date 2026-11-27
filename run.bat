@echo off
title INSIGHT 360 - AI Business Intelligence Platform
echo ========================================================
echo INSIGHT 360: AI-Powered BI & Customer Analytics Platform
echo ========================================================
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo [FIRST-TIME SETUP] Creating virtual environment (.venv)...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    echo [FIRST-TIME SETUP] Installing dependencies from requirements.txt...
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    echo [FIRST-TIME SETUP] Setup completed successfully!
) else (
    call .venv\Scripts\activate.bat
)

echo.
echo [STARTING] Launching Insight 360 Platform in your browser...
echo App URL: http://localhost:8501
echo.
streamlit run app\streamlit_app.py
pause
