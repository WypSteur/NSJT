$ErrorActionPreference = 'Stop'
$probeRoot = 'C:\Users\WypSteur\BeamNG_P20R\probe01'
$probeBin = 'D:\SteamLibrary\steamapps\common\BeamNG.drive\Bin64'
if ($env:USERPROFILE -ne 'C:\Users\WypSteur') { throw 'Unexpected user profile; stop' }
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Elevated shell; stop' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'Existing BeamNG process; stop' }
if (Test-Path -LiteralPath $probeRoot) { throw 'Probe root already exists; stop without reusing it' }
New-Item -ItemType Directory -Path $probeRoot -Force | Out-Null
$probePython = 'C:\Users\WypSteur\AppData\Local\Programs\Python\Python313\python.exe'
$probeFinalRoot = & $probePython -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve(strict=True))' $probeRoot
if ($LASTEXITCODE -ne 0 -or $probeFinalRoot.Trim() -ne $probeRoot) { throw 'Unexpected filesystem backing path; stop' }
Get-Acl -LiteralPath $probeRoot | Format-List | Out-File (Join-Path $probeRoot 'preflight-acl.txt')
whoami /all | Out-File (Join-Path $probeRoot 'preflight-identity.txt')
[ordered]@{
    UserProfile=$env:USERPROFILE; LocalAppData=$env:LOCALAPPDATA
    AppData=$env:APPDATA; Temp=$env:TEMP; Tmp=$env:TMP; Path=$env:PATH
    ResolvedProviderPath=(Resolve-Path -LiteralPath $probeRoot).Path; FinalRoot=$probeFinalRoot.Trim()
    WorkingDirectory=$probeBin; CFreeBytes=(Get-PSDrive C).Free; DFreeBytes=(Get-PSDrive D).Free
} | ConvertTo-Json | Set-Content (Join-Path $probeRoot 'preflight-context.json')
$probeArgs = @('-userpath',$probeRoot,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
$probeExe = Join-Path $probeBin 'BeamNG.drive.x64.exe'
if ((Get-FileHash -LiteralPath $probeExe -Algorithm SHA256).Hash -ne 'fff6bde231d4d676c3e7d94ef0341e66c91d608b8a83104562fefb44ad12e19f') { throw 'Executable changed; stop' }
[ordered]@{Executable=$probeExe; Args=$probeArgs; StartUtc=(Get-Date).ToUniversalTime().ToString('o')} |
    ConvertTo-Json | Set-Content (Join-Path $probeRoot 'launch.json')
$probeProcess = Start-Process -FilePath $probeExe -WorkingDirectory $probeBin -ArgumentList $probeArgs -WindowStyle Normal -PassThru
$probeProcess.WaitForExit()
[ordered]@{Pid=$probeProcess.Id; ExitCode=$probeProcess.ExitCode; EndUtc=(Get-Date).ToUniversalTime().ToString('o')} |
    ConvertTo-Json | Set-Content (Join-Path $probeRoot 'exit.json')
