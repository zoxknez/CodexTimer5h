@echo off
setlocal
if exist "%LOCALAPPDATA%\CodexTimer5h\panel.pyw" (
    start "" pythonw.exe -I "%LOCALAPPDATA%\CodexTimer5h\panel.pyw"
) else (
    echo Run Install.ps1 from PowerShell first.
    pause
)
