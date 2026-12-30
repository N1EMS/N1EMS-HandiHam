# Run in Windows PowerShell 5.1, from the extracted source directory.
$ErrorActionPreference='Stop'
$tokens=$null
$errors=$null
[void][System.Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot 'payload\desktop\Start-Desktop.ps1'),[ref]$tokens,[ref]$errors)
if($errors.Count){$errors | Format-List; throw 'PowerShell syntax check failed.'}
Write-Host 'Windows PowerShell parser: PASS'
Write-Host 'Launch with: powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\payload\desktop\Start-Desktop.ps1'
