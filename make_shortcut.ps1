# Creates Kleinanzeigener.lnk on the Desktop: opens the window of this checkout, no console.
$ErrorActionPreference = 'Stop'
$pythonw = (Get-Command pythonw.exe).Source
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut(
    (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Kleinanzeigener.lnk'))
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = '"' + (Join-Path $PSScriptRoot 'ui.py') + '"'
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Description = 'Kleinanzeigen PC search'
$shortcut.Save()
Write-Output "Shortcut created: $($shortcut.FullName)"
