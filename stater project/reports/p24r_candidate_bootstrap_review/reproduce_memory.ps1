# Data-only regression reproduction. Never invokes BeamNG or touches a profile.
$ErrorActionPreference='Stop'
$bad=@([ordered]@{Utc='fixture';WorkingSetBytes=123;PrivateMemoryBytes=456})
$originalFailed=$false; $originalError=$null
try { $oldMax=($bad | Measure-Object -Property WorkingSetBytes -Maximum).Maximum }
catch { $originalFailed=$true; $originalError=$_.Exception.Message }
$good=@([pscustomobject][ordered]@{Utc='fixture';WorkingSetBytes=123;PrivateMemoryBytes=456},
        [pscustomobject][ordered]@{Utc='fixture2';WorkingSetBytes=789;PrivateMemoryBytes=900})
$maxWorking=($good | Measure-Object -Property WorkingSetBytes -Maximum).Maximum
$maxPrivate=($good | Measure-Object -Property PrivateMemoryBytes -Maximum).Maximum
if (-not $originalFailed -or $maxWorking -ne 789 -or $maxPrivate -ne 900) { throw 'Reproduction or corrected object-property aggregation differs from expected native PowerShell behavior.' }
[pscustomobject]@{PowerShellVersion=$PSVersionTable.PSVersion.ToString();OriginalFailed=$originalFailed;
OriginalError=$originalError;CorrectedWorkingMaximum=$maxWorking;CorrectedPrivateMaximum=$maxPrivate;
FixtureDataOnly=$true;GameStarted=$false} | ConvertTo-Json
