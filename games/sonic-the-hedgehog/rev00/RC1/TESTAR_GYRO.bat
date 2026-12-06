@echo off
setlocal
cd /d "%~dp0"
if not exist logs mkdir logs
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0probe_motion.ps1"
set "RC=%ERRORLEVEL%"
echo Exit code: %RC%
echo Envie logs\sense-motion-probe.json e logs\sense-motion-samples.csv.
pause
exit /b %RC%
