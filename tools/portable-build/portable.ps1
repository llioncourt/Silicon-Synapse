param([ValidateSet('windows','linux')][string]$Kind='windows',[int]$Jobs=8,[string]$Cores='md')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$tools=Join-Path $root 'tools-portable'
$logs=Join-Path $root 'logs'
New-Item -ItemType Directory -Force -Path $tools,$logs | Out-Null
$log=Join-Path $logs ('bootstrap-'+$Kind+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.txt')
$started=$false
$stageLogs=@()
$runStamp=Get-Date -Format 'yyyyMMdd-HHmmss-fff'
function MsysStage([string]$Name,[string]$Stage,[bool]$AllowRestart=$false) {
  # Capture inside bash, not merely through PowerShell transcript, which missed pacman output.
  $relative='ssyn-'+$runStamp+'-'+$Name+'.log'
  $native=Join-Path $msys $relative
  $saved=Join-Path $logs $relative
  $script:stageLogs += @($native)
  $cmd='exec > /'+$relative+' 2>&1; /usr/bin/bash /ssyn-bootstrap-windows.sh '+$Stage
  Write-Host ('> MSYS2 stage: '+$Name+' (raw log: '+$native+')')
  & $bash --login -c $cmd
  $code=$LASTEXITCODE
  if(Test-Path -LiteralPath $native){
    Copy-Item -LiteralPath $native -Destination $saved -Force
    Get-Content -LiteralPath $saved | ForEach-Object {Write-Host $_}
  }
  else {throw "MSYS2 did not create stage log: $Name (exit $code)"}
  Write-Host "MSYS2 stage $Name exit: $code"
  if($code -ne 0 -and !$AllowRestart){throw "MSYS2 stage $Name failed (exit $code)"}
}
function Checked([string]$Exe,[string[]]$Arguments) {
  Write-Host ('> '+$Exe+' '+($Arguments -join ' '))
  & $Exe @Arguments
  if($LASTEXITCODE -ne 0){ throw "exit $LASTEXITCODE : $Exe" }
}
function Download([string]$Url,[string]$Hash,[string]$File) {
  if(Test-Path $File){if((Get-FileHash -Algorithm SHA256 -LiteralPath $File).Hash -eq $Hash){return}; throw "Existing download has wrong SHA256: $File (remove only that file to retry)"}
  $partial=$File+'.partial'
  $curl=Join-Path $env:SystemRoot 'System32\curl.exe'
  Checked $curl @('--fail','--location','--retry','3','--proto','=https','--proto-redir','=https','--output',$partial,$Url)
  if((Get-FileHash -Algorithm SHA256 -LiteralPath $partial).Hash -ne $Hash){throw "SHA256 mismatch: $partial"}
  Move-Item -LiteralPath $partial -Destination $File
}
try {
  Start-Transcript -LiteralPath $log -Force | Out-Null; $started=$true
  Write-Host 'SSYN-007B PORTABLE FIX4 - direct mirrors and retry enabled'
  if($Jobs -lt 1 -or $Cores -notmatch '^(all|[a-z0-9]+(;[a-z0-9]+)*)$'){throw 'Invalid Jobs/Cores'}
  if($root -notmatch '^[A-Za-z]:\\[A-Za-z0-9_\\.-]+$'){throw 'MSYS2 requires a simple ASCII project path. Extract to C:\01\SSYN-007B-PORTABLE (no spaces).'}
  $env:PATH="$env:SystemRoot\System32;$env:SystemRoot"
  foreach($n in @('PYTHONHOME','PYTHONPATH','VIRTUAL_ENV','CC','CXX','CFLAGS','CXXFLAGS','LDFLAGS','CMAKE_PREFIX_PATH','CMAKE_TOOLCHAIN_FILE','CMAKE_GENERATOR','INCLUDE','LIB','LIBPATH','MSYSTEM','MSYS2_PATH_TYPE','GIT_DIR','GIT_WORK_TREE','GIT_CONFIG','GIT_CONFIG_GLOBAL','GIT_CONFIG_SYSTEM','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS','GIT_SSH','GIT_SSH_COMMAND','GIT_EXEC_PATH','BASH_ENV','ENV','PKG_CONFIG_PATH','PKG_CONFIG_LIBDIR','SDKROOT')){Remove-Item "Env:$n" -ErrorAction SilentlyContinue}
  if($Kind -eq 'windows') {
    $archive=Join-Path $tools 'msys2-base-x86_64-20261120.tar.xz'
    $msys=Join-Path $tools 'msys64';$bash=Join-Path $msys 'usr\bin\bash.exe'
    if(!(Test-Path $bash)){
      if(Test-Path $msys){throw "Incomplete MSYS2 extraction: $msys. Rename that directory and retry."}
      Download 'https://github.com/msys2/msys2-installer/releases/download/2026-11-20/msys2-base-x86_64-20261120.tar.xz' 'bd267f65e3656706d5e3b27d4f7d6c498e8ee3a54fcc3be200b7079bfc01f74a' $archive
      Checked (Join-Path $env:SystemRoot 'System32\tar.exe') @('-xf',$archive,'-C',$tools)
      if(!(Test-Path $bash)){throw 'MSYS2 archive layout unexpected'}
    }
    $env:MSYSTEM='CLANG64';$env:MSYS2_PATH_TYPE='strict';$env:CHERE_INVOKING='1'
    $env:HOME='/home/ssyn';$env:GIT_CONFIG_NOSYSTEM='1'
    $env:PATH="$msys\clang64\bin;$msys\usr\bin;$env:SystemRoot\System32;$env:SystemRoot"
    Copy-Item -LiteralPath (Join-Path $root 'bootstrap_windows.sh') -Destination (Join-Path $msys 'ssyn-bootstrap-windows.sh') -Force
    $marker=Join-Path $msys 'ssyn-portable-ready-v4'
    if(!(Test-Path $marker)){
      Checked $bash @('--login','-c','true')
      # A core runtime update may terminate the first shell; the second must succeed.
      MsysStage 'upgrade-first' 'upgrade' $true
      MsysStage 'upgrade-final' 'upgrade'
      MsysStage 'install' 'install'
      MsysStage 'verify' 'verify'
      Set-Content -LiteralPath $marker -Value 'ready' -Encoding ASCII
    } else {
      MsysStage 'verify' 'verify'
    }
    $env:HOME=Join-Path $tools 'home';$env:USERPROFILE=$env:HOME
    $env:APPDATA=Join-Path $env:HOME 'appdata';$env:LOCALAPPDATA=Join-Path $env:HOME 'localappdata'
    $env:TEMP=Join-Path $tools 'tmp';$env:TMP=$env:TEMP
    New-Item -ItemType Directory -Force -Path $env:HOME,$env:APPDATA,$env:LOCALAPPDATA,$env:TEMP | Out-Null
    $env:GIT_CONFIG_GLOBAL=Join-Path $env:HOME 'gitconfig'
    $env:SSYN_PORTABLE_ROOT=$msys
    $python=Join-Path $msys 'clang64\bin\python.exe';$venv=Join-Path $tools 'venv-win'
    if(!(Test-Path $python)){throw 'Portable Python missing'}
    if(!(Test-Path (Join-Path $venv 'pyvenv.cfg'))){Checked $python @('-m','venv','--without-pip',$venv)}
    $vp=@((Join-Path $venv 'Scripts\python.exe'),(Join-Path $venv 'bin\python.exe')) | Where-Object {Test-Path $_} | Select-Object -First 1
    if(!$vp){throw 'Local venv Python missing'}
    Checked $vp @('-I',(Join-Path $root 'build_local.py'),'windows','--jobs',"$Jobs",'--cores',$Cores)
  } else {
    $wsl=Join-Path $env:SystemRoot 'System32\wsl.exe'
    if(!(Test-Path $wsl)){throw 'WSL2 OS feature is required; no automatic system installation performed.'}
    $id=([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::UTF8.GetBytes($root.ToLowerInvariant())))).Replace('-','').Substring(0,12)
    $distro='SSYN007B-'+$id; $install=Join-Path $tools 'wsl-root';$owner=Join-Path $tools 'wsl-owner.txt'
    $distros=((& $wsl --list --quiet) -join "`n").Replace([string][char]0,'').Split("`n") | ForEach-Object {$_.Trim()}
    if($distros -contains $distro){if(!(Test-Path $owner) -or (Get-Content $owner -Raw).Trim() -ne $distro){throw 'WSL name collision; refusing to touch existing distro'}}
    else {
      if(Test-Path $install){throw 'WSL root exists without registration; refusing to overwrite'}
      $archive=Join-Path $tools 'ubuntu-noble-wsl-amd64-wsl.rootfs.tar.gz'
      Download 'https://cloud-images.ubuntu.com/wsl/releases/noble/current/ubuntu-noble-wsl-amd64-wsl.rootfs.tar.gz' '8251e27ffff381a4af5f41dcb94d867de3e0d9774a9241908ab34555d99315ea' $archive
      New-Item -ItemType Directory -Path $install | Out-Null
      Checked $wsl @('--import',$distro,$install,$archive,'--version','2')
      Set-Content -LiteralPath $owner -Value $distro -Encoding ASCII
    }
    $linuxRoot=((& $wsl -d $distro -u root --exec wslpath -a $root) -join '').Replace([string][char]0,'').Trim()
    if($LASTEXITCODE -ne 0 -or !$linuxRoot.StartsWith('/')){throw 'Could not translate project path'}
    Checked $wsl @('-d',$distro,'-u','root','--exec','/bin/bash',"$linuxRoot/bootstrap_linux.sh",$linuxRoot,"$Jobs",$Cores)
  }
  Write-Host 'Build completed.'
  $rc=0
} catch { Write-Host ($_ | Out-String); $rc=1 }
finally { if($started){Stop-Transcript | Out-Null} }
if($rc -ne 0){
  $errzip=Join-Path $root ('ENVIAR_ARES_'+$Kind.ToUpperInvariant()+'_BOOTSTRAP_ERRO.zip')
  $include=@($log)+@($stageLogs | Where-Object {Test-Path -LiteralPath $_})
  Compress-Archive -LiteralPath $include -DestinationPath $errzip -Force
  Write-Host "SEND BOOTSTRAP LOG: $errzip"
}
exit $rc
