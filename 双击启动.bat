@echo off
pushd "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "main_gui.py"
    exit /b 0
)
if exist "D:\SoftInstall\Python\pythonw.exe" (
    start "" "D:\SoftInstall\Python\pythonw.exe" "main_gui.py"
    exit /b 0
)
python "main_gui.py"
if %errorlevel% neq 0 (
    echo Failed to launch GUI. Please check Python/PyQt5/requests/openpyxl.
    pause
)
