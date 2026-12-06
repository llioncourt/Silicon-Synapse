@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0ares.exe" (
  echo Missing ares.exe. Extract the Windows package first.
  pause
  exit /b 1
)
set "PATH=%SystemRoot%\System32;%SystemRoot%"
set "ARES_SYNAPSE=1"
set "ARES_SYNAPSE_TRACE_ONLY=1"
set "ARES_SYNAPSE_XINPUT="
if not exist "%~dp0logs" mkdir "%~dp0logs"
"%~dp0ares.exe" --settings-file "%~dp0settings-trace.bml" --system "Mega Drive" --no-file-prompt "%~dp0Silicon-Synapse-Rumble-Probe.bin" > "%~dp0logs\trace.log" 2>&1
set "RC=%ERRORLEVEL%"
echo Exit code: %RC%
if not "%RC%"=="0" pause
exit /b %RC%
