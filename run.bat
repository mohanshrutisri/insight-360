@echo off
title INSIGHT 360 - AI Business Intelligence Platform
echo ========================================================
echo Starting INSIGHT 360 Platform...
echo ========================================================
cd /d "%~dp0"
call .venv\Scripts\activate.bat
streamlit run app\streamlit_app.py
pause
