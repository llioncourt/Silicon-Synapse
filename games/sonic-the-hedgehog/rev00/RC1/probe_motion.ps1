# Read-only Windows sensor API test. No keyboard injection, motor API,
# device-driver changes, installation, persistent process or network.
$ErrorActionPreference = 'Stop'
$dir = Join-Path $PSScriptRoot 'logs'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$meta = [ordered]@{ version='Sense Native Motion Probe 1'; duration_s=12; os=[System.Environment]::OSVersion.VersionString; sensors=[ordered]@{}; samples=0; error=$null }
$devices = @{}
$rows = New-Object 'System.Collections.Generic.List[object]'
function Init-Sensor($name,$type) {
    try {
        $sensor = $type::GetDefault()
        if ($null -eq $sensor) { $meta.sensors[$name] = @{status='NOT_EXPOSED'}; return }
        $old = [uint32]$sensor.ReportInterval
        $ms = [uint32][Math]::Max(16,[int]$sensor.MinimumReportInterval)
        $sensor.ReportInterval = $ms
        $devices[$name] = @{sensor=$sensor;old=$old}
        $meta.sensors[$name] = @{status='OPEN'; minimum_ms=[int]$sensor.MinimumReportInterval; requested_ms=[int]$ms; actual_ms=[int]$sensor.ReportInterval; reading_count=0; unique_timestamps=0; errors=0}
        Write-Host "$name OPEN, minimum interval $($sensor.MinimumReportInterval) ms"
    } catch { $meta.sensors[$name] = @{status='ERROR'; message=$_.Exception.Message}; Write-Host "$name ERROR: $($_.Exception.Message)" }
}
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $gt = [Windows.Devices.Sensors.Gyrometer,Windows.Devices.Sensors,ContentType=WindowsRuntime]
    $at = [Windows.Devices.Sensors.Accelerometer,Windows.Devices.Sensors,ContentType=WindowsRuntime]
    $it = [Windows.Devices.Sensors.Inclinometer,Windows.Devices.Sensors,ContentType=WindowsRuntime]
    Init-Sensor 'gyro' $gt
    Init-Sensor 'accel' $at
    Init-Sensor 'tilt' $it
    if ($devices.Count -eq 0) { throw 'No Windows motion sensor exposed. Check OEM sensor driver; do not install or change it during this probe.' }
    $seen=@{}; foreach ($name in $devices.Keys) { $seen[$name]=New-Object 'System.Collections.Generic.HashSet[string]' }
    Write-Host 'Hold still briefly, then slowly tilt left/right and return to center. No vigorous shaking.'
    $sw=[Diagnostics.Stopwatch]::StartNew()
    $last=-1
    while($sw.Elapsed.TotalSeconds -lt 12) {
        $row=[ordered]@{ms=[int]$sw.ElapsedMilliseconds;gyro_timestamp='';gx='';gy='';gz='';accel_timestamp='';ax='';ay='';az='';tilt_timestamp='';pitch='';roll='';yaw=''}
        foreach($name in $devices.Keys) {
            try {
                $r=$devices[$name].sensor.GetCurrentReading()
                if ($null -eq $r) { continue }
                $ts=$r.Timestamp.ToString('o'); $row["${name}_timestamp"]=$ts
                [void]$seen[$name].Add($ts); $meta.sensors[$name].reading_count++
                switch($name) {
                    gyro {$row.gx=$r.AngularVelocityX;$row.gy=$r.AngularVelocityY;$row.gz=$r.AngularVelocityZ}
                    accel {$row.ax=$r.AccelerationX;$row.ay=$r.AccelerationY;$row.az=$r.AccelerationZ}
                    tilt {$row.pitch=$r.PitchDegrees;$row.roll=$r.RollDegrees;$row.yaw=$r.YawDegrees}
                }
            } catch { $meta.sensors[$name].errors++ }
        }
        $rows.Add([pscustomobject]$row)
        $sec=[int][Math]::Floor($sw.Elapsed.TotalSeconds)
        if($sec -ne $last){$last=$sec;Write-Host ('{0,2}s GYRO {1} {2} {3} | ACC {4} {5} {6} | TILT {7} {8}' -f $sec,$row.gx,$row.gy,$row.gz,$row.ax,$row.ay,$row.az,$row.pitch,$row.roll)}
        Start-Sleep -Milliseconds 16
    }
    foreach($name in $devices.Keys){$meta.sensors[$name].unique_timestamps=$seen[$name].Count}
} catch { $meta.error=$_.Exception.Message; Write-Host "ERROR: $($meta.error)" }
finally {
    foreach($name in $devices.Keys){try{$devices[$name].sensor.ReportInterval=$devices[$name].old}catch{}}
    $meta.samples=$rows.Count
    $meta | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 (Join-Path $dir 'sense-motion-probe.json')
    if($rows.Count -gt 0){$rows | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $dir 'sense-motion-samples.csv')}else{'ms,gyro_timestamp,gx,gy,gz,accel_timestamp,ax,ay,az,tilt_timestamp,pitch,roll,yaw' | Set-Content -Encoding UTF8 (Join-Path $dir 'sense-motion-samples.csv')}
    Write-Host ($meta | ConvertTo-Json -Depth 6)
}
if($meta.error){exit 1};if(-not ($meta.sensors.Values | Where-Object {$_.status -eq 'OPEN' -and $_.unique_timestamps -gt 1})){exit 2};exit 0
