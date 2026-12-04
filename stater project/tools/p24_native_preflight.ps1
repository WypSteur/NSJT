# Run in ordinary native Windows PowerShell. READ-ONLY: never stages/starts.
param([string]$Python='python')
$ErrorActionPreference='Stop'
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Use ordinary non-elevated native PowerShell.'
}
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG is running; stop.' }
& $Python (Join-Path $PSScriptRoot 'p24_runtime.py') preflight
if ($LASTEXITCODE -ne 0) { throw 'P2.4 release/preflight blocked. No profile, staging or launch performed.' }
throw 'No native start is implemented/authorized in static P2.4 preparation.'
