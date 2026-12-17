[CmdletBinding()]
param([switch]$Check)
$ErrorActionPreference = 'Stop'
$name = 'CodexTimer5h'
$root = Join-Path $env:LOCALAPPDATA $name
$src = Join-Path $PSScriptRoot 'src'
$link = Join-Path ([Environment]::GetFolderPath('Desktop')) 'CodexTimer5h.lnk'
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$pythonw = Join-Path (Split-Path -Parent $python) 'pythonw.exe'
$files = @('timer.py','panel.pyw','timer.ico')
foreach ($file in $files) {
    if (!(Test-Path -LiteralPath (Join-Path $src $file) -PathType Leaf)) { throw "Missing file $file." }
}
if (!(Test-Path -LiteralPath $pythonw)) { throw 'Missing pythonw.exe.' }
& $python -I -c "import sys, tkinter, msvcrt; assert sys.version_info >= (3, 10)"
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.10 or newer with Tkinter.' }
$pkg = Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1
if (!$pkg -or !(Test-Path -LiteralPath (Join-Path $pkg.InstallLocation 'app\resources\codex.exe'))) {
    throw 'Install the Codex desktop app for Windows.'
}
$current = Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue
if ($Check) {
    if (Test-Path -LiteralPath $root) {
        foreach ($file in $files) {
            if ((Get-FileHash -LiteralPath (Join-Path $src $file)).Hash -ne (Get-FileHash -LiteralPath (Join-Path $root $file)).Hash) {
                throw "Installed file differs from the project — $file"
            }
        }
        if (!$current -or !(Test-Path -LiteralPath $link)) { throw 'Check the scheduled task and desktop shortcut.' }
        Write-Output "Installed files match. Task state is $($current.State)."
    } else { Write-Output 'Basic prerequisites are available.' }
    return
}
if ($current -or (Test-Path -LiteralPath $root) -or (Test-Path -LiteralPath $link)) {
    throw 'Existing installation, task or shortcut found. No changes made. Run .\Install.ps1 -Check'
}
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $pythonw -Argument ('-I "' + $root + '\timer.py"') -WorkingDirectory $root
$login = New-ScheduledTaskTrigger -AtLogOn -User $user
$retry = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
New-Item -ItemType Directory -Path $root | Out-Null
foreach ($file in $files) { Copy-Item -LiteralPath (Join-Path $src $file) -Destination $root }
& $python -I (Join-Path $root 'timer.py') --setup
if ($LASTEXITCODE -ne 0) { throw "Check your Plus sign-in. The incomplete installation is in $root." }
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
$shortcut.TargetPath = $pythonw
$shortcut.WorkingDirectory = $root
$shortcut.Arguments = '-I "' + $root + '\panel.pyw"'
$shortcut.IconLocation = "$root\timer.ico,0"
$shortcut.Description = 'CodexTimer5h — countdown, reminders and controls'
$shortcut.Save()
Register-ScheduledTask -TaskName $name -Action $action -Trigger @($login,$retry) -Settings $settings -Principal $principal -Description 'CodexTimer5h — check usage and send a short request after reset.' | Out-Null
Start-ScheduledTask -TaskName $name
Write-Output 'Monitoring started. Open CodexTimer5h from your desktop.'
