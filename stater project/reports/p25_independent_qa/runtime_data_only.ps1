$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
[System.Management.Automation.Language.Parser]::ParseFile($args[0],[ref]$tokens,[ref]$errors)|Out-Null
if($errors.Count){throw ($errors|Out-String)}
$samples=@([pscustomobject][ordered]@{WorkingSetBytes=5;PrivateMemoryBytes=2},[pscustomobject][ordered]@{WorkingSetBytes=7;PrivateMemoryBytes=4})
$maxWorkingSet=$null;$maxPrivate=$null
foreach($sample in $samples){if($null -eq $maxWorkingSet -or $sample.WorkingSetBytes -gt $maxWorkingSet){$maxWorkingSet=$sample.WorkingSetBytes};if($null -eq $maxPrivate -or $sample.PrivateMemoryBytes -gt $maxPrivate){$maxPrivate=$sample.PrivateMemoryBytes}}
if($maxWorkingSet -ne 7 -or $maxPrivate -ne 4){throw 'data-only memory summary mismatch'}
Write-Output 'PARSE_AND_DATA_ONLY_MEMORY_OK'
