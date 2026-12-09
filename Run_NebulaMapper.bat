@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "nebula_python=python"
if exist ".venv\Scripts\python.exe" set "nebula_python=.venv\Scripts\python.exe"
if /i "%~1"=="--setup" (
    "%nebula_python%" -m pip install -e .
) else if /i "%~1"=="--build-rust" (
    "%nebula_python%" scripts\build_native.py
) else (
    "%nebula_python%" scripts\webui.py %*
)
set "nebula_status=%errorlevel%"
if not "%nebula_status%"=="0" if "%~1"=="" pause
popd
exit /b %nebula_status%
