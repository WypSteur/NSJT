# Human-operated ordinary native PowerShell outside Codex ONLY.
# Two one-start gates, with coordinator evidence review between them.
param(
    [ValidateSet('Bootstrap','Observation')][string]$Phase='Bootstrap',
    [switch]$Approved,
    [switch]$ValidateOnly,
    [string]$PlanPath=(Join-Path $PSScriptRoot '..\reports\p25r_runtime01\plan.local.json')
)
$ErrorActionPreference='Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Renewed explicit approval and -Approved required; no action performed.' }
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
$python=$plan.python_executable
function Invoke-Python([string[]]$Arguments) {
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) { throw ('Evidence/preflight failed: '+$LASTEXITCODE) }
}
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Write-Json($Value,[string]$Path) { ConvertTo-Json -InputObject $Value -Depth 45 | Set-Content -LiteralPath $Path -Encoding UTF8 }
function Assert-Protected($First,$Second) {
    if ($First.registry_userpath_override -ne $Second.registry_userpath_override -or @($First.files).Count -ne @($Second.files).Count) { throw 'Protected set/registry observation changed.' }
    $index=@{}; foreach ($f in $First.files) { $index[$f.path]=$f }
    foreach ($f in $Second.files) {
        $old=$index[$f.path]
        if (-not $old -or $old.sha256 -ne $f.sha256 -or $old.size_bytes -ne $f.size_bytes) { throw ('Protected contents changed: '+$f.path) }
        if ($old.mtime_ns -ne $f.mtime_ns -and $f.path -ne $plan.allowed_identical_byte_ini) { throw ('Unexpected protected timestamp: '+$f.path) }
    }
}
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use ordinary non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG already running; stop without touching it.' }
$helper=Join-Path $PSScriptRoot 'p25r_runtime.py'
Invoke-Python -Arguments @($helper,'preflight',$PlanPath,$Phase)
if ($ValidateOnly) { Write-Output 'Read-only validation only; no profile/session/staging/game start.'; return }
if (-not $plan.authorization.$Phase -or $plan.launch_budget.$Phase -ne 1 -or -not $plan.approval_record) { throw 'No recorded renewed approval/one-start budget.' }
$root=$plan.profile; $current=$plan.effective_userpath; $session=$plan.sessions.$Phase
$argsExact=@('-userpath',$root,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
if (($argsExact -join '|') -ne ($plan.argv -join '|')) { throw 'Reviewed arguments changed.' }
New-Item -ItemType Directory -Path $session | Out-Null
# Consume before any staging/start; failures are not retry permission.
$plan.authorization.$Phase=$false; $plan.launch_budget.$Phase=0
$plan.status='Attempt consumed; stop for evidence review; no automatic next phase.'
Write-Json $plan $PlanPath
$failure=$null; $exitCode=$null; $launched=$false; $staged=$false
$runtime=Join-Path $PSScriptRoot 'p2_runtime.py'; $discover=Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
try {
    & $discover -OutputPath (Join-Path $session 'discovery_before.local.json')
    Invoke-Python -Arguments @('-c','import sys;sys.path.insert(0,sys.argv[1]);from p21_0405_runtime import validate_discovery;from p21_runtime import load;validate_discovery(load(sys.argv[2]))',$PSScriptRoot,(Join-Path $session 'discovery_before.local.json'))
    Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_before.local.json'),'--output',(Join-Path $session 'protected_before.local.json'))
    $reference=$plan.preparation_protected_snapshot
    if ($Phase -eq 'Observation') { $reference=$plan.reviews.Bootstrap.protected_snapshot }
    Assert-Protected (Get-Content -LiteralPath $reference -Raw | ConvertFrom-Json) (Get-Content -LiteralPath (Join-Path $session 'protected_before.local.json') -Raw | ConvertFrom-Json)
    if ($Phase -eq 'Bootstrap') {
        New-Item -ItemType Directory -Path $root | Out-Null
    } else {
        Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'bootstrap_preserved'))
        $mods=Join-Path $current 'mods'
        [IO.File]::Copy((Join-Path $mods 'db.json'),(Join-Path $session 'bootstrap_mod_database.json'),$false)
        $zipDest=$plan.package.destination
        if ((FileHash $plan.package.path) -ne $plan.package.sha256 -or (FileHash $plan.logger.path) -ne $plan.logger.sha256) { throw 'Pinned canonical package/logger changed before staging.' }
        [IO.File]::Copy($plan.package.path,$zipDest,$false)
        New-Item -ItemType Directory -Path (Split-Path -Parent $plan.logger.destination) | Out-Null
        [IO.File]::Copy($plan.logger.path,$plan.logger.destination,$false)
        $staged=$true
        if ((FileHash $zipDest) -ne $plan.package.sha256 -or (FileHash $plan.package.path) -ne $plan.package.sha256 -or (FileHash $plan.logger.destination) -ne $plan.logger.sha256) { throw 'Staging hash mismatch; stop.' }
        Write-Json ([ordered]@{Source=$plan.package.path;StagedZIP=$zipDest;ZIP_SHA256=(FileHash $zipDest);Logger=$plan.logger.destination;LoggerSHA256=(FileHash $plan.logger.destination)}) (Join-Path $session 'staging.local.json')
        if (@(Get-ChildItem -LiteralPath $mods -Force).Count -ne 2) { throw 'Unexpected active mod contents.' }
    }
    whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
    Write-Json ([ordered]@{UserProfile=$env:USERPROFILE;LocalAppData=$env:LOCALAPPDATA;Temp=$env:TEMP;Tmp=$env:TMP;Path=$env:PATH;CFreeBytes=(Get-PSDrive C).Free;DFreeBytes=(Get-PSDrive D).Free}) (Join-Path $session 'native_context.local.json')
    Write-Json ([ordered]@{Phase=$Phase;Executable=$plan.executable;Args=$argsExact;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'launch.local.json')
    if ((FileHash $plan.executable) -ne $plan.executable_sha256) { throw 'Executable pin changed.' }
    if ($Phase -eq 'Bootstrap') { Write-Output 'EMPTY MENU ONLY; quit normally. STOP for coordinator review. No map.' }
    else {
        Write-Output 'Open the existing Not so Japan Toge - Akina + Akagi technical candidate in Freeroam; no other map.'
        Write-Output 'This session observes MAP VIEW FIRST. No driving baseline, vehicle placement, editor or graphics changes.'
        Write-Output 'GE Lua once: extensions.load("nsjtP25rVisual"); extensions.nsjtP25rVisual.precheck()'
        Write-Output 'Continue only at P25R_PRECHECK_PASSED. On P25R_STOP, import failure, freeze or missing marker, quit without retry.'
        Write-Output 'Open ordinary map (M), frame both regions. GE Lua: extensions.nsjtP25rVisual.capture("map_overview")'
        Write-Output 'Close console, save local screenshot with Ctrl+P. Do not publish/upload. Confirm actual image saved, not only photomode opened.'
        Write-Output 'Zoom one region in map. Capture("map_close"), close console, Ctrl+P again.'
        Write-Output 'Exit map normally; use F8 free camera only for corresponding 3D views, without moving the vehicle.'
        Write-Output 'Capture("scene_akina") and capture("scene_akagi") at the corresponding views; close console and Ctrl+P after each.'
        Write-Output 'Keep camera orientation/zoom stable between a log and its screenshot. If impractical, record missing view as Unknown; no repair/reload.'
        Write-Output 'Finally once: extensions.nsjtP25rVisual.finish() ; quit at P25R_CAPTURE_COMPLETE. Keep PowerShell open until collection completes.'
        Write-Output 'No F7, safeTeleport, driving/contact repeat, F11/editor, source/group/material mutation, shader tests, map switching, online capture or additional mod.'
    }
    $proc=Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $argsExact -WindowStyle Normal -PassThru
    $launched=$true
    $memorySamples=@(); $memoryErrors=@()
    while (-not $proc.WaitForExit(1000)) {
        try {
            $proc.Refresh()
            if (-not $proc.HasExited) { $memorySamples+=[pscustomobject][ordered]@{Utc=(Get-Date).ToUniversalTime().ToString('o');WorkingSetBytes=$proc.WorkingSet64;PrivateMemoryBytes=$proc.PrivateMemorySize64} }
        } catch { $memoryErrors+=$_.Exception.Message }
    }
    $proc.Refresh(); $exitCode=$proc.ExitCode
    # Required native exit evidence comes BEFORE optional measurement reporting.
    Write-Json ([ordered]@{Pid=$proc.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'exit.local.json')
    # Optional diagnostics can become Unknown; they must never erase successful
    # native exit evidence or turn measurement failure into a game failure.
    try {
        $maxWorkingSet=$null; $maxPrivate=$null
        foreach ($sample in $memorySamples) {
            if ($null -eq $maxWorkingSet -or $sample.WorkingSetBytes -gt $maxWorkingSet) { $maxWorkingSet=$sample.WorkingSetBytes }
            if ($null -eq $maxPrivate -or $sample.PrivateMemoryBytes -gt $maxPrivate) { $maxPrivate=$sample.PrivateMemoryBytes }
        }
        Write-Json ([ordered]@{Status='Observed process samples';Scope='Whole process sampled about once per second; no stage boundary, VRAM or frame-time measurement';Samples=$memorySamples;SampleCount=$memorySamples.Count;MaxWorkingSetBytes=$maxWorkingSet;MaxPrivateMemoryBytes=$maxPrivate;ReadErrors=$memoryErrors}) (Join-Path $session 'process_memory.local.json')
    } catch {
        Write-Warning ('Optional memory evidence Unknown: '+$_.Exception.Message)
        try { Write-Json ([ordered]@{Status='Unknown';OptionalMeasurementFailure=$_.Exception.Message;NativeExitEvidencePreserved=$true}) (Join-Path $session 'process_memory_error.local.json') } catch { Write-Warning ('Optional measurement error record unavailable: '+$_.Exception.Message) }
    }
    if ($null -eq $exitCode -or $exitCode -ne 0) { throw ('Failed/unknown native exit: '+$exitCode) }
} catch {
    $failure=$_.Exception.Message
    Write-Json @{Error=$failure;Phase=$Phase;Launched=$launched;Staged=$staged} (Join-Path $session 'failure.local.json')
    Write-Warning $failure
} finally {
    $collectionErrors=@()
    $steps=@(
        { Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'runtime')) },
        { & $discover -OutputPath (Join-Path $session 'discovery_after.local.json') },
        { Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_after.local.json'),'--output',(Join-Path $session 'protected_after.local.json')) },
        { Assert-Protected (Get-Content -LiteralPath (Join-Path $session 'protected_before.local.json') -Raw | ConvertFrom-Json) (Get-Content -LiteralPath (Join-Path $session 'protected_after.local.json') -Raw | ConvertFrom-Json) },
        { Invoke-Python -Arguments @($helper,'collect',$PlanPath,$Phase) }
    )
    foreach ($step in $steps) { try { & $step } catch { $collectionErrors+=$_.Exception.Message; Write-Warning $_.Exception.Message } }
    $testFailures=@(); $acceptance='Unknown until visual evidence and native logs reviewed'
    $integrityPath=Join-Path $session 'integrity_closure.local.json'
    if (Test-Path -LiteralPath $integrityPath) { $result=Get-Content -LiteralPath $integrityPath -Raw | ConvertFrom-Json; foreach ($entry in $result.test_failures) { if ($null -ne $entry -and [string]$entry -ne '') { $testFailures+=[string]$entry } }; if ($testFailures.Count -gt 0) { $acceptance='Failed test gate; integrity results are reported separately' } }
    Write-Json ([ordered]@{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Staged=$staged;Failure=$failure;CollectionErrors=$collectionErrors;TestFailures=$testFailures;Acceptance=$acceptance;FurtherStartAuthorized=$false}) (Join-Path $session 'closure.local.json')
    Write-Output ('Evidence: '+$session+'. STOP; no automatic transition/retry.')
}
if ($failure -or $collectionErrors.Count -or $testFailures.Count) { throw 'Native visual phase failed or evidence incomplete. Preserve state; no retry.' }
