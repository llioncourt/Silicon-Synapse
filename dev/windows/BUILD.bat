@echo off
setlocal
cd /d "%~dp0"
set "IDF_TOOLS_PATH=%~dp0workspace\idf-tools"
if not exist logs mkdir logs
if not exist "%~dp0workspace\esp-idf\export.bat" (
  echo Run SETUP.bat first.
  exit /b 1
)
call "%~dp0workspace\esp-idf\export.bat" > logs\sdk-export.log 2>&1
if errorlevel 1 exit /b 1
set "IDF_PATH=%~dp0workspace\esp-idf"
python driver.py build %*
exit /b %errorlevel%
