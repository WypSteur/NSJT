# Human-operated ordinary native PowerShell OUTSIDE Codex. No automatic next gate.
param(
 [ValidateSet('Bootstrap','Diagnostic')][string]$Phase='Bootstrap',
 [switch]$Approved,[switch]$ValidateOnly,
 [string]$PlanPath='D:\NotSoJapanToge_RuntimeEvidence\p34_terrain02\plan.local.json'
)
$ErrorActionPreference='Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Exact renewed approval and -Approved required.' }
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG already running; leave it alone.' }
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
$python=$plan.python_executable
$helper=Join-Path $PSScriptRoot 'p34_runtime.py'
$runtime=Join-Path $PSScriptRoot 'p2_runtime.py'
$discovery=Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
function Invoke-Python([string[]]$Arguments) { & $python -B @Arguments; if ($LASTEXITCODE -ne 0) { throw ('Evidence/preflight failed: '+$LASTEXITCODE) } }
function Write-Json($Value,[string]$Path) { ConvertTo-Json -InputObject $Value -Depth 45 | Set-Content -LiteralPath $Path -Encoding utf8 }
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
Invoke-Python -Arguments @($helper,'preflight',$PlanPath,$Phase)
if ($ValidateOnly) { Write-Output 'Read-only preflight only; no profile/staging/start.'; return }
if (-not $plan.authorization.$Phase -or $plan.launch_budget.$Phase -ne 1 -or -not $plan.approval) { throw 'No exact recorded approval/one-start budget.' }
$root=$plan.profile;$current=$plan.effective_userpath;$session=$plan.sessions.$Phase
$argsExact=@('-userpath',$root,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
if (($argsExact -join '|') -ne ($plan.argv -join '|')) { throw 'Reviewed flags changed.' }
New-Item -ItemType Directory -Path $session | Out-Null
$plan.authorization.$Phase=$false;$plan.launch_budget.$Phase=0
$plan.status='Attempt consumed; stop for coordinator evidence review; no automatic next phase.'
Write-Json $plan $PlanPath
$failure=$null;$exitCode=$null;$launched=$false;$staged=$false
try {
 & $discovery -OutputPath (Join-Path $session 'discovery_before.local.json')
 Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_before.local.json'),'--output',(Join-Path $session 'protected_before.local.json'))
 Invoke-Python -Arguments @($helper,'native-before',$PlanPath,$Phase)
 $before=& $python -B $helper capacity $PlanPath $Phase
 if ($LASTEXITCODE -ne 0) { throw 'Capacity failed' }
 $before | Set-Content -LiteralPath (Join-Path $session 'capacity_before.local.json') -Encoding utf8
 if ($Phase -eq 'Bootstrap') { New-Item -ItemType Directory -Path $root | Out-Null }
 else {
  Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'bootstrap_preserved'))
  if ((FileHash $plan.package.path) -ne $plan.package.sha256 -or (FileHash $plan.logger.path) -ne $plan.logger.sha256) { throw 'Pinned staging content changed.' }
  [IO.File]::Copy($plan.package.path,$plan.package.destination,$false)
  New-Item -ItemType Directory -Path (Split-Path -Parent $plan.logger.destination) | Out-Null
  [IO.File]::Copy($plan.logger.path,$plan.logger.destination,$false)
  $staged=$true
  if ((FileHash $plan.package.destination) -ne $plan.package.sha256 -or (FileHash $plan.logger.destination) -ne $plan.logger.sha256) { throw 'Staged hashes differ.' }
  if (@(Get-ChildItem -LiteralPath (Join-Path $current 'mods') -Force).Count -ne 2) { throw 'Unexpected active mods.' }
  Write-Json @{Package=$plan.package;Logger=$plan.logger} (Join-Path $session 'staging.local.json')
 }
 if ((FileHash $plan.executable) -ne $plan.executable_sha256) { throw 'Executable changed.' }
 $before=& $python -B $helper capacity $PlanPath $Phase
 if ($LASTEXITCODE -ne 0) { throw 'Prelaunch capacity failed' }
 $before | Set-Content -LiteralPath (Join-Path $session 'capacity_prelaunch.local.json') -Encoding utf8
 if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'Game appeared; stop.' }
 whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
 Write-Json @{Phase=$Phase;Executable=$plan.executable;Args=$argsExact;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o')} (Join-Path $session 'launch.local.json')
 if ($Phase -eq 'Bootstrap') { Write-Output 'MENU VIDE uniquement, puis quitter normalement. Attendre la revue; aucune carte.' }
 else {
  Write-Output 'Choisir P3.4 Terrain + defaults diagnostic. Aucun test de conduite, editeur ou F7.'
  Write-Output 'Console GE Lua, UNE fois: extensions.load("nsjtP34Terrain"); extensions.nsjtP34Terrain.capture()'
  Write-Output 'P34_CAPTURE_COMPLETE signifie collecte terminee, PAS test valide. P34_STOP signifie arret sans retry.'
  Write-Output 'Vues facultatives par camera seulement, une commande par vue puis Ctrl+P local:'
  Write-Output 'extensions.nsjtP34Terrain.view("p34_akina_reference")'
  Write-Output 'extensions.nsjtP34Terrain.view("p34_akina_yaw")'
  Write-Output 'extensions.nsjtP34Terrain.view("p34_akagi_reference")'
  Write-Output 'extensions.nsjtP34Terrain.view("p34_akagi_yaw")'
  Write-Output 'Apres P34_CAPTURE_COMPLETE et les vues pratiques: quitter normalement. Garder PowerShell ouvert pour collecte.'
 }
 $proc=Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $argsExact -WindowStyle Normal -PassThru
 $launched=$true;$proc.WaitForExit();$proc.Refresh();$exitCode=$proc.ExitCode
 Write-Json @{Pid=$proc.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')} (Join-Path $session 'exit.local.json')
 if ($null -eq $exitCode -or $exitCode -ne 0) { throw ('Native exit failed/unknown: '+$exitCode) }
} catch {
 $failure=$_.Exception.Message
 Write-Json @{Error=$failure;Launched=$launched;Staged=$staged} (Join-Path $session 'failure.local.json')
 Write-Warning $failure
} finally {
 $collectionErrors=@()
 foreach ($step in @(
  { Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'runtime')) },
  { & $discovery -OutputPath (Join-Path $session 'discovery_after.local.json') },
  { Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_after.local.json'),'--output',(Join-Path $session 'protected_after.local.json')) },
  { Invoke-Python -Arguments @($helper,'collect',$PlanPath,$Phase) }
 )) { try { & $step } catch { $collectionErrors+=$_.Exception.Message;Write-Warning $_.Exception.Message } }
 $testFailures=@()
 if (Test-Path -LiteralPath (Join-Path $session 'collection.local.json')) { $result=Get-Content -LiteralPath (Join-Path $session 'collection.local.json') -Raw | ConvertFrom-Json;$testFailures=@($result.test_failures) }
 Write-Json @{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Staged=$staged;Failure=$failure;CollectionErrors=$collectionErrors;TestFailures=$testFailures;Acceptance='Unknown pending coordinator and visual review';FurtherStartAuthorized=$false} (Join-Path $session 'closure.local.json')
 Write-Output ('Evidence: '+$session+'. STOP; aucune transition/retry automatique.')
}
if ($failure -or $collectionErrors.Count -or $testFailures.Count) { throw 'Echec natif ou preuves incompletes. Conserver; aucun retry.' }
