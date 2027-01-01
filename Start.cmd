@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Resumind AI
pushd "%~dp0" || goto :folder_error

echo.
echo ==========================================
echo             Resumind AI
echo ==========================================
echo.
set "VENV_PY=.venv\Scripts\python.exe"
if exist "%VENV_PY%" goto :verify_python

echo Creating the local Python environment...
py -3.12-64 -c "import sys" >nul 2>&1
if not errorlevel 1 goto :create312
py -3.11-64 -c "import sys" >nul 2>&1
if not errorlevel 1 goto :create311
python -c "import sys, struct; assert sys.version_info[:2] in ((3, 11), (3, 12)) and struct.calcsize('P') == 8" >nul 2>&1
if errorlevel 1 goto :missing_python
python -m venv .venv
if errorlevel 1 goto :failed
goto :verify_python

:create312
py -3.12-64 -m venv .venv
if errorlevel 1 goto :failed
goto :verify_python

:create311
py -3.11-64 -m venv .venv
if errorlevel 1 goto :failed

:verify_python
"%VENV_PY%" -c "import sys, struct; assert sys.version_info[:2] in ((3, 11), (3, 12)) and struct.calcsize('P') == 8" >nul 2>&1
if errorlevel 1 goto :bad_venv
echo Checking dependencies. First run requires internet and may take a few minutes.
"%VENV_PY%" -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --quiet -r requirements.txt
if errorlevel 1 goto :dependency_error

if /i "%~1"=="--setup" goto :setup_done
echo Starting Resumind AI 5.3...
"%VENV_PY%" launch.py
if errorlevel 1 goto :failed
:setup_done
popd
exit /b 0

:missing_python
echo Install 64-bit Python 3.12 (recommended) or Python 3.11 from https://www.python.org/downloads/
echo Enable the Python launcher during setup, then double-click Start.cmd again.
goto :failed

:bad_venv
echo The existing .venv is not a working 64-bit Python 3.11 or 3.12 environment.
echo Rename .venv to .venv-backup and then double-click Start.cmd again.
goto :failed

:dependency_error
echo Dependency setup failed. Check your internet connection and the error above.
echo If a DLL is missing, install the official Microsoft Visual C++ x64 Redistributable.
goto :failed

:failed
echo.
echo Startup stopped. See the message above.
pause
popd
exit /b 1

:folder_error
echo Cannot open the project directory. Extract the entire ZIP before launching.
pause
exit /b 1
