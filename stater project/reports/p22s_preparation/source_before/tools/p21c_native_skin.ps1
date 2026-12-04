# Human-operated non-elevated native PowerShell ONLY. Never launch from Codex.
# P2.1C source-equivalent skin only; completed profiles and source assets are never edited.
param(
    [ValidateSet('Bootstrap','Skin')][string]$Phase='Bootstrap',
    [switch]$Approved,
    [switch]$ValidateOnly,
    [string]$PlanPath=(Join-Path $PSScriptRoot '..\reports\p21c_runtime01\plan.local.json')
)
$ErrorActionPreference='Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Renewed explicit approval and -Approved required; no action performed.' }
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
        if ($old.mtime_ns -ne $f.mtime_ns -and $f.path -ne $plan.allowed_identical_byte_ini) { throw ('Unexpected protected timestamp: '+$f.path) }
    }
}
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use ordinary non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG is running; stop.' }
$helper=Join-Path $PSScriptRoot 'p21c_runtime.py'
Invoke-Python -Arguments @($helper,'preflight',$PlanPath,$Phase)
if ($ValidateOnly) { Write-Output 'Read-only validation only; no runtime profile/session/staging/launch.'; return }
if (-not $plan.authorization.$Phase -or $plan.launch_budget.$Phase -ne 1) { throw 'No recorded approval/one-start budget for this phase.' }
$root=$plan.profile; $current=$plan.effective_userpath; $mods=Join-Path $current 'mods'
$session=$plan.sessions.$Phase
$argsExact=@('-userpath',$root,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
if (($argsExact -join '|') -ne ($plan.argv -join '|')) { throw 'Reviewed arguments changed.' }
New-Item -ItemType Directory -Path $session | Out-Null
# The unique session marker consumes this attempt even if staging/start fails.
$failure=$null; $exitCode=$null; $launched=$false
$runtime=Join-Path $PSScriptRoot 'p2_runtime.py'; $discover=Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
try {
    & $discover -OutputPath (Join-Path $session 'discovery_before.local.json')
    Invoke-Python -Arguments @('-c','import sys;sys.path.insert(0,sys.argv[1]);from p21_0405_runtime import validate_discovery;from p21_runtime import load;validate_discovery(load(sys.argv[2]))',$PSScriptRoot,(Join-Path $session 'discovery_before.local.json'))
    Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_before.local.json'),'--output',(Join-Path $session 'protected_before.local.json'))
    $reference=$plan.preparation_protected_snapshot
    if ($Phase -eq 'Skin') { $reference=$plan.reviews.Bootstrap.protected_snapshot }
    Assert-Protected (Get-Content -Raw -LiteralPath $reference | ConvertFrom-Json) (Get-Content -Raw -LiteralPath (Join-Path $session 'protected_before.local.json') | ConvertFrom-Json)
    if ($Phase -eq 'Bootstrap') {
        New-Item -ItemType Directory -Path $root | Out-Null
        Invoke-Python -Arguments @('-c','import pathlib,sys;p=pathlib.Path(sys.argv[1]);assert p.resolve(strict=True)==p',$root)
    } else {
        Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'previous_runtime_preserved'))
        [IO.File]::Copy((Join-Path $mods 'db.json'),(Join-Path $session 'previous_mod_database.json'),$false)
        foreach ($pilot in @('akina','akagi')) {
            $source=$plan.source_packages.$pilot; $dest=Join-Path $mods (Split-Path -Leaf $source.path)
            if ((FileHash $source.path) -ne $source.sha256) { throw 'Source ZIP changed before copy.' }
            [IO.File]::Copy($source.path,$dest,$false)
            if ((FileHash $dest) -ne $source.sha256 -or (FileHash $source.path) -ne $source.sha256) { throw 'Source/staged hash mismatch.' }
        }
        $dest=Join-Path $mods 'japan_p21b_material.zip'
        [IO.File]::Copy($plan.package.path,$dest,$false)
        if ((FileHash $dest) -ne $plan.package.sha256) { throw 'Fixture staging hash mismatch.' }
    }
    whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
    Write-Json ([ordered]@{UserProfile=$env:USERPROFILE;LocalAppData=$env:LOCALAPPDATA;Temp=$env:TEMP;Tmp=$env:TMP;Path=$env:PATH;CFreeBytes=(Get-PSDrive C).Free;DFreeBytes=(Get-PSDrive D).Free}) (Join-Path $session 'native_context.local.json')
    Write-Json ([ordered]@{Phase=$Phase;Executable=$plan.executable;Args=$argsExact;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o')}) (Join-Path $session 'launch.local.json')
    if ($Phase -eq 'Bootstrap') { Write-Output 'Empty menu only, then quit normally. STOP for coordinator isolation/integrity review.' }
    else { Write-Output 'Open P2.1B material - skin only. Capture close/medium/distant and return views with F8/Ctrl+P; use F11 Windows > Material Editor for READ-ONLY namespace-specific highlight evidence, no edits or Save. Restore focus Off, quit normally and STOP. No retry/reload; no order_ab/order_ba or full-stage test.' }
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
    Write-Json ([ordered]@{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Failure=$failure;CollectionErrors=$collectionErrors;Acceptance='Unknown; coordinator log/integrity review and human evidence required';FurtherStartAuthorized=$false}) (Join-Path $session 'closure.local.json')
    Write-Output ('Evidence: '+$session+'. STOP. No automatic transition or retry.')
}
if ($failure -or $collectionErrors.Count) { throw 'Phase failed or collection incomplete. Preserve state; no retry.' }
