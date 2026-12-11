@echo off
setlocal
pushd "%~dp0" || exit /b 1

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

%BOOTSTRAP% -c "import sys; raise SystemExit(sys.version_info < (3, 9))"
if errorlevel 1 (
  echo Python 3.9 or newer is required. Install a supported version, then try again.
  pause
  exit /b 1
)

set "EDITOR_PYTHON=.venv\Scripts\python.exe"
if not exist "%EDITOR_PYTHON%" (
  echo First run: creating the editor's private Python environment...
  %BOOTSTRAP% -m venv .venv
  if errorlevel 1 goto setup_failed
)

"%EDITOR_PYTHON%" -c "import unicorn, PIL" >nul 2>nul
if errorlevel 1 (
  echo First run: installing the editor's Python packages into .venv...
  "%EDITOR_PYTHON%" -m pip install --quiet unicorn Pillow
  if errorlevel 1 goto setup_failed
)

echo Starting the editor. Leave this window open while you use it; close it to quit.
"%EDITOR_PYTHON%" -B geeboon_editor.py %*
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%

:setup_failed
echo Setup failed. Check your internet connection and try again.
pause
popd
exit /b 1
