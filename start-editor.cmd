@echo off
setlocal
pushd "%~dp0" || exit /b 1

if not defined LOCALAPPDATA (
  echo Windows did not provide a Local App Data folder.
  exit /b 1
)

set "BOOTSTRAP="
where py >nul 2>nul && set "BOOTSTRAP=py -3"
if not defined BOOTSTRAP (
  where python >nul 2>nul && set "BOOTSTRAP=python"
)
if not defined BOOTSTRAP (
  echo Python 3.9 or newer is required. Install Python, then try again.
  pause
  exit /b 1
)

%BOOTSTRAP% -B -c "import sys; raise SystemExit(sys.version_info < (3, 9))"
if errorlevel 1 (
  echo Python 3.9 or newer is required. Install a supported version, then try again.
  pause
  exit /b 1
)

set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHON_DIR=%LOCALAPPDATA%\TC22 Firmware Tool\Python"
set "EDITOR_PYTHON=%PYTHON_DIR%\Scripts\python.exe"
if not exist "%EDITOR_PYTHON%" (
  echo First run: creating the editor's private Python environment...
  %BOOTSTRAP% -B -m venv "%PYTHON_DIR%"
  if errorlevel 1 goto setup_failed
)

"%EDITOR_PYTHON%" -B -c "import unicorn, PIL" >nul 2>nul
if errorlevel 1 (
  echo First run: installing the editor's Python packages...
  "%EDITOR_PYTHON%" -B -m pip install --quiet unicorn Pillow
  if errorlevel 1 goto setup_failed
)

echo Starting the editor. Leave this window open while you use it; close it to quit.
"%EDITOR_PYTHON%" -B tc22_editor.py %*
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%

:setup_failed
echo Setup failed. Check your internet connection and try again.
pause
popd
exit /b 1
