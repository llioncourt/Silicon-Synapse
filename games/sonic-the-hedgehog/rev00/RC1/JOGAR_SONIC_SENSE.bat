@echo off
setlocal
cd /d "%~dp0"
set "ARES=%~dp0ares_sf_windows\ares.exe"
if not exist "%ARES%" set "ARES=%~dp0ares.exe"
if not exist "%ARES%" set "ARES=%~dp0..\ares_sf_windows\ares.exe"
if not exist "%ARES%" (
  echo ERRO: ares.exe FIX7 nao encontrado. Extraia na pasta principal do projeto.
  pause
  exit /b 1
)
set "ROM=%~dp0Sonic-The-Hedgehog-Sense-Native-RC1.md"
if not exist "%ROM%" (
  echo ERRO: ROM modificada nao encontrada.
  pause
  exit /b 1
)
if not exist "%~dp0logs" mkdir "%~dp0logs"
set "ARES_SYNAPSE=1"
set "ARES_SYNAPSE_XINPUT=0"
set "ARES_SYNAPSE_TRACE_ONLY="
set "MODE=real"
if /i "%~1"=="--trace" (
  set "ARES_SYNAPSE_TRACE_ONLY=1"
  set "MODE=trace"
)
if defined SystemRoot set "PATH=%SystemRoot%\System32;%SystemRoot%"
set "LOG=%~dp0logs\sonic-%MODE%.log"
for %%F in ("%ARES%") do set "ARESDIR=%%~dpF"
pushd "%ARESDIR%"
echo SILICON SENSE NATIVE - SONIC RC1
 echo Modo: %MODE%. Somente o cartucho envia comandos DB9.
 echo Log: %LOG%
 echo Jogue normalmente. Feche ares para visualizar os eventos registrados.
start "" /wait "%ARES%" --settings-file "%~dp0settings-sense-sonic.bml" --system "Mega Drive" --no-file-prompt "%ROM%" > "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
popd
echo.
echo === Eventos Sense Native (legacy Synapse backend) ===
findstr /L /C:"[Synapse]" "%LOG%"
echo Exit code: %RC%
echo Log completo: %LOG%
pause
exit /b %RC%
