@echo off
setlocal EnableExtensions DisableDelayedExpansion
title WVS Economic Benchmark
set "APP=%~dp0WVS Economic Benchmark.app\Contents\Resources\benchmark.py"
if not exist "%APP%" (
    echo Extract the entire ZIP before launching. Keep the .app folder next to this file.
    pause
    exit /b 1
)
py -3 -I -c "import sys;sys.exit(sys.version_info<(3,9))" >nul 2>&1
if not errorlevel 1 goto usepy
python -I -c "import sys;sys.exit(sys.version_info<(3,9))" >nul 2>&1
if not errorlevel 1 goto usepython
echo Install Python 3.9 or later from https://www.python.org/downloads/windows/
echo Include the Python launcher or add Python to PATH. Then open this file again.
pause
exit /b 1
:usepy
set "RUN=py -3"
goto startapp
:usepython
set "RUN=python"
:startapp
echo Keep this window open. If the browser does not open, use the address below.
%RUN% -E -s -B -X utf8 "%APP%"
if errorlevel 1 pause
