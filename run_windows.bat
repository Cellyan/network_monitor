@echo off
setlocal

cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=py -3"
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set "PYTHON=python"
    ) else (
        echo Python 3 was not found. Install Python 3.11 or newer and try again.
        pause
        exit /b 1
    )
)

set "NPM_CMD="
if exist "%ProgramFiles%\nodejs\npm.cmd" (
    set "NPM_CMD=%ProgramFiles%\nodejs\npm.cmd"
) else if exist "%ProgramFiles(x86)%\nodejs\npm.cmd" (
    set "NPM_CMD=%ProgramFiles(x86)%\nodejs\npm.cmd"
) else (
    for /f "delims=" %%I in ('where npm.cmd 2^>nul') do (
        if not defined NPM_CMD set "NPM_CMD=%%I"
    )
)

if not defined NPM_CMD (
    echo npm was not found.
    echo.
    echo npm is installed with Node.js. Install Node.js LTS, then close this window
    echo and run run_windows.bat again.
    echo.
    echo Recommended options:
    echo   1. Download Node.js LTS from https://nodejs.org/
    echo   2. Or run this in PowerShell:
    echo      winget install OpenJS.NodeJS.LTS
    echo.
    pause
    exit /b 1
)

echo Using npm: %NPM_CMD%

if not exist "backend\.venv\Scripts\python.exe" (
    echo Creating backend Python virtual environment...
    %PYTHON% -m venv backend\.venv
    if not %errorlevel%==0 (
        echo Failed to create the backend virtual environment.
        pause
        exit /b 1
    )
)

echo Installing backend dependencies...
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if not %errorlevel%==0 (
    echo Failed to install backend dependencies.
    pause
    exit /b 1
)

if exist "frontend\node_modules" if not exist "frontend\node_modules\.bin\vite.cmd" (
    echo Removing incomplete frontend dependencies...
    rmdir /s /q "frontend\node_modules"
)

if not exist "frontend\node_modules\.bin\vite.cmd" (
    echo Installing frontend dependencies...
    pushd frontend
    call "%NPM_CMD%" install
    set "NPM_STATUS=%errorlevel%"
    popd
    if not "%NPM_STATUS%"=="0" (
        echo Failed to install frontend dependencies.
        pause
        exit /b 1
    )
)

echo.
echo Starting Lab Network Equipment Dashboard...
echo.
echo Open this PC's local network address from other PCs:
echo   http://THIS_PC_IP:5173
echo.
echo To find THIS_PC_IP, run ipconfig and look for the IPv4 Address on your LAN adapter.
echo The backend stays local to this PC on port 8000; the frontend proxies API calls to it.
echo.

start "Lab Network Dashboard API" /D "%~dp0backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
start "Lab Network Dashboard Frontend" /D "%~dp0frontend" cmd /k call "%NPM_CMD%" run dev

echo Started backend and frontend windows.
pause
