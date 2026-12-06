@echo off
setlocal
cd /d "%~dp0"
set "SSYN_ROOT=%~dp0"
if not exist "%SSYN_ROOT%tools-portable\venv-win\" set "SSYN_ROOT=%~dp0..\"
set "SSYN_PY=%SSYN_ROOT%tools-portable\venv-win\bin\python.exe"
if not exist "%SSYN_PY%" set "SSYN_PY=%SSYN_ROOT%tools-portable\venv-win\Scripts\python.exe"
if not exist "%SSYN_PY%" (
  echo Venv portatil existente nao encontrado. Extraia sobre a pasta principal FIX7.
  pause
  exit /b 1
)
set "PATH=%SSYN_ROOT%tools-portable\msys64\clang64\bin;%SystemRoot%\System32;%SystemRoot%"
set "PYTHONHOME="
set "PYTHONPATH="
"%SSYN_PY%" -I "%~dp0tocar_motores.py" %*
set "RC=%ERRORLEVEL%"
echo Exit code: %RC%
pause
exit /b %RC%
