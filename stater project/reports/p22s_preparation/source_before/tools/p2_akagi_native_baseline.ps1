# Run approved phases from ordinary native PowerShell, never launch through Codex.
param(
    [ValidateSet('Bootstrap','Map')][string]$Phase = 'Bootstrap',
    [switch]$Approved,
    [switch]$ValidateOnly,
    [string]$PlanPath = (Join-Path $PSScriptRoot '..\reports\p2\akagi\plan.local.json')
)
$ErrorActionPreference = 'Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Explicit recorded approval and -Approved are required. No action performed.' }
$plan = Get-Content -Raw -LiteralPath $PlanPath | ConvertFrom-Json
$probeRoot = Join-Path $env:USERPROFILE 'BeamNG_P20R\akagi01'
$current = Join-Path $probeRoot 'current'
$mods = Join-Path $current 'mods'
$destination = Join-Path $mods 'gameproject_akagi.zip'
$session = if ($Phase -eq 'Bootstrap') { $plan.bootstrap_session } else { $plan.map_session }
$python = $plan.python_executable
function Invoke-PythonChecked {
    param([string[]]$Arguments)
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) { throw ('Python preflight/evidence command failed: ' + $LASTEXITCODE) }
}
function FileHash([string]$Path) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Write-Json($Value, [string]$Path) { ConvertTo-Json -InputObject $Value -Depth 12 | Set-Content -LiteralPath $Path -Encoding UTF8 }
function Assert-ProtectedBytes($First, $Second) {
    if (@($First.files).Count -ne @($Second.files).Count -or $First.registry_userpath_override -ne $Second.registry_userpath_override) { throw 'Protected file set/registry observation changed.' }
    $lookup = @{}
    foreach ($row in $First.files) { $lookup[$row.path] = $row }
    foreach ($row in $Second.files) {
        if (-not $lookup.ContainsKey($row.path) -or $lookup[$row.path].sha256 -ne $row.sha256 -or $lookup[$row.path].size_bytes -ne $row.size_bytes) { throw ('Protected content changed: ' + $row.path) }
    }
}
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'Existing BeamNG process; stop.' }
if ($plan.userpath -ne $probeRoot -or $plan.effective_userpath -ne $current -or $plan.stage_id -ne 'gameproject_akagi') { throw 'Unexpected plan/user profile/stage.' }
if ((Split-Path -Leaf $plan.source_archive) -ne 'gameproject_akagi.zip') { throw 'Unexpected source package.' }
if (Test-Path -LiteralPath $session) { throw 'Phase session already exists; never reuse or retry.' }
if ((FileHash $plan.executable) -ne $plan.executable_sha256 -or (FileHash $plan.source_archive) -ne $plan.source_sha256) { throw 'Executable/source hash changed.' }
if ($Phase -eq 'Bootstrap') {
    if (Test-Path -LiteralPath $probeRoot) { throw 'Bootstrap requires a fresh root; never delete/reuse it.' }
    $probeParent = Split-Path -Parent $probeRoot
    Invoke-PythonChecked -Arguments @('-c', 'import pathlib,sys; assert str(pathlib.Path(sys.argv[1]).resolve(strict=True)).casefold()==sys.argv[1].casefold()', $probeParent)
} else {
    if (-not $plan.bootstrap_verified -or -not $plan.bootstrap_log_sha256) { throw 'Bootstrap must be reviewed and verified before staging. Stop.' }
    if (-not (Test-Path -LiteralPath $mods -PathType Container)) { throw 'Observed isolated mods folder is missing.' }
    Invoke-PythonChecked -Arguments @('-c', 'import pathlib,sys; pairs=zip(sys.argv[1::2],sys.argv[2::2]); assert all(str(pathlib.Path(p).resolve(strict=True)).casefold()==e.casefold() for p,e in pairs)', $probeRoot, $probeRoot, $current, $current, $mods, $mods)
    if (Test-Path -LiteralPath (Join-Path $current 'levels')) { throw 'Level override directory exists; stop without changing it.' }
    if (@(Get-ChildItem -LiteralPath $mods -Force | Where-Object { $_.Name -ne 'db.json' }).Count) { throw 'Unexpected mod content; stop.' }
    $db = Get-Content -Raw -LiteralPath (Join-Path $mods 'db.json') | ConvertFrom-Json
    if ($null -eq $db.mods -or @($db.mods.PSObject.Properties).Count -ne 0) { throw 'Mod database is not empty.' }
    if ((FileHash (Join-Path $current 'beamng.log')) -ne $plan.bootstrap_log_sha256) { throw 'Reviewed bootstrap log changed; stop.' }
}
if (Test-Path -LiteralPath $destination) { throw 'Destination exists; never overwrite it.' }
if ($ValidateOnly) { Write-Output ('Read-only ' + $Phase + ' validation passed; no profile/session created, package staged or game launched.'); return }
if (-not $plan.authorization_received) { throw 'No recorded approval for the two conditional native phases.' }

