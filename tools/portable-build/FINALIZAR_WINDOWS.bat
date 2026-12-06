@echo off
setlocal
cd /d "%~dp0"
set "SSYN_ROOT=%~dp0tools-portable"
set "SSYN_PY=%SSYN_ROOT%\venv-win\bin\python.exe"
if not exist "%SSYN_PY%" set "SSYN_PY=%SSYN_ROOT%\venv-win\Scripts\python.exe"
if not exist "%SSYN_PY%" (
  echo Existing portable Python venv not found. Extract this ZIP over the FIX7 build folder.
  pause
  exit /b 1
)
set "PATH=%SSYN_ROOT%\msys64\clang64\bin;%SystemRoot%\System32;%SystemRoot%"
set "PYTHONHOME="
set "PYTHONPATH="
"%SSYN_PY%" -I "%~dp0finalizar_windows.py"
set "RC=%ERRORLEVEL%"
echo Exit code: %RC%
pause
exit /b %RC%
