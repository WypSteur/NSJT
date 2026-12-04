# Human-operated native PowerShell wrapper; never run through Codex to start the game.
param(
    [switch]$Approved,
    [switch]$ValidateOnly,
    [string]$PlanPath = (Join-Path $PSScriptRoot '..\reports\p2\akina\plan.local.json')
)
$ErrorActionPreference = 'Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Explicit staging/one-launch approval and -Approved are required. No action performed.' }
$projectRoot = Split-Path -Parent $PSScriptRoot
$plan = Get-Content -Raw -LiteralPath $PlanPath | ConvertFrom-Json
$probeRoot = Join-Path $env:USERPROFILE 'BeamNG_P20R\probe01'
$current = Join-Path $probeRoot 'current'
$mods = Join-Path $current 'mods'
$destination = Join-Path $mods 'gameproject_akina_day_dry.zip'
$session = $plan.session_directory
$python = $plan.python_executable
function Invoke-PythonChecked {
    param([string[]]$Arguments)
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) { throw ('Python evidence/preflight command failed: ' + $LASTEXITCODE) }
}
function FileHash([string]$Path) { return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Write-Json($Value, [string]$Path) { $Value | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $Path -Encoding UTF8 }
function Assert-CleanMods {
    $foreign = @(Get-ChildItem -LiteralPath $mods -Force | Where-Object { $_.Name -ne 'db.json' })
    if ($foreign.Count) { throw 'Unexpected archive/unpacked content in mods; stop without changing it.' }
    $db = Get-Content -Raw -LiteralPath (Join-Path $mods 'db.json') | ConvertFrom-Json
    if ($null -eq $db.mods -or @($db.mods.PSObject.Properties).Count -ne 0) { throw 'Mod database is not the preserved empty bootstrap database.' }
}
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use ordinary non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'Existing BeamNG process; stop.' }
if ($plan.userpath -ne $probeRoot -or $plan.effective_userpath -ne $current) { throw 'Plan/user profile mismatch.' }
if ($plan.stage_id -ne 'gameproject_akina_day_dry' -or (Split-Path -Leaf $plan.source_archive) -ne 'gameproject_akina_day_dry.zip') { throw 'Unexpected source map.' }
if (-not (Test-Path -LiteralPath $current -PathType Container) -or -not (Test-Path -LiteralPath $mods -PathType Container)) { throw 'Proven isolated profile is missing.' }
if (Test-Path -LiteralPath (Join-Path $current 'levels')) { throw 'Level override directory exists; stop without deleting it.' }
if (Test-Path -LiteralPath $destination) { throw 'Destination already exists; never overwrite or retry.' }
if (Test-Path -LiteralPath $session) { throw 'This one-session record already exists; never reuse or retry.' }
Invoke-PythonChecked -Arguments @('-c', 'import pathlib,sys; pairs=zip(sys.argv[1::2],sys.argv[2::2]); assert all(str(pathlib.Path(p).resolve(strict=True)).casefold()==e.casefold() for p,e in pairs)', $probeRoot, $probeRoot, $current, $current, $mods, $mods)
Assert-CleanMods
if ((FileHash $plan.executable) -ne $plan.executable_sha256) { throw 'Executable hash changed.' }
if ((FileHash $plan.source_archive) -ne $plan.source_sha256) { throw 'Original source ZIP hash changed.' }
if ((FileHash (Join-Path $current 'beamng.log')) -ne $plan.bootstrap_log_sha256) { throw 'Profile log changed since validated bootstrap; stop for evidence review.' }
if ($ValidateOnly) {
    Write-Output 'Read-only validation passed. No profile modification, session creation, staging or game launch.'
    return
}
if (-not $plan.authorization_received) { throw 'Plan has no recorded approval for this staging/one-launch scope.' }

