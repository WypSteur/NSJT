# Read-only installation/profile discovery. Writes metadata to reports only.
param([string]$OutputPath = 'reports/p2/runtime/discovery.local.json')
$ErrorActionPreference = 'Stop'
$steam = Get-ItemProperty -LiteralPath 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue
$libraryRoots = @()
if ($steam.SteamPath) {
    $libraryRoots += $steam.SteamPath
    $libraryFile = Join-Path $steam.SteamPath 'steamapps\libraryfolders.vdf'
    if (Test-Path -LiteralPath $libraryFile) {
        $vdfText = Get-Content -LiteralPath $libraryFile -Raw
        foreach ($match in [regex]::Matches($vdfText, '"path"\s+"([^"]+)"')) {
            $libraryRoots += $match.Groups[1].Value.Replace('\\','\')
        }
    }
}
$installs = @()
foreach ($libraryRoot in ($libraryRoots | Select-Object -Unique)) {
    $manifest = Join-Path $libraryRoot 'steamapps\appmanifest_284160.acf'
    if (-not (Test-Path -LiteralPath $manifest)) { continue }
    $manifestText = Get-Content -LiteralPath $manifest -Raw
    $dirMatch = [regex]::Match($manifestText, '"installdir"\s+"([^"]+)"')
    $buildMatch = [regex]::Match($manifestText, '"buildid"\s+"([^"]+)"')
    if (-not $dirMatch.Success) { continue }
    $installRoot = Join-Path $libraryRoot ('steamapps\common\' + $dirMatch.Groups[1].Value)
    $exe = Join-Path $installRoot 'Bin64\BeamNG.drive.x64.exe'
    if (-not (Test-Path -LiteralPath $exe)) { continue }
    $exeItem = Get-Item -LiteralPath $exe
    $startup = Join-Path $installRoot 'startup.ini'
    $startupUserPath = $null
    if (Test-Path -LiteralPath $startup) {
        foreach ($line in (Get-Content -LiteralPath $startup)) {
            if ($line -match '^\s*UserPath\s*=\s*(.*)$') { $startupUserPath = $Matches[1].Trim() }
        }
    }
    $installs += [pscustomobject]@{install_root=$installRoot;executable=$exe;product_version=$exeItem.VersionInfo.ProductVersion;file_version=$exeItem.VersionInfo.FileVersion;executable_size_bytes=$exeItem.Length;executable_sha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLower();steam_buildid=$buildMatch.Groups[1].Value;manifest_path=$manifest;startup_ini=$startup;startup_userpath=$startupUserPath}
}
$globalIni = Join-Path $env:LOCALAPPDATA 'BeamNG\BeamNG.drive.ini'
$iniValues = @{}
if (Test-Path -LiteralPath $globalIni) {
    foreach ($line in (Get-Content -LiteralPath $globalIni)) {
        if ($line -match '^\s*(version|installPath|userFolder)\s*=\s*(.*?)\s*$') { $iniValues[$Matches[1]] = $Matches[2] }
    }
}
$profile = Join-Path $env:LOCALAPPDATA 'BeamNG\BeamNG.drive\current'
$profileReason = 'documented default; no active userFolder INI key'
if ($iniValues.ContainsKey('userFolder') -and $iniValues['userFolder']) {
    $value = $iniValues['userFolder']
    $profile = if ([IO.Path]::IsPathRooted($value)) { $value } else { Join-Path (Split-Path -Parent $globalIni) $value }
    $profileReason = 'global INI userFolder key'
}
$beamRegistry = Get-ItemProperty -LiteralPath 'HKCU:\Software\BeamNG\BeamNG.drive' -ErrorAction SilentlyContinue
$processes = @(Get-Process -Name 'BeamNG*' -ErrorAction SilentlyContinue | ForEach-Object { [pscustomobject]@{name=$_.ProcessName;pid=$_.Id} })
$record = [ordered]@{status='Observed';discovery_method='read-only Steam library manifests, PE metadata, documented global INI, registry and process inventory';installs=@($installs);global_ini=$globalIni;global_ini_values=$iniValues;normal_profile=$profile;normal_profile_exists=(Test-Path -LiteralPath $profile);normal_profile_reason=$profileReason;registry_userpath_override=$beamRegistry.userpath_override;running_beamng_processes=$processes;proposed_isolation_root=(Join-Path $env:LOCALAPPDATA 'BeamNG_P2');game_launched=$false;profile_modified=$false}
$parent = Split-Path -Parent $OutputPath
if ($parent) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
$record | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $OutputPath -Encoding utf8
Write-Output ('Found {0} installation(s); read-only discovery saved to {1}' -f $installs.Count,$OutputPath)
