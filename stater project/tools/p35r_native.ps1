# Human-operated non-elevated native PowerShell OUTSIDE Codex. No automatic next gate.
param(
 [ValidateSet('Bootstrap','Witness')][string]$Phase='Bootstrap',
 [switch]$Approved,[switch]$ValidateOnly,
 [string]$PlanPath='D:\NotSoJapanToge_RuntimeEvidence\p35r_forest02\plan.local.json'
)
$ErrorActionPreference='Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Exact renewed approval required.' }
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG already running; leave it alone.' }
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
$python=$plan.python_executable
$helper=Join-Path $PSScriptRoot 'p35r_runtime.py'
$runtime=Join-Path $PSScriptRoot 'p2_runtime.py'
$discovery=Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
function Invoke-Python([string[]]$Arguments) { & $python -B @Arguments; if ($LASTEXITCODE -ne 0) { throw ('Evidence/preflight failed: '+$LASTEXITCODE) } }
function Write-Json($Value,[string]$Path) { ConvertTo-Json -InputObject $Value -Depth 45 | Set-Content -LiteralPath $Path -Encoding utf8 }
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
Invoke-Python -Arguments (@($helper,'preflight',$PlanPath,$Phase) + $(if (-not $ValidateOnly) { @('--require-approval') } else { @() }))
if ($ValidateOnly) { Write-Output 'Read-only validation; no profile/staging/start.'; return }
if (-not $plan.authorization.$Phase -or $plan.launch_budget.$Phase -ne 1 -or -not $plan.approval) { throw 'No exact approval/one-start budget.' }
$root=$plan.profile;$current=$plan.effective_userpath;$session=$plan.sessions.$Phase
$argsExact=@('-userpath',$root,'-nosteam','-notelemetry','-nosubmitcrashreport','-nocmdlistener')
if (($argsExact -join '|') -ne ($plan.argv -join '|')) { throw 'Reviewed flags changed.' }
New-Item -ItemType Directory -Path $session | Out-Null
$plan.authorization.$Phase=$false;$plan.launch_budget.$Phase=0
$plan.status='Attempt consumed; mandatory coordinator review; no retry/automatic transition.'
Write-Json $plan $PlanPath
$failure=$null;$exitCode=$null;$launched=$false;$staged=$false
try {
 & $discovery -OutputPath (Join-Path $session 'discovery_before.local.json')
 Invoke-Python -Arguments @($runtime,'snapshot','--discovery',(Join-Path $session 'discovery_before.local.json'),'--output',(Join-Path $session 'protected_before.local.json'))
 Invoke-Python -Arguments @($helper,'native-before',$PlanPath,$Phase)
 Invoke-Python -Arguments @($helper,'capacity',$PlanPath,$Phase)
 if ($Phase -eq 'Bootstrap') { New-Item -ItemType Directory -Path $root | Out-Null }
 else {
  Invoke-Python -Arguments @($runtime,'collect',$current,'--output',(Join-Path $session 'bootstrap_preserved'))
  if ((FileHash $plan.package.path) -ne $plan.package.sha256) { throw 'Pinned witness package changed.' }
  [IO.File]::Copy($plan.package.path,$plan.package.destination,$false)
  $staged=$true
  if ((FileHash $plan.package.destination) -ne $plan.package.sha256) { throw 'Staged hash mismatch.' }
  if (@(Get-ChildItem -LiteralPath (Join-Path $current 'mods') -Force).Count -ne 2) { throw 'Unexpected active mods.' }
  Write-Json @{Package=$plan.package} (Join-Path $session 'staging.local.json')
 }
 Invoke-Python -Arguments @($helper,'capacity',$PlanPath,$Phase,'--staged')
 if ((FileHash $plan.executable) -ne $plan.executable_sha256) { throw 'Executable changed.' }
 if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'Game appeared; stop.' }
 whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
 Write-Json @{Phase=$Phase;Executable=$plan.executable;Args=$argsExact;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o')} (Join-Path $session 'launch.local.json')
 if ($Phase -eq 'Bootstrap') { Write-Output 'MENU VIDE uniquement, puis quitter normalement. Attendre ma revue; aucune carte.' }
 else {
  Write-Output 'Choisir NSJT P3.5R Forest Rotation Witness - NOT DRIVABLE dans Freeroam.'
  Write-Output 'Rester immobile sur le petit support diagnostique. Aucun test de conduite, F7, editeur ou changement de carte.'
  Write-Output 'Console GE Lua, une seule commande:'
  Write-Output 'extensions.load("nsjtP35rForest"); extensions.nsjtP35rForest.capture()'
  Write-Output 'Attendre P35R_FOREST_CAPTURE_COMPLETE puis quitter normalement. P35R_FOREST_STOP: quitter sans retry.'
  Write-Output 'Une foret hors vue depuis le support est normale; le logger lit ses bases sans deplacer camera/vehicule.'
 }
 # Visible interactive game window is intentional for this approved human test.
 $proc=Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $argsExact -WindowStyle Normal -PassThru
 $launched=$true;$proc.WaitForExit();$proc.Refresh();$exitCode=$proc.ExitCode
 Write-Json @{Pid=$proc.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')} (Join-Path $session 'exit.local.json')
 if ($null -eq $exitCode -or $exitCode -ne 0) { throw ('Native exit nonzero/unknown: '+$exitCode) }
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
 Write-Json @{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Staged=$staged;Failure=$failure;CollectionErrors=$collectionErrors;TestFailures=$testFailures;Acceptance='Read-only Forest witness only';FurtherStartAuthorized=$false} (Join-Path $session 'closure.local.json')
 Write-Output ('Evidence: '+$session+'. STOP; aucune transition/retry automatique.')
}
if ($failure -or $collectionErrors.Count -or $testFailures.Count) { throw 'Echec natif ou preuves incompletes. Conserver; aucun retry.' }
