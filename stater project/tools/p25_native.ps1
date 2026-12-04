# Human-operated ordinary native PowerShell outside Codex ONLY.
# Two one-start gates, with coordinator evidence review between them.
param(
    [ValidateSet('Bootstrap','Candidate')][string]$Phase='Bootstrap',
    [switch]$Approved,
    [switch]$ValidateOnly,
    [string]$PlanPath=(Join-Path $PSScriptRoot '..\reports\p25_runtime02\plan.local.json')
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
$helper=Join-Path $PSScriptRoot 'p25_runtime.py'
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
    if ($Phase -eq 'Candidate') { $reference=$plan.reviews.Bootstrap.protected_snapshot }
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
        Write-Output 'Open Freeroam > Not so Japan Toge - Akina + Akagi technical candidate; do not select an original source level.'
        Write-Output 'Select the accepted stock Cherrier Ardente S410Q Frisson (DCT). Stop if missing scene/road/forest/terrain, falling, import error or crash.'
        Write-Output 'FIRST run once in GE Lua: extensions.load("nsjtP25Diagnostic2"); extensions.nsjtP25Diagnostic2.precheck()'
        Write-Output 'Continue ONLY after P25_PRECHECK_PASSED. On P25_STOP or no marker, preserve the message and quit; no retry.'
        Write-Output 'Check Akina support, gentle rolling, steering, braking, scenery/forest, representative barriers and terminals; Ctrl+P captures.'
        Write-Output 'Only if expressly authorized: extensions.nsjtP25Diagnostic2.place("akina_parking") ; each listed target max once.'
        Write-Output 'Then authorized diagnostic access: extensions.nsjtP25Diagnostic2.place("akagi_default") and optionally place("akagi_himeyuri"). No F7 drop.'
        Write-Output 'Each target uses original SpawnSphere pose and installed safe placement without added height. Wait for settling. Stop on unexpected displacement/contact.'
        Write-Output 'Check the same support/rolling/steering/braking/scenery/forest/barrier observations on Akagi, without changing mission.'
        Write-Output 'Finally once: extensions.nsjtP25Diagnostic2.capture() ; wait for P25_CAPTURE_COMPLETE then quit normally.'
        Write-Output 'No editor/F11, additional console commands, graphics/weather/material changes, scene save, map switching or extra mod.'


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
    $testFailures=@(); $acceptance='Unknown until complete-stage logs and human observations reviewed'
    $integrityPath=Join-Path $session 'integrity_closure.local.json'
    if (Test-Path -LiteralPath $integrityPath) { $result=Get-Content -LiteralPath $integrityPath -Raw | ConvertFrom-Json; foreach ($entry in $result.test_failures) { if ($null -ne $entry -and [string]$entry -ne '') { $testFailures+=[string]$entry } }; if ($testFailures.Count -gt 0) { $acceptance='Failed test gate; integrity results are reported separately' } }
    Write-Json ([ordered]@{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Staged=$staged;Failure=$failure;CollectionErrors=$collectionErrors;TestFailures=$testFailures;Acceptance=$acceptance;FurtherStartAuthorized=$false}) (Join-Path $session 'closure.local.json')
    Write-Output ('Evidence: '+$session+'. STOP; no automatic transition/retry.')
}
if ($failure -or $collectionErrors.Count -or $testFailures.Count) { throw 'Native candidate phase failed or evidence incomplete. Preserve state; no retry.' }
