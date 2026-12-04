# Human-operated ordinary native PowerShell OUTSIDE Codex. No automatic next gate.
param(
 [ValidateSet('Bootstrap','Integrated')][string]$Phase='Bootstrap',
 [switch]$Approved,[switch]$ValidateOnly,
 [string]$PlanPath='D:\NotSoJapanToge_RuntimeEvidence\p35r2_runtime01\plan.local.json'
)
$ErrorActionPreference='Stop'
if (-not $Approved -and -not $ValidateOnly) { throw 'Exact renewed approval and -Approved required.' }
if ([Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use non-elevated native PowerShell.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG already running; leave it alone.' }
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
$python=$plan.python_executable
$helper=Join-Path $PSScriptRoot 'p35r2_runtime.py'
$runtime=Join-Path $PSScriptRoot 'p2_runtime.py'
$discovery=Join-Path $PSScriptRoot 'p2_discover_runtime.ps1'
function Invoke-Python([string[]]$Arguments) { & $python -B @Arguments; if ($LASTEXITCODE -ne 0) { throw ('Evidence/preflight failed: '+$LASTEXITCODE) } }
function Write-Json($Value,[string]$Path) { ConvertTo-Json -InputObject $Value -Depth 45 | Set-Content -LiteralPath $Path -Encoding utf8 }
function FileHash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
Invoke-Python -Arguments (@($helper,'preflight',$PlanPath,$Phase) + $(if (-not $ValidateOnly) { @('--require-approval') } else { @() }))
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
  New-Item -ItemType Directory -Path (Split-Path -Parent $plan.logger.destination) -Force | Out-Null
  [IO.File]::Copy($plan.logger.path,$plan.logger.destination,$false)
  if ((FileHash $plan.contract.path) -ne $plan.contract.sha256) { throw 'Capture contract changed.' }
  [IO.File]::Copy($plan.contract.path,$plan.contract.destination,$false)
  $staged=$true
  if ((FileHash $plan.package.destination) -ne $plan.package.sha256 -or (FileHash $plan.logger.destination) -ne $plan.logger.sha256 -or (FileHash $plan.contract.destination) -ne $plan.contract.sha256) { throw 'Staged hashes differ.' }
  if (@(Get-ChildItem -LiteralPath (Join-Path $current 'mods') -Force).Count -ne 2) { throw 'Unexpected active mods.' }
  Write-Json @{Package=$plan.package;Logger=$plan.logger;Contract=$plan.contract} (Join-Path $session 'staging.local.json')
 }
 if ((FileHash $plan.executable) -ne $plan.executable_sha256) { throw 'Executable changed.' }
 $before=& $python -B $helper capacity $PlanPath $Phase --staged
 if ($LASTEXITCODE -ne 0) { throw 'Prelaunch capacity failed' }
 $before | Set-Content -LiteralPath (Join-Path $session 'capacity_prelaunch.local.json') -Encoding utf8
 if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'Game appeared; stop.' }
 whoami /all | Out-File -LiteralPath (Join-Path $session 'native_identity.txt')
 Write-Json @{Phase=$Phase;Executable=$plan.executable;Args=$argsExact;WorkingDirectory=$plan.cwd;StartUtc=(Get-Date).ToUniversalTime().ToString('o')} (Join-Path $session 'launch.local.json')
 if ($Phase -eq 'Bootstrap') { Write-Output 'MENU VIDE uniquement, puis quitter normalement. Attendre la revue; aucune carte.' }
 else {
  Write-Output 'Choisir Not so Japan Toge - P3.5R Corrected Integrated Rural Test, depart Akina Parking.'
  Write-Output 'Voiture stock Ardente S410Q Frisson (DCT); pas de F7/teleport/editeur/autre mission.'
  Write-Output 'Au depart, console GE Lua une fois: extensions.load("nsjtP35R2Integrated"); extensions.nsjtP35R2Integrated.start()'
  Write-Output 'Attendre P35R2_START_PASSED: source/world, geometrie finie et motif physique separes. P35R2_STOP: quitter sans retry.'
  Write-Output 'Conduire continument Akina -> nouvelle liaison rurale -> Akagi. Captures Ctrl+P utiles aux raccords/paysage.'
  Write-Output 'A Akagi, arreter la voiture sur la route. Les quatre vues changent seulement la camera:'
  Write-Output 'extensions.nsjtP35R2Integrated.view("akagi_whole")'
  Write-Output 'extensions.nsjtP35R2Integrated.view("akagi_edge")'
  Write-Output 'extensions.nsjtP35R2Integrated.view("akina_whole")'
  Write-Output 'extensions.nsjtP35R2Integrated.view("akina_edge")'
  Write-Output 'Apres chaque vue: attendre P35R2_VIEW_READY, Ctrl+P, puis P35R2_IMAGE_RECORDED avant la suivante.'
  Write-Output 'extensions.nsjtP35R2Integrated.resume() remet la camera, pas le vehicule.'
  Write-Output 'Puis extensions.nsjtP35R2Integrated.finish() ; quitter normalement au marqueur P35R2_CAPTURE_COMPLETE.'
  Write-Output 'Ne pas quitter sur simple echo de commande. Conserver PowerShell ouvert pour la collecte finale.'

 }
 $proc=Start-Process -FilePath $plan.executable -WorkingDirectory $plan.cwd -ArgumentList $argsExact -WindowStyle Normal -PassThru
 $launched=$true
 $memory=@()
 while (-not $proc.WaitForExit(1000)) {
  try { $proc.Refresh();$memory+=@{Utc=(Get-Date).ToUniversalTime().ToString('o');WorkingSetBytes=$proc.WorkingSet64;PrivateBytes=$proc.PrivateMemorySize64} } catch { Write-Warning 'Optional memory sample unavailable.' }
 }
 $proc.Refresh();$exitCode=$proc.ExitCode
 Write-Json @{Pid=$proc.Id;ExitCode=$exitCode;EndUtc=(Get-Date).ToUniversalTime().ToString('o')} (Join-Path $session 'exit.local.json')
 try { Write-Json $memory (Join-Path $session 'memory_samples.local.json') } catch { Write-Warning 'Optional memory output failed; native exit remains recorded.' }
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
 Write-Json @{Phase=$Phase;ExitCode=$exitCode;Launched=$launched;Staged=$staged;Failure=$failure;CollectionErrors=$collectionErrors;TestFailures=$testFailures;Acceptance='Automated evidence and human observations reviewed separately; planar wheel contact not tested';FurtherStartAuthorized=$false} (Join-Path $session 'closure.local.json')
 Write-Output ('Evidence: '+$session+'. STOP; aucune transition/retry automatique.')
}
if ($failure -or $collectionErrors.Count -or $testFailures.Count) { throw 'Echec natif ou preuves incompletes. Conserver; aucun retry.' }
