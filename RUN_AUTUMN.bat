@echo off
cd /d "%~dp0"
python main.py
if errorlevel 1 (
  echo.
  echo Autumn could not start. First install requirements with:
  echo   python -m pip install -r requirements.txt
  echo.
  pause
)
