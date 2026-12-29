param(
  [string]$Folder="exports",
  [string]$Bin="D:\COMSOL62\Multiphysics\bin\win64",
  [string]$AppFiles="$HOME\.comsol\v62\applications\files\user"
)
$ErrorActionPreference="Stop"
$folderPath=(Resolve-Path -LiteralPath $Folder).Path
$job="am_"+[guid]::NewGuid().ToString("N").Substring(0,10)
$stage=Join-Path $AppFiles $job
$work=Join-Path $folderPath $job
New-Item -ItemType Directory -Path $stage,$work | Out-Null
Copy-Item (Join-Path $folderPath "mesh.mphtxt") $stage
$code=Get-Content (Join-Path $folderPath "ImportMesh.java") -Raw -Encoding utf8
$code=$code.Replace($folderPath.Replace('\','/'),$stage.Replace('\','/'))
$meta=Get-Content (Join-Path $folderPath "groups.json") -Raw -Encoding utf8 | ConvertFrom-Json
Push-Location $work
try {
  foreach ($pass in "ImportMesh","CheckMesh") {
    if ($pass -eq "CheckMesh") {
      Copy-Item ImportMesh_Model.mph (Join-Path $stage "saved.mph")
      $code=$code.Replace("class ImportMesh","class CheckMesh").Replace("reload = false","reload = true")
    }
    [IO.File]::WriteAllText((Join-Path $work "$pass.java"),$code)
    & "$Bin\comsolcompile.exe" "$pass.java"
    if ($LASTEXITCODE -or !(Test-Path "$pass.class")) {throw "Compile failed: $pass"}
    $lines=& "$Bin\comsolbatch.exe" -inputfile "$pass.class" -outputfile "$pass.mph" -batchlog "$pass.log" -np 2
    $rc=$LASTEXITCODE
    $lines | Set-Content "$pass.txt" -Encoding utf8
    $lines | Select-String '^(MESH|RANGE|BOUNDARIES)'
    if ($rc -or !($lines -match 'MESH_VERIFIED') -or !(Test-Path "${pass}_Model.mph")) {
      Get-Content "$pass.log" -Tail 18
      throw "COMSOL failed: $pass"
    }
  }
  $rows=foreach ($line in $lines) {
    if ($line -match '^GROUP (\S+) (\d+) (\d+) (\S+)') {
      $g=$meta.groups | Where-Object name -eq $Matches[1]
      [pscustomobject]@{name=$Matches[1];gmsh=$g.physical;comsol=$Matches[2];triangles=$Matches[3];area_mm2=$Matches[4]}
    }
    if ($line -match '^RANGE (\d) (\S+) (\S+)') {
      $axis=[int]$Matches[1]
      if ([math]::Abs([double]$Matches[2]-$meta.bounds[0][$axis]) -gt 1e-6 -or
          [math]::Abs([double]$Matches[3]-$meta.bounds[1][$axis]) -gt 1e-6) {throw "Dimension mismatch"}
    }
  }
  if ($rows.Count -ne $meta.groups.Count) {throw "Missing boundary mapping"}
  $rows | Export-Csv ../boundaries.csv -NoTypeInformation -Encoding utf8
  Copy-Item ImportMesh_Model.mph ../AI_Meshing.mph
  Write-Output "Verified import and reload: $work"
} finally {Pop-Location}
