@echo off
title HR CV Intelligence & Rearrangement Dashboard
echo ========================================================
echo   Starting HR CV Intelligence & Rearrangement Dashboard
echo ========================================================
echo.
echo Installing dependencies if needed...
python -m pip install -r requirements.txt --quiet
echo.
echo Launching server at http://127.0.0.1:8000
echo Open your web browser to: http://127.0.0.1:8000
echo.
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
pause
