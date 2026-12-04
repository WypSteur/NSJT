# New0.40.5 scope only; completed0.40.4 wrapper/profile remain untouched.
# Human-operated native PowerShell only. Never invoke a launch through Codex.
param(
    [ValidateSet('Bootstrap','Control','Pair')][string]$Phase='Bootstrap',
    [switch]$Approved,
    [switch]$ValidateOnly,
    [string]$PlanPath=(Join-Path $PSScriptRoot '..\reports\p21\runtime0405\plan.local.json')
)
$ErrorActionPreference='Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Explicit approval and -Approved required; no action performed.' }
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
$python=$plan.python_executable
function Invoke-Python([string[]]$Arguments) {
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) { throw ('Evidence/preflight command failed: '+$LASTEXITCODE) }
}
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Write-Json($Value,[string]$Path) { ConvertTo-Json -InputObject $Value -Depth 15 | Set-Content -LiteralPath $Path -Encoding UTF8 }
function Assert-Protected($First,$Second) {
    if ($First.registry_userpath_override -ne $Second.registry_userpath_override -or @($First.files).Count -ne @($Second.files).Count) { throw 'Protected set/registry changed.' }
    $index=@{}; foreach ($f in $First.files) { $index[$f.path]=$f }
    foreach ($f in $Second.files) {
        $old=$index[$f.path]
        if (-not $old -or $old.sha256 -ne $f.sha256 -or $old.size_bytes -ne $f.size_bytes) { throw ('Protected contents changed: '+$f.path) }
        if ($old.mtime_ns -ne $f.mtime_ns -and $f.path -ne $plan.allowed_identical_byte_ini) { throw ('Unexpected protected timestamp change: '+$f.path) }
    }
}
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use ordinary non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG already running; stop.' }
Invoke-Python -Arguments @((Join-Path $PSScriptRoot 'p21_0405_runtime.py'),'preflight',$PlanPath,$Phase)
if ($ValidateOnly) { Write-Output 'No runtime profile/session was created, staged or launched.'; return }
if (-not $plan.authorization.$Phase) { throw 'This phase has no recorded user approval.' }
if ($plan.launch_budget.$Phase -ne 1) { throw 'This phase has no one-start budget.' }
$root=$plan.profile; $current=$plan.effective_userpath; $mods=Join-Path $current 'mods'
$session=$plan.sessions.$Phase
$argsExact=@('-userpath',$root,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
if (($argsExact -join '|') -ne ($plan.argv -join '|')) { throw 'Reviewed launch arguments changed.' }
if ($plan.cwd -ne (Split-Path -Parent $plan.executable)) { throw 'Working directory must be pinned Bin64.' }
New-Item -ItemType Directory -Path $session | Out-Null
$failure=$null; $exitCode=$null; $launched=$false
$runtime=Join-Path $PSScriptRoot 'p2_runtime.py'; $discover=Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
try {
    & $discover -OutputPath (Join-Path $session 'discovery_before.local.json')
    Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_before.local.json'),'--output',(Join-Path $session 'protected_before.local.json'))
    $reference=$plan.preparation_protected_snapshot
    if ($Phase -eq 'Control') { $reference=$plan.reviews.Bootstrap.protected_snapshot }
    if ($Phase -eq 'Pair') { $reference=$plan.reviews.Control.protected_snapshot }
    Assert-Protected (Get-Content -Raw -LiteralPath $reference | ConvertFrom-Json) (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_before.local.json') | ConvertFrom-Json)
    if ($Phase -eq 'Bootstrap') {
        New-Item -ItemType Directory -Path $root | Out-Null
        Invoke-Python -Arguments @('-c','import pathlib,sys; p=pathlib.Path(sys.argv[1]); assert p.resolve(strict=True)==p',$root)
    } else {
        Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'previous_runtime_preserved'))
        [IO.File]::Copy((Join-Path $mods 'db.json'),(Join-Path $session 'previous_mod_database.json'),$false)
        if ($Phase -eq 'Pair') {
            # Exact known generated file only; retain it outside active mods. No recursive moves/deletes.
            $prior=Join-Path $mods 'japan_p21_probe_control.zip'
            $saved=Join-Path $session 'control_package_preserved.zip'
            if ((FileHash $prior) -ne $plan.packages.control.sha256 -or (Test-Path -LiteralPath $saved)) { throw 'Prior control package changed/archive exists.' }
            Move-Item -LiteralPath $prior -Destination $saved
            if ((FileHash $saved) -ne $plan.packages.control.sha256) { throw 'Archived control package hash mismatch.' }
        }
        $stagePilots=if ($Phase -eq 'Control') { @('akina') } else { @('akagi') }
        foreach ($pilot in $stagePilots) {
            $source=$plan.source_packages.$pilot
            $dest=Join-Path $mods (Split-Path -Leaf $source.path)
            [IO.File]::Copy($source.path,$dest,$false)
            if ((FileHash $source.path) -ne $source.sha256 -or (FileHash $dest) -ne $source.sha256) { throw 'Source/staged ZIP mismatch; stop.' }
        }
        $variant=if ($Phase -eq 'Control') { 'control' } else { 'pair' }
        $package=$plan.packages.$variant
        $dest=Join-Path $mods ('japan_p21_probe_'+$variant+'.zip')
        [IO.File]::Copy($package.path,$dest,$false)
        if ((FileHash $dest) -ne $package.sha256) { throw 'Probe staging mismatch; stop.' }
    }
    whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
    Write-Json ([ordered]@{UserProfile=$env:USERPROFILE;LocalAppData=$env:LOCALAPPDATA;Temp=$env:TEMP;Tmp=$env:TMP;Path=$env:PATH;CFreeBytes=(Get-PSDrive C).Free;DFreeBytes=(Get-PSDrive D).Free}) (Join-Path $session 'native_context.local.json')
    Write-Json ([ordered]@{Phase=$Phase;Executable=$plan.executable;Args=$argsExact;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'launch.local.json')
    if ($Phase -eq 'Bootstrap') { Write-Output 'EMPTY bootstrap: main menu, then quit. No map. Stop for coordinator review.' }
    else { Write-Output ('Freeroam > P2.1 Road Probe - '+$variant+'. Inspect road/markings, gentle rolling/steering/braking, Ctrl+P. No support floor. If missing/invisible/falling/crash/error: quit and stop; no reload or retry.') }
    $proc=Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $argsExact -WindowStyle Normal -PassThru
    $launched=$true; $proc.WaitForExit(); $exitCode=$proc.ExitCode
    Write-Json ([ordered]@{Pid=$proc.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'exit.local.json')
    if ($null -eq $exitCode -or $exitCode -ne 0) { throw ('Unsuccessful/unknown exit: '+$exitCode) }
} catch {
    $failure=$_.Exception.Message
    Write-Json @{Error=$failure;Phase=$Phase;Launched=$launched} (Join-Path $session 'failure.local.json')
    Write-Warning $failure
} finally {
    # Independent collection steps: one failure must not suppress remaining evidence.
    $collectionErrors=@()
    $steps=@(
        { Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'runtime')) },
        { & $discover -OutputPath (Join-Path $session 'discovery_after.local.json') },
        { Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_after.local.json'),'--output',(Join-Path $session 'protected_after.local.json')) },
        { Invoke-Python -Arguments @($runtime,'compare-protected',(Join-Path $session 'protected_before.local.json'),(Join-Path $session 'protected_after.local.json'),'--output',(Join-Path $session 'protected_diff.local.json')) },
        { Assert-Protected (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_before.local.json') | ConvertFrom-Json) (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_after.local.json') | ConvertFrom-Json) },
        { Invoke-Python -Arguments @((Join-Path $PSScriptRoot 'p21_0405_runtime.py'),'collect',$PlanPath,$Phase) }
    )
    foreach ($step in $steps) { try { & $step } catch { $collectionErrors+=$_.Exception.Message; Write-Warning $_.Exception.Message } }
    Write-Json ([ordered]@{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Failure=$failure;CollectionErrors=$collectionErrors;Acceptance='Unknown; coordinator log/integrity review plus human evidence required';FurtherStartAuthorized=$false}) (Join-Path $session 'closure.local.json')
    Write-Output ('Evidence: '+$session+'. STOP. No automatic transition or retry; report result for review.')
}
if ($failure -or $collectionErrors.Count) { throw 'Phase failed or evidence incomplete. Retain state; no retry.' }
