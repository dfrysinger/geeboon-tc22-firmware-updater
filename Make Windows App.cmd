@echo off
setlocal
pushd "%~dp0" || exit /b 1

where dotnet >nul 2>nul
if errorlevel 1 (
  echo The .NET 8 SDK or newer is required to build the Windows app.
  echo Download it from https://dotnet.microsoft.com/download
  pause
  exit /b 1
)

set "OUTPUT=%CD%\TC22 Firmware Tool"
echo Building TC22 Firmware Tool...
dotnet publish "windows\TC22FirmwareTool\TC22FirmwareTool.csproj" ^
  --configuration Release ^
  --runtime win-x64 ^
  --self-contained true ^
  --output "%OUTPUT%"
if errorlevel 1 (
  echo.
  echo The app build failed.
  pause
  exit /b 1
)

echo.
echo Built: %OUTPUT%\TC22 Firmware Tool.exe
start "" explorer.exe /select,"%OUTPUT%\TC22 Firmware Tool.exe"
popd
