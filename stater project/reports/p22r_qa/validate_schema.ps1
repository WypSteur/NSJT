$ErrorActionPreference = 'Stop'
$taskSchemaPath = Join-Path $PSScriptRoot 'collada_schema_1_4_1.xsd'
$taskResults = @()
foreach ($taskFile in (Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.dae' -File)) {
  $taskMessages = New-Object 'System.Collections.Generic.List[string]'
  $taskSchemas = New-Object System.Xml.Schema.XmlSchemaSet
  $taskSchemas.XmlResolver = $null
  $taskXsdSettings = New-Object System.Xml.XmlReaderSettings
  $taskXsdSettings.DtdProcessing = [System.Xml.DtdProcessing]::Ignore
  $taskXsdSettings.XmlResolver = $null
  $taskXmlSchemaReader = [System.Xml.XmlReader]::Create((Join-Path $PSScriptRoot 'xml.xsd'), $taskXsdSettings)
  try { $null = $taskSchemas.Add('http://www.w3.org/XML/1998/namespace', $taskXmlSchemaReader) } finally { $taskXmlSchemaReader.Close() }
  try {
    $null = $taskSchemas.Add('http://www.collada.org/2005/11/COLLADASchema', $taskSchemaPath)
    $taskSchemas.Compile()
    $taskSettings = New-Object System.Xml.XmlReaderSettings
    $taskSettings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
    $taskSettings.XmlResolver = $null
    $taskSettings.ValidationType = [System.Xml.ValidationType]::Schema
    $taskSettings.Schemas = $taskSchemas
    $taskSettings.add_ValidationEventHandler({ param($sender, $e) $taskMessages.Add($e.Severity.ToString() + ': ' + $e.Message) })
    $taskReader = [System.Xml.XmlReader]::Create($taskFile.FullName, $taskSettings)
    try { while($taskReader.Read()){} } finally { $taskReader.Close() }
    $taskResults += [pscustomobject]@{File=$taskFile.Name; SchemaCompiled=$true; ValidationMessages=@($taskMessages); Passed=($taskMessages.Count -eq 0)}
  } catch { $taskResults += [pscustomobject]@{File=$taskFile.Name; SchemaCompiled=$false; Error=$_.Exception.Message; Passed=$false} }
}
$taskResults | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'schema_validation.local.json') -Encoding UTF8
$taskResults | Format-List
