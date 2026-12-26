param([string]$Destination = [Environment]::GetFolderPath('DesktopDirectory'))
$ErrorActionPreference = 'Stop'
$runtime = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\pythonw.exe'
$entry = Join-Path $PSScriptRoot 'desktop.pyw'
$icon = Join-Path $PSScriptRoot 'ExamSage.ico'
foreach ($item in @($runtime, $entry, $icon)) {
    if (-not (Test-Path -LiteralPath $item -PathType Leaf)) {
        throw "ExamSage requires the extracted student kit and the Codex desktop runtime. Missing file: $item"
    }
}
$name = -join ([char[]](0x62bc,0x9898,0x5b9d))
$path = Join-Path $Destination "$name ExamSage.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($path)
$arguments = '-I -B -X utf8 "' + $entry + '"'
if ((Test-Path -LiteralPath $path) -and
    ($shortcut.TargetPath -ne $runtime -or $shortcut.Arguments -ne $arguments)) {
    throw "This shortcut already points to another application or student kit: $path"
}
$shortcut.TargetPath = $runtime
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.IconLocation = "$icon,0"
$shortcut.Description = 'ExamSage student workspace'
$shortcut.Save()
Write-Output $path
