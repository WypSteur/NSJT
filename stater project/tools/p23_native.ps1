# Human-operated ordinary Windows PowerShell outside Codex ONLY.
# Three reviewed one-start gates. No source ZIP staging or automatic transition.
param(
    [ValidateSet('Bootstrap','Control','Pair')][string]$Phase='Bootstrap',
    [switch]$Approved,
    [switch]$ValidateOnly,
    [string]$PlanPath=(Join-Path $PSScriptRoot '..\reports\p23_runtime01\plan.local.json')
)
$ErrorActionPreference='Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Explicit user approval and -Approved required; no action performed.' }
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
$python=$plan.python_executable
function Invoke-Python([string[]]$Arguments) {
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) { throw ('Evidence/preflight command failed: '+$LASTEXITCODE) }
}
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Write-Json($Value,[string]$Path) { ConvertTo-Json -InputObject $Value -Depth 40 | Set-Content -LiteralPath $Path -Encoding UTF8 }
function Assert-Protected($First,$Second) {
    if ($First.registry_userpath_override -ne $Second.registry_userpath_override -or @($First.files).Count -ne @($Second.files).Count) { throw 'Protected set/registry changed.' }
    $index=@{}; foreach ($f in $First.files) { $index[$f.path]=$f }
    foreach ($f in $Second.files) {
        $old=$index[$f.path]
        if (-not $old -or $old.sha256 -ne $f.sha256 -or $old.size_bytes -ne $f.size_bytes) { throw ('Protected contents changed: '+$f.path) }
        if ($old.mtime_ns -ne $f.mtime_ns -and $f.path -ne $plan.allowed_identical_byte_ini) { throw ('Unexpected protected timestamp: '+$f.path) }
    }
}
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use ordinary non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG is running; stop.' }
$helper=Join-Path $PSScriptRoot 'p23_runtime.py'
Invoke-Python -Arguments @($helper,'preflight',$PlanPath,$Phase)
if ($ValidateOnly) { Write-Output 'Read-only validation; no runtime profile/session/staging/launch.'; return }
if (-not $plan.authorization.$Phase -or $plan.launch_budget.$Phase -ne 1) { throw 'No recorded approval/one-start budget for this phase.' }
$root=$plan.profile; $current=$plan.effective_userpath; $mods=Join-Path $current 'mods'
$session=$plan.sessions.$Phase
$argsExact=@('-userpath',$root,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
if (($argsExact -join '|') -ne ($plan.argv -join '|')) { throw 'Reviewed arguments changed.' }
New-Item -ItemType Directory -Path $session | Out-Null
# Consume the unique attempt BEFORE staging or launch, including staging failures.
$plan.authorization.$Phase=$false
$plan.launch_budget.$Phase=0
$plan.status='Attempt consumed; stop after this phase for evidence review. No automatic transition.'
Write-Json $plan $PlanPath
$failure=$null; $exitCode=$null; $launched=$false
$runtime=Join-Path $PSScriptRoot 'p2_runtime.py'; $discover=Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
try {
    & $discover -OutputPath (Join-Path $session 'discovery_before.local.json')
    Invoke-Python -Arguments @('-c','import sys;sys.path.insert(0,sys.argv[1]);from p21_0405_runtime import validate_discovery;from p21_runtime import load;validate_discovery(load(sys.argv[2]))',$PSScriptRoot,(Join-Path $session 'discovery_before.local.json'))
    Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_before.local.json'),'--output',(Join-Path $session 'protected_before.local.json'))
    $reference=$plan.preparation_protected_snapshot
    if ($Phase -eq 'Control') { $reference=$plan.reviews.Bootstrap.protected_snapshot }
    if ($Phase -eq 'Pair') { $reference=$plan.reviews.Control.protected_snapshot }
    Assert-Protected (Get-Content -Raw -LiteralPath $reference | ConvertFrom-Json) (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_before.local.json') | ConvertFrom-Json)
    if ($Phase -eq 'Bootstrap') {
        New-Item -ItemType Directory -Path $root | Out-Null
        Invoke-Python -Arguments @('-c','import pathlib,sys;p=pathlib.Path(sys.argv[1]);assert p.resolve(strict=True)==p',$root)
    } else {
        Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'previous_runtime_preserved'))
        [IO.File]::Copy((Join-Path $mods 'db.json'),(Join-Path $session 'previous_mod_database.json'),$false)
        Invoke-Python -Arguments @($helper,'capture-baseline',$PlanPath,$Phase)
        if ($Phase -eq 'Pair') {
            $control=Join-Path $mods 'japan_p23_roads.zip'
            $archive=Join-Path $session 'archived_control'
            $saved=Join-Path $archive 'japan_p23_roads.zip'
            # Verify exact absolute endpoints before moving only this generated ZIP.
            if ([IO.Path]::GetFullPath($control) -ne [IO.Path]::GetFullPath((Join-Path $plan.effective_userpath 'mods\japan_p23_roads.zip'))) { throw 'Unexpected control archive source.' }
            if ([IO.Path]::GetFullPath($saved) -ne [IO.Path]::GetFullPath((Join-Path $plan.sessions.Pair 'archived_control\japan_p23_roads.zip'))) { throw 'Unexpected control archive destination.' }
            if (Test-Path -LiteralPath $archive) { throw 'Control archive already exists; no reuse.' }
            if ((FileHash $control) -ne $plan.packages.Control.sha256) { throw 'Active Control bytes changed before archival.' }
            New-Item -ItemType Directory -Path $archive | Out-Null
            [IO.File]::Move($control,$saved)
            if ((FileHash $saved) -ne $plan.packages.Control.sha256 -or (Test-Path -LiteralPath $control)) { throw 'Control archival verification failed.' }
        }
        $package=$plan.packages.$Phase
        if ((FileHash $package.path) -ne $package.sha256) { throw 'Reviewed road package changed before copy.' }
        $dest=Join-Path $mods 'japan_p23_roads.zip'
        [IO.File]::Copy($package.path,$dest,$false)
        if ((FileHash $dest) -ne $package.sha256 -or (FileHash $package.path) -ne $package.sha256) { throw 'Road package staging hash mismatch.' }
        if (@(Get-ChildItem -LiteralPath $mods).Count -ne 2 -or -not (Test-Path -LiteralPath (Join-Path $mods 'db.json'))) { throw 'Unexpected active mods; stop.' }
    }
    whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
    Write-Json ([ordered]@{UserProfile=$env:USERPROFILE;LocalAppData=$env:LOCALAPPDATA;Temp=$env:TEMP;Tmp=$env:TMP;Path=$env:PATH;CFreeBytes=(Get-PSDrive C).Free;DFreeBytes=(Get-PSDrive D).Free}) (Join-Path $session 'native_context.local.json')
    Write-Json ([ordered]@{Phase=$Phase;Executable=$plan.executable;Args=$argsExact;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o');RequiredStockVehicle=$plan.stock_vehicle}) (Join-Path $session 'launch.local.json')
    if ((FileHash $plan.executable) -ne $plan.executable_sha256) { throw 'Executable changed before start.' }
    if ($Phase -eq 'Bootstrap') { Write-Output 'EMPTY main menu only, then quit normally. STOP for coordinator review.' }
    else {
        Write-Output ('Open NSJT P2.3 canonical roads '+$Phase.ToLowerInvariant()+'. Use stock Cherrier Ardente S 410Q Frisson (DCT), vivace/ardente_S_410Q_DCT.pc, unchanged components. On central Akina road: stationary support, gentle rolling/steering/braking; Ctrl+P. No terrain/floor. Quit immediately on falling, invisible road or unexplained failure; no retry/reload.')
        if ($Phase -eq 'Pair') { Write-Output 'After Akina checks, approved F8/F7 only to put the SAME stock vehicle on the central Akagi patch. Stay above the road, not an edge/marking shoulder; test support/rolling/steering/braking separately, Ctrl+P. One mission only. This is diagnostic placement, never a production transition.' }
        Write-Output 'No F11/Material Editor, source changes, console mutations, graphics changes or extra map loads. Quit normally and STOP for evidence/human review.'
    }
    $proc=Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $argsExact -WindowStyle Normal -PassThru
    $launched=$true; $proc.WaitForExit(); $exitCode=$proc.ExitCode
    Write-Json ([ordered]@{Pid=$proc.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'exit.local.json')
    if ($null -eq $exitCode -or $exitCode -ne 0) { throw ('Unsuccessful/unknown exit: '+$exitCode) }
} catch {
    $failure=$_.Exception.Message
    Write-Json @{Error=$failure;Phase=$Phase;Launched=$launched} (Join-Path $session 'failure.local.json')
    Write-Warning $failure
} finally {
    $collectionErrors=@()
    $steps=@(
        { Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'runtime')) },
        { & $discover -OutputPath (Join-Path $session 'discovery_after.local.json') },
        { Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_after.local.json'),'--output',(Join-Path $session 'protected_after.local.json')) },
        { Invoke-Python -Arguments @($runtime,'compare-protected',(Join-Path $session 'protected_before.local.json'),(Join-Path $session 'protected_after.local.json'),'--output',(Join-Path $session 'protected_diff.local.json')) },
        { Assert-Protected (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_before.local.json') | ConvertFrom-Json) (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_after.local.json') | ConvertFrom-Json) },
        { Invoke-Python -Arguments @($helper,'collect',$PlanPath,$Phase) }
    )
    foreach ($step in $steps) { try { & $step } catch { $collectionErrors+=$_.Exception.Message; Write-Warning $_.Exception.Message } }
    Write-Json ([ordered]@{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Failure=$failure;CollectionErrors=$collectionErrors;Acceptance='Unknown; coordinator review plus actual stock vehicle and human contact evidence required';FurtherStartAuthorized=$false}) (Join-Path $session 'closure.local.json')
    Write-Output ('Evidence: '+$session+'. STOP. No automatic transition or retry.')
}
if ($failure -or $collectionErrors.Count) { throw 'Phase failed or evidence incomplete. Preserve state; no retry.' }