# One irreversible session marker per phase; no automatic retry or phase transition.
New-Item -ItemType Directory -Path $session | Out-Null
$runtimeTool = Join-Path $PSScriptRoot 'p2_runtime.py'
$discoveryTool = Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
$launched = $false; $staged = $false; $exitCode = $null; $failure = $null
$screensBefore = @{}
foreach ($file in @(Get-ChildItem -LiteralPath (Join-Path $current 'screenshots') -File -Recurse -ErrorAction SilentlyContinue)) { $screensBefore[$file.FullName] = FileHash $file.FullName }
try {
    & $discoveryTool -OutputPath (Join-Path $session 'discovery_before.local.json')
    Invoke-PythonChecked -Arguments @($runtimeTool,'snapshot','--discovery',(Join-Path $session 'discovery_before.local.json'),'--output',(Join-Path $session 'protected_before.local.json'))
    $reference = if ($Phase -eq 'Bootstrap') { $plan.preparation_protected_snapshot } else { $plan.bootstrap_protected_snapshot }
    Assert-ProtectedBytes (Get-Content -Raw -LiteralPath $reference | ConvertFrom-Json) (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_before.local.json') | ConvertFrom-Json)
    if ($Phase -eq 'Bootstrap') {
        New-Item -ItemType Directory -Path $probeRoot | Out-Null
        Invoke-PythonChecked -Arguments @('-c','import pathlib,sys; assert str(pathlib.Path(sys.argv[1]).resolve(strict=True)).casefold()==sys.argv[1].casefold()',$probeRoot)
    } else {
        Invoke-PythonChecked -Arguments @($runtimeTool,'collect',$current,'--output',(Join-Path $session 'bootstrap_preserved'))
        Copy-Item -LiteralPath (Join-Path $mods 'db.json') -Destination (Join-Path $session 'bootstrap_mod_database.json')
        [System.IO.File]::Copy($plan.source_archive,$destination,$false)
        $staged = $true
        Write-Json ([ordered]@{Source=$plan.source_archive;Destination=$destination;SourceSHA256=(FileHash $plan.source_archive);StagedSHA256=(FileHash $destination);ExpectedSHA256=$plan.source_sha256}) (Join-Path $session 'staging.local.json')
        if ((FileHash $plan.source_archive) -ne $plan.source_sha256 -or (FileHash $destination) -ne $plan.source_sha256) { throw 'ZIP hash mismatch; retain files and stop.' }
        if (@(Get-ChildItem -LiteralPath $mods -Force | Where-Object { $_.Name -notin @('db.json','gameproject_akagi.zip') }).Count) { throw 'Unexpected mod content appeared; stop.' }
    }
    whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
    Write-Json ([ordered]@{Phase=$Phase;UserProfile=$env:USERPROFILE;LocalAppData=$env:LOCALAPPDATA;Temp=$env:TEMP;Tmp=$env:TMP;Path=$env:PATH;WorkingDirectory=$plan.cwd;Userpath=$probeRoot;CFreeBytes=(Get-PSDrive C).Free;DFreeBytes=(Get-PSDrive D).Free}) (Join-Path $session 'native_context.local.json')
    $gameArgs = @('-userpath',$probeRoot,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
    if (($gameArgs -join '|') -ne ($plan.argv -join '|')) { throw 'Approved arguments changed.' }
    Write-Json ([ordered]@{Phase=$Phase;Executable=$plan.executable;Args=$gameArgs;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'launch.local.json')
    if ($Phase -eq 'Bootstrap') { Write-Output 'EMPTY BOOTSTRAP: reach main menu, then quit normally. No map selection. Stop for evidence review before Map phase.' }
    else { Write-Output 'Freeroam > Mount Akagi, Japan > Akagisan Tourist Information Centre. Test driving, gentle braking, low-speed barrier and reachable terminals; Ctrl+P for local screenshots. Quit normally; no retry.' }
    $gameProcess = Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $gameArgs -WindowStyle Normal -PassThru
    $launched = $true
    $gameProcess.WaitForExit()
    $exitCode = $gameProcess.ExitCode
    Write-Json ([ordered]@{Pid=$gameProcess.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'exit.local.json')
} catch {
    $failure = $_.Exception.Message
    Write-Json ([ordered]@{Error=$failure;Phase=$Phase;Staged=$staged;Launched=$launched}) (Join-Path $session 'failure.local.json')
    Write-Warning $failure
} finally {
    try {
        Invoke-PythonChecked -Arguments @($runtimeTool,'collect',$current,'--output',(Join-Path $session 'runtime'))
        & $discoveryTool -OutputPath (Join-Path $session 'discovery_after.local.json')
        Invoke-PythonChecked -Arguments @($runtimeTool,'snapshot','--discovery',(Join-Path $session 'discovery_after.local.json'),'--output',(Join-Path $session 'protected_after.local.json'))
        Invoke-PythonChecked -Arguments @($runtimeTool,'compare-protected',(Join-Path $session 'protected_before.local.json'),(Join-Path $session 'protected_after.local.json'),'--output',(Join-Path $session 'protected_diff.local.json'))
        Write-Json ([ordered]@{Phase=$Phase;SourceSHA256=(FileHash $plan.source_archive);StagedSHA256=$(if (Test-Path -LiteralPath $destination) { FileHash $destination } else { $null });ExpectedSHA256=$plan.source_sha256;ExitCode=$exitCode;Launched=$launched;Staged=$staged;Failure=$failure;PhysicalAcceptance='Unknown; requires human observations'}) (Join-Path $session 'closure.local.json')
        $screenRecords = @()
        foreach ($file in @(Get-ChildItem -LiteralPath (Join-Path $current 'screenshots') -File -Recurse -ErrorAction SilentlyContinue)) {
            $hash = FileHash $file.FullName
            if (-not $screensBefore.ContainsKey($file.FullName) -or $screensBefore[$file.FullName] -ne $hash) {
                $screenOut = Join-Path $session 'screenshots'
                if (-not (Test-Path -LiteralPath $screenOut)) { New-Item -ItemType Directory -Path $screenOut | Out-Null }
                $copy = Join-Path $screenOut ($hash + $file.Extension)
                if (-not (Test-Path -LiteralPath $copy)) { [System.IO.File]::Copy($file.FullName,$copy,$false) }
                $screenRecords += [ordered]@{Source=$file.FullName;Copy=$copy;SHA256=$hash;CopySHA256=(FileHash $copy)}
            }
        }
        Write-Json $screenRecords (Join-Path $session 'screenshots.local.json')
        Write-Output ('Evidence saved: ' + $session)
    } catch { Write-Warning ('Evidence collection incomplete; preserve all files and stop: ' + $_.Exception.Message) }
    Write-Output 'Stop. Report the phase result for review; do not run another phase or retry on your own.'
}
