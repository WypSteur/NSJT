# One approved, hash-pinned batch. Default: validate only. No recursive deletion.
param([switch]$Execute)
$ErrorActionPreference='Stop'
$root='C:\Users\WypSteur\Desktop\Not so Japan Toge\beamng-japan-codex-starter'
$evidence=Join-Path $root 'reports\storage_20261126_01'
$planPath=Join-Path $evidence 'hash_verified_candidates.local.json'
$planHash='bd56ae8424424d0e70180fe0784added54ddd3d8723cd50e6c052aa67fae8502'
$approvalPath=Join-Path $evidence 'approval.local.json'
$archive='D:\NotSoJapanToge_Archives\cleanup_20261126_01'
function Hash([string]$Path) {
    $stream=[IO.File]::OpenRead($Path);$algorithm=[Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($algorithm.ComputeHash($stream))).Replace('-','').ToLowerInvariant() }
    finally { $stream.Dispose();$algorithm.Dispose() }
}
function Plain([string]$Path) {
    if ([IO.Path]::GetFullPath($Path) -cne $Path) { throw "Noncanonical path: $Path" }
    $walk=$Path
    while ($walk) {
        if (([IO.File]::GetAttributes($walk) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Reparse path: $walk" }
        $walk=[IO.Path]::GetDirectoryName($walk)
    }
    $item=Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -or $item.LinkType) { throw "Not a plain unlinked file: $Path" }
}
function Running { if (Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue) { throw 'BeamNG is running; stop.' } }
Running
Plain $planPath
if ((Hash $planPath) -cne $planHash) { throw 'Approved candidate list changed.' }
$plan=Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
if ($plan.schema -cne 'nsjt-storage-candidate-audit/1' -or @($plan.files).Count -ne 4416 -or $plan.bytes -ne 4812807535) { throw 'Approved scope/count/size changed.' }
$pairs=@(
 @('build\p24_akina\release01\engineering_tree','build\p24_akina\release02\engineering_tree'),
 @('build\p24_akina\release03\engineering_tree','build\p24_akina\release02\engineering_tree'),
 @('build\p24r_akina\release02\runtime_tree','build\p24r_akina\release01\runtime_tree'),
 @('build\p24r_akina\release04\runtime_tree','build\p24r_akina\release03\runtime_tree')
)
$zipPairs=@{
 'build\p24r_akina\release02\not_so_japan_toge.zip'='build\p24r_akina\release01\not_so_japan_toge.zip'
 'build\p24r_akina\release04\not_so_japan_toge.zip'='build\p24r_akina\release03\not_so_japan_toge.zip'
 'build\p25r_combined\release02\not_so_japan_toge.zip'='build\p25r_combined\release01\not_so_japan_toge.zip'
 'reports\p25_release\repeat_not_so_japan_toge.zip'='build\p25_combined\release03\not_so_japan_toge.zip'
}
$targets=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$keepers=@{};$metadata=@{};$total=0L;$i=0
foreach ($row in $plan.files) {
    $target=[string]$row.path;$keep=[string]$row.retained_copy
    Plain $target;Plain $keep
    if (-not $targets.Add($target) -or $target -ieq $keep -or $row.restore_to -cne $target) { throw 'Duplicate/self target or changed restoration path.' }
    $expected=$null
    foreach ($pair in $pairs) {
        $prefix=(Join-Path $root $pair[0])+'\'
        if ($target.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)) { $expected=(Join-Path $root $pair[1])+'\'+$target.Substring($prefix.Length) }
    }
    foreach ($key in $zipPairs.Keys) { if ($target -ceq (Join-Path $root $key)) { $expected=Join-Path $root $zipPairs[$key] } }
    if (-not $expected -or $expected -cne $keep) { throw "Outside exact approved pair: $target" }
    $a=Get-Item -LiteralPath $target;$b=Get-Item -LiteralPath $keep
    if ($a.Length -ne $row.bytes -or $b.Length -ne $row.bytes -or (Hash $target) -cne $row.sha256) { throw "Target changed: $target" }
    if (-not $keepers.ContainsKey($keep)) { $keepers[$keep]=Hash $keep }
    if ($keepers[$keep] -cne $row.sha256) { throw "Keeper changed: $keep" }
    $metadata[$target]=@($a.Length,$a.LastWriteTimeUtc.Ticks)
    $total+=[long]$row.bytes;$i++
    if (($i % 500) -eq 0) { Write-Output "Verified $i / 4416" }
}
foreach ($keep in $keepers.Keys) { if ($targets.Contains($keep)) { throw 'A retained copy is also a deletion target.' } }
if ($total -ne 4812807535) { throw 'Size mismatch.' }
Write-Output "Validated 4416 exact duplicates, $total bytes; retained copies $($keepers.Count)."
if (-not $Execute) { return }
Plain $approvalPath
$approval=Get-Content -LiteralPath $approvalPath -Raw | ConvertFrom-Json
if ($approval.approved -ne $true -or $approval.plan_sha256 -cne $planHash -or $approval.scope -cne 'Only the 4416 proposed duplicate files, 4812807535 bytes') { throw 'Exact user approval absent.' }
if ((Hash (Join-Path $archive 'hash_verified_candidates.local.json')) -cne $planHash) { throw 'Restoration ledger backup absent/changed.' }
$guardPath=Join-Path $evidence 'pre_execution_guard.local.json'
$guard=Get-Content -LiteralPath $guardPath -Raw | ConvertFrom-Json
if ($guard.verdict -cne 'Passed' -or $guard.plan_sha256 -cne $planHash -or $guard.pruner_sha256 -cne (Hash $PSCommandPath)) { throw 'Final guard not reviewed for this script and plan.' }
foreach ($pin in $guard.files_to_keep) { if ($targets.Contains([string]$pin.path) -or (Hash ([string]$pin.path)) -cne $pin.sha256) { throw "Protected input changed: $($pin.path)" } }
Running
$started=Join-Path $evidence 'execution.started.local.json';$record=Join-Path $evidence 'execution.local.json';$journal=Join-Path $evidence 'deletions.jsonl'
if ((Test-Path -LiteralPath $started) -or (Test-Path -LiteralPath $record) -or (Test-Path -LiteralPath $journal)) { throw 'Attempt already exists; no automatic retry.' }
$startFree=[IO.DriveInfo]::new('C').AvailableFreeSpace
$stream=[IO.File]::Open($started,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
try { $b=[Text.Encoding]::UTF8.GetBytes((@{StartedUtc=(Get-Date).ToUniversalTime().ToString('o');PlanSHA256=$planHash;CFreeBytes=$startFree}|ConvertTo-Json));$stream.Write($b,0,$b.Length);$stream.Flush($true) } finally { $stream.Dispose() }
$writer=[IO.StreamWriter]::new([IO.File]::Open($journal,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read));$writer.AutoFlush=$true
$removed=0;$deletedBytes=0L;$failure=$null
try {
    foreach ($row in $plan.files) {
        Running
        $target=[string]$row.path;$keep=[string]$row.retained_copy
        Plain $target;Plain $keep
        $f=Get-Item -LiteralPath $target;$m=$metadata[$target]
        if ($f.Length -ne $m[0] -or $f.LastWriteTimeUtc.Ticks -ne $m[1] -or (Hash $target) -cne $row.sha256) { throw "Changed since full verification: $target" }
        if (-not (Test-Path -LiteralPath $keep -PathType Leaf)) { throw "Keeper disappeared: $keep" }
        $writer.WriteLine((@{state='intent';path=$target;sha256=$row.sha256}|ConvertTo-Json -Compress))
        Remove-Item -LiteralPath $target -ErrorAction Stop
        $removed++;$deletedBytes+=[long]$row.bytes
        $writer.WriteLine((@{state='removed';path=$target;bytes=$row.bytes;retained_copy=$keep;sha256=$row.sha256}|ConvertTo-Json -Compress))
        if (($removed % 500) -eq 0) { Write-Output "Removed $removed / 4416" }
    }
    foreach ($keep in $keepers.Keys) { Plain $keep;if ((Hash $keep) -cne $keepers[$keep]) { throw "Retained copy changed: $keep" } }
    foreach ($pin in $guard.files_to_keep) { if ((Hash ([string]$pin.path)) -cne $pin.sha256) { throw "Protected input changed after cleanup: $($pin.path)" } }
} catch { $failure=$_.Exception.Message }
finally {
    $writer.Dispose()
    $result=[ordered]@{PlanSHA256=$planHash;PrunerSHA256=(Hash $PSCommandPath);Failure=$failure;RemovedFiles=$removed;LogicalBytesRemoved=$deletedBytes;KeepersRehashed=$keepers.Count;CFreeBytesBefore=$startFree;CFreeBytesAfter=[IO.DriveInfo]::new('C').AvailableFreeSpace;FinishedUtc=(Get-Date).ToUniversalTime().ToString('o');RecursiveDeletion=$false;RestorationLedger=$planPath;Journal=$journal;HistoricalRetention='4415 removed paths remain in frozen completed P31S retention; restore or use an explicitly reviewed resolver before historical replay'}
    $result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $record -Encoding utf8
}
if ($failure) { throw $failure }
Write-Output ($result | ConvertTo-Json -Compress)
