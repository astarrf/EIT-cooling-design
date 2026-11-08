@echo off
setlocal
set "APP_DIR=%~dp0Optical-Layout-Designer"
if not exist "%APP_DIR%\.venv\Scripts\python.exe" (
    echo The Optical Layout Designer environment is missing.
    echo Expected: %APP_DIR%\.venv\Scripts\python.exe
    pause
    exit /b 1
)
cd /d "%APP_DIR%"
set "MPLCONFIGDIR=%~dp0.runtime-cache\matplotlib"
if not exist "%MPLCONFIGDIR%" mkdir "%MPLCONFIGDIR%"
"%APP_DIR%\.venv\Scripts\python.exe" "%APP_DIR%\run.py" %*
set "APP_EXIT=%ERRORLEVEL%"
if not "%APP_EXIT%"=="0" (
    echo Optical Layout Designer exited with error %APP_EXIT%.
    pause
)
exit /b %APP_EXIT%
