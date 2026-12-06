@echo off
setlocal
cd /d "%~dp0"
set "VP=%~dp0tools-portable\venv-win\Scripts\python.exe"
if not exist "%VP%" set "VP=%~dp0tools-portable\venv-win\bin\python.exe"
if not exist "%VP%" (
 echo ERRO: venv do FIX7 nao encontrado. Extraia na pasta principal original.
 pause
 exit /b 1
)
"%VP%" -E -s "%~dp0motion_windows.py" build
set "RC=%ERRORLEVEL%"
echo Exit code: %RC%
pause
exit /b %RC%
