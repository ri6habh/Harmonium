@echo off
rem Double-click this file to run the harmonium on Windows.
rem It keeps the console window open if anything goes wrong.
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 harmonium.py
) else (
  python harmonium.py
)
if errorlevel 1 pause
