param([Parameter(Mandatory=$true)][string]$MapName,[Parameter(Mandatory=$true)][string]$ReadyFile,[Parameter(Mandatory=$true)][string]$StopFile)
# Only real sensor observations. No XInput, keyboard, mouse or game-memory access.
$ErrorActionPreference='Stop'
$gyro=$null;$accel=$null;$mm=$null;$view=$null;$oldG=$null;$oldA=$null
$count=0;$seq=0;$lastG='';$lastA='';$lastPrint=-1;$rc=1
try {
 Add-Type -AssemblyName System.Runtime.WindowsRuntime
 $gt=[Windows.Devices.Sensors.Gyrometer,Windows.Devices.Sensors,ContentType=WindowsRuntime]
 $at=[Windows.Devices.Sensors.Accelerometer,Windows.Devices.Sensors,ContentType=WindowsRuntime]
 $gyro=$gt::GetDefault();$accel=$at::GetDefault()
 if($null -eq $gyro -or $null -eq $accel){throw 'Gyrometer or accelerometer unavailable'}
 $oldG=$gyro.ReportInterval;$oldA=$accel.ReportInterval
 $gyro.ReportInterval=[uint32][Math]::Max(10,[int]$gyro.MinimumReportInterval)
 $accel.ReportInterval=[uint32][Math]::Max(10,[int]$accel.MinimumReportInterval)
 $mm=[System.IO.MemoryMappedFiles.MemoryMappedFile]::CreateNew($MapName,32)
 $view=$mm.CreateViewAccessor(0,32)
 $watch=[Diagnostics.Stopwatch]::StartNew()
 Write-Output "SENSE NATIVE MOTION: gyro $($gyro.ReportInterval) ms, accel $($accel.ReportInterval) ms"
 while(!(Test-Path -LiteralPath $StopFile)) {
  $g=$gyro.GetCurrentReading();$a=$accel.GetCurrentReading()
  if($null -ne $g -and $null -ne $a){
   $gs=$g.Timestamp.ToString('o');$as=$a.Timestamp.ToString('o')
   $now=[DateTimeOffset]::UtcNow
   $ageG=($now-$g.Timestamp).TotalMilliseconds;$ageA=($now-$a.Timestamp).TotalMilliseconds
   if($gs -ne $lastG -and $as -ne $lastA -and $ageG -ge -50 -and $ageA -ge -50 -and $ageG -le 200 -and $ageA -le 200){
    $lastG=$gs;$lastA=$as
    $seq+=2;if($seq -gt 2000000000){$seq=2}
    $view.Write([long]0,[int]($seq-1));[Threading.Thread]::MemoryBarrier()
    $view.Write([long]4,[int]0x534e4d31);$view.Write([long]8,[int][Environment]::TickCount)
    $view.Write([long]12,[int][Math]::Round($g.AngularVelocityZ*1000))
    $view.Write([long]16,[int][Math]::Round($a.AccelerationX*1000))
    $view.Write([long]20,[int][Math]::Round($a.AccelerationY*1000))
    $view.Write([long]24,[int][Math]::Round($a.AccelerationZ*1000))
    $view.Write([long]28,[int]1);[Threading.Thread]::MemoryBarrier();$view.Write([long]0,[int]$seq)
    $count++
    if($count -eq 1){[IO.File]::WriteAllText($ReadyFile,'READY')}
   }
  }
  $sec=[int][Math]::Floor($watch.Elapsed.TotalSeconds)
  if($sec -ne $lastPrint){$lastPrint=$sec;Write-Output ('{0}s | samples {1} | rate {2:N1} Hz' -f $sec,$count,($count/[Math]::Max(.001,$watch.Elapsed.TotalSeconds)))}
  if($count -eq 0 -and $watch.Elapsed.TotalSeconds -gt 10){throw 'No fresh paired sensor samples in 10 seconds'}
  Start-Sleep -Milliseconds 1
 }
 $rc=0
}catch{Write-Output ('ERROR '+($_|Out-String))}
finally{
 if($view){try{$view.Write([long]28,[int]0)}catch{};$view.Dispose()};if($mm){$mm.Dispose()}
 if($gyro -and $null -ne $oldG){try{$gyro.ReportInterval=$oldG}catch{}}
 if($accel -and $null -ne $oldA){try{$accel.ReportInterval=$oldA}catch{}}
 Write-Output "Sensor provider closed, samples $count, exit $rc"
}
exit $rc