# Everything above is read-only. Approval permits the following report writes and ONE copy/start.
New-Item -ItemType Directory -Path $session | Out-Null
$snapshotTool = Join-Path $PSScriptRoot 'p2_runtime.py'
$discoveryTool = Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
$launched = $false
$staged = $false
$exitCode = $null
$failure = $null
$screensBefore = @{}
foreach ($file in @(Get-ChildItem -LiteralPath (Join-Path $current 'screenshots') -File -Recurse -ErrorAction SilentlyContinue)) { $screensBefore[$file.FullName] = FileHash $file.FullName }
try {
    & $discoveryTool -OutputPath (Join-Path $session 'discovery_before.local.json')
    Invoke-PythonChecked -Arguments @($snapshotTool, 'snapshot', '--discovery', (Join-Path $session 'discovery_before.local.json'), '--output', (Join-Path $session 'protected_before.local.json'))
    Invoke-PythonChecked -Arguments @($snapshotTool, 'collect', $current, '--output', (Join-Path $session 'bootstrap_preserved'))
    Copy-Item -LiteralPath (Join-Path $mods 'db.json') -Destination (Join-Path $session 'bootstrap_mod_database.json')
    whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
    Write-Json ([ordered]@{UserProfile=$env:USERPROFILE;LocalAppData=$env:LOCALAPPDATA;Temp=$env:TEMP;Tmp=$env:TMP;Path=$env:PATH;WorkingDirectory=$plan.cwd;Userpath=$probeRoot;CFreeBytes=(Get-PSDrive C).Free;DFreeBytes=(Get-PSDrive D).Free}) (Join-Path $session 'native_context.local.json')
    # Compare normal/control bytes with the preparation snapshot before staging.
    $prepared = Get-Content -Raw -LiteralPath $plan.preparation_protected_snapshot | ConvertFrom-Json
    $preStage = Get-Content -Raw -LiteralPath (Join-Path $session 'protected_before.local.json') | ConvertFrom-Json
    if (@($prepared.files).Count -ne @($preStage.files).Count -or $prepared.registry_userpath_override -ne $preStage.registry_userpath_override) { throw 'Protected file set/registry observation changed since preparation.' }
    $preparedByPath = @{}
    foreach ($row in $prepared.files) { $preparedByPath[$row.path] = $row }
    foreach ($row in $preStage.files) {
        if (-not $preparedByPath.ContainsKey($row.path) -or $preparedByPath[$row.path].sha256 -ne $row.sha256 -or $preparedByPath[$row.path].size_bytes -ne $row.size_bytes) { throw ('Protected content changed since preparation: ' + $row.path) }
    }
    # False means fail if destination exists; never unpack, rewrite, or overwrite a package.
    [System.IO.File]::Copy($plan.source_archive, $destination, $false)
    $staged = $true
    $sourceHash = FileHash $plan.source_archive
    $stagedHash = FileHash $destination
    Write-Json ([ordered]@{Source=$plan.source_archive;Destination=$destination;SourceSHA256=$sourceHash;StagedSHA256=$stagedHash;ExpectedSHA256=$plan.source_sha256}) (Join-Path $session 'staging.local.json')
    if ($sourceHash -ne $plan.source_sha256 -or $stagedHash -ne $plan.source_sha256) { throw 'Source/staged hash mismatch; stop, retain files.' }
    if (@(Get-ChildItem -LiteralPath $mods -Force | Where-Object { $_.Name -notin @('db.json','gameproject_akina_day_dry.zip') }).Count) { throw 'Unexpected mod content appeared; stop.' }
    $gameArgs = @('-userpath',$probeRoot,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
    if (($gameArgs -join '|') -ne ($plan.argv -join '|')) { throw 'Approved argument mismatch.' }
    Write-Json ([ordered]@{Executable=$plan.executable;Args=$gameArgs;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o');SourceSHA256=$sourceHash}) (Join-Path $session 'launch.local.json')
    Write-Output 'Open Freeroam > Mount Akina, Japan > Yaseone Pass Bus Stop. Inspect only this map; quit normally when done. Stop on a load failure/crash; do not retry.'
    $gameProcess = Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $gameArgs -WindowStyle Normal -PassThru
    $launched = $true
    $gameProcess.WaitForExit()
    $exitCode = $gameProcess.ExitCode
    Write-Json ([ordered]@{Pid=$gameProcess.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'exit.local.json')
} catch {
    $failure = $_.Exception.Message
    Write-Json ([ordered]@{Error=$failure;Staged=$staged;Launched=$launched;Utc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'failure.local.json')
    Write-Warning $failure
} finally {
    # Preserve evidence on failure as well; never restore, remove, or automatically retry.
    try {
        Invoke-PythonChecked -Arguments @($snapshotTool, 'collect', $current, '--output', (Join-Path $session 'runtime'))
        & $discoveryTool -OutputPath (Join-Path $session 'discovery_after.local.json')
        Invoke-PythonChecked -Arguments @($snapshotTool, 'snapshot', '--discovery', (Join-Path $session 'discovery_after.local.json'), '--output', (Join-Path $session 'protected_after.local.json'))
        Invoke-PythonChecked -Arguments @($snapshotTool, 'compare-protected', (Join-Path $session 'protected_before.local.json'), (Join-Path $session 'protected_after.local.json'), '--output', (Join-Path $session 'protected_diff.local.json'))
        Write-Json ([ordered]@{SourceSHA256=(FileHash $plan.source_archive);StagedSHA256=$(if (Test-Path -LiteralPath $destination) { FileHash $destination } else { $null });ExpectedSHA256=$plan.source_sha256;ExitCode=$exitCode;Staged=$staged;Launched=$launched;Failure=$failure;PhysicalAcceptance='Unknown; requires human observations'}) (Join-Path $session 'closure.local.json')
        $screenRecords = @()
        foreach ($file in @(Get-ChildItem -LiteralPath (Join-Path $current 'screenshots') -File -Recurse -ErrorAction SilentlyContinue)) {
            $hash = FileHash $file.FullName
            if (-not $screensBefore.ContainsKey($file.FullName) -or $screensBefore[$file.FullName] -ne $hash) {
                $screenOut = Join-Path $session 'screenshots'
                if (-not (Test-Path -LiteralPath $screenOut)) { New-Item -ItemType Directory -Path $screenOut | Out-Null }
                $screenCopy = Join-Path $screenOut ($hash + $file.Extension)
                if (-not (Test-Path -LiteralPath $screenCopy)) { [System.IO.File]::Copy($file.FullName,$screenCopy,$false) }
                $screenRecords += [ordered]@{Source=$file.FullName;Copy=$screenCopy;SHA256=$hash;CopySHA256=(FileHash $screenCopy)}
            }
        }
        Write-Json $screenRecords (Join-Path $session 'screenshots.local.json')
        Write-Output ('Session evidence saved: ' + $session)
        Write-Output 'Stop here. Report what loaded, visual/contact/barrier observations and samples actually reached. No second start is authorized.'
    } catch {
        Write-Warning ('Evidence collection incomplete; retain all files and stop: ' + $_.Exception.Message)
    }
}
