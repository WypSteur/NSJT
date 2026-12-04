# Exact-file cleanup of independently reviewed generated duplicates only.
# Default is read-only validation. Never recursively deletes directories.
param(
    [string]$PlanPath=(Join-Path $PSScriptRoot '..\reports\storage_cleanup01\deletion_candidates.local.json'),
    [switch]$Execute
)
$ErrorActionPreference='Stop'
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..')).TrimEnd('\')
$planFile=(Resolve-Path -LiteralPath $PlanPath).Path
$expectedPlan=Join-Path $workspace 'reports\storage_cleanup01\deletion_candidates.local.json'
if ($planFile -ne $expectedPlan) { throw 'Only the concrete reviewed cleanup list is supported.' }
if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG is running; no cleanup.' }
$plan=Get-Content -LiteralPath $planFile -Raw | ConvertFrom-Json
if ($plan.schema -ne 'nsjt-generated-storage-cleanup-1') { throw 'Unexpected cleanup schema.' }
$allowed=@(
    (Join-Path $workspace 'build\p25_combined\release01\engineering_tree'),
    (Join-Path $workspace 'build\p25_combined\release02\engineering_tree'),
    (Join-Path $workspace 'build\p25r_combined\release02\engineering_tree')
)
$keepers=@(
    (Join-Path $workspace 'build\p25_combined\release03\engineering_tree'),
    (Join-Path $workspace 'build\p25r_combined\release01\engineering_tree')
)
function Hash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Within([string]$Path,[string[]]$Roots) {
    foreach ($r in $Roots) {
        if ($Path.StartsWith(($r+'\'),[StringComparison]::OrdinalIgnoreCase)) { return $true }
    }
    return $false
}
function Assert-Plain([string]$Path) {
    $f=[IO.Path]::GetFullPath($Path)
    if ((Resolve-Path -LiteralPath $f).Path -ne $f) { throw ('Path alias: '+$Path) }
    $walk=$f
    while ($walk) {
        $attrs=[IO.File]::GetAttributes($walk)
        if (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw ('Reparse point: '+$walk) }
        $walk=[IO.Path]::GetDirectoryName($walk.TrimEnd('\'))
    }
}
if (@($plan.allowed_roots).Count -ne 3 -or (Compare-Object $allowed @($plan.allowed_roots))) { throw 'Allowed roots changed.' }
$runtimePlanPath=Join-Path $workspace 'reports\p25r_runtime01\plan.local.json'
if ($plan.protected_runtime_plan -ne $runtimePlanPath -or (Hash $runtimePlanPath) -ne $plan.protected_runtime_plan_sha256) { throw 'Runtime plan changed since cleanup analysis.' }
$runtime=Get-Content -LiteralPath $runtimePlanPath -Raw | ConvertFrom-Json
if ($runtime.authorization.Bootstrap -or $runtime.authorization.Observation) { throw 'Keep runtime gates disarmed during cleanup.' }
$pins=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach ($key in @('source_archives','engine_code','retention','toolchain','preparation_records')) {
    foreach ($row in $runtime.$key) { if ($row.path) { [void]$pins.Add([IO.Path]::GetFullPath($row.path)) } }
}
$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$copyHashes=@{}
$total=0L
# Complete verification before the first mutation. Use native PowerShell for
# both enumeration/checking and deletion; no shell-built deletion commands.
foreach ($row in $plan.files) {
    $target=[IO.Path]::GetFullPath([string]$row.path)
    $keep=[IO.Path]::GetFullPath([string]$row.retained_copy)
    if ($target -ne $row.path -or $keep -ne $row.retained_copy -or -not (Within $target $allowed) -or -not (Within $keep $keepers)) { throw ('Target outside exact generated roots: '+$target) }
    if (-not $seen.Add($target) -or $pins.Contains($target) -or $target -eq $keep) { throw ('Duplicate/pinned target: '+$target) }
    Assert-Plain $target; Assert-Plain $keep
    $file=Get-Item -LiteralPath $target; $copy=Get-Item -LiteralPath $keep
    if ($file.PSIsContainer -or $copy.PSIsContainer -or $file.Length -ne $row.size_bytes -or $copy.Length -ne $row.size_bytes) { throw ('File/size mismatch: '+$target) }
    if ((Hash $target) -ne $row.sha256) { throw ('Target hash mismatch: '+$target) }
    if (-not $copyHashes.ContainsKey($keep)) { $copyHashes[$keep]=Hash $keep }
    if ($copyHashes[$keep] -ne $row.sha256) { throw ('Retained copy hash mismatch: '+$keep) }
    $total+=[long]$row.size_bytes
}
if ($total -ne $plan.total_logical_bytes -or $seen.Count -ne @($plan.files).Count) { throw 'Cleanup totals changed.' }
if (-not $Execute) { Write-Output ('Verified read-only: '+$seen.Count+' exact duplicate files, '+$total+' logical bytes.'); return }
$record=Join-Path (Split-Path -Parent $planFile) 'execution.local.json'
if (Test-Path -LiteralPath $record) { throw 'Preserve existing cleanup execution history; no automatic retry.' }
$before=[IO.DriveInfo]::new('C').AvailableFreeSpace
$deleted=[Collections.Generic.List[object]]::new(); $failure=$null
try {
    foreach ($row in $plan.files) {
        Remove-Item -LiteralPath ([string]$row.path) -ErrorAction Stop
        $deleted.Add($row)
    }
    foreach ($path in $copyHashes.Keys) {
        if ((Hash $path) -ne $copyHashes[$path]) { throw ('Retained copy changed: '+$path) }
    }
    foreach ($row in $plan.unique_files_kept) {
        if (-not (Test-Path -LiteralPath $row.path -PathType Leaf)) { throw ('Unique old payload missing: '+$row.path) }
    }
} catch { $failure=$_.Exception.Message }
finally {
    $result=[ordered]@{Status='Cleanup executed; review exact outcome';Failure=$failure;DeletedFileCount=$deleted.Count;DeletedFiles=$deleted.ToArray();LogicalDeletedBytes=($deleted | Measure-Object -Property size_bytes -Sum).Sum;CFreeBytesBefore=$before;CFreeBytesAfter=[IO.DriveInfo]::new('C').AvailableFreeSpace;RetainedCopiesRehashed=$copyHashes.Count;RuntimePlanUnchanged=((Hash $runtimePlanPath) -eq $plan.protected_runtime_plan_sha256);NoRecursiveDirectoryDeletion=$true;RecoveryLedger=$planFile}
    ConvertTo-Json -InputObject $result -Depth 10 | Set-Content -LiteralPath $record -Encoding UTF8
}
if ($failure) { throw $failure }
Write-Output ('Removed '+$deleted.Count+' duplicate generated files; current C free bytes: '+[IO.DriveInfo]::new('C').AvailableFreeSpace)
