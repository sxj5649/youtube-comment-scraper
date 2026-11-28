@echo off
pushd "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "main_gui.py"
    exit /b 0
)
python "main_gui.py"
if %errorlevel% neq 0 (
    echo Failed to launch GUI. Please check Python and requirements.txt.
    pause
)
