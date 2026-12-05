@echo off
setlocal
cd /d "%~dp0"
set "IDF_TOOLS_PATH=%~dp0workspace\idf-tools"
python driver.py setup
if errorlevel 1 exit /b 1
if not exist logs mkdir logs
call "%~dp0workspace\esp-idf\install.bat" esp32 > logs\sdk-install.log 2>&1
if errorlevel 1 (
  echo SDK installation failed. See logs\sdk-install.log
  exit /b 1
)
echo Setup completed. Run BUILD.bat.
