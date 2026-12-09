@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "nebula_python=python"
if exist ".venv\Scripts\python.exe" set "nebula_python=.venv\Scripts\python.exe"
if "%~1"=="" (
    "%nebula_python%" scripts\training_menu.py
) else (
    "%nebula_python%" scripts\train.py %*
)
set "nebula_status=%errorlevel%"
if "%~1"=="" pause
popd
exit /b %nebula_status%
