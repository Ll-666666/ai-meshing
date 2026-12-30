param([ValidateSet('series','fine','refs','local','budget','lean','trim')][string]$Name='series',
      [string]$Bin='D:\COMSOL62\Multiphysics\bin\win64')
$Runs=switch ($Name) {
    trim {'solve("trim",0,2,3);solve("trimFine",0,2,1);'}
    lean {'solve("lean",0,2,3);solve("leanFine",0,2,1);'}
    budget {'solve("budget",0,2,3);solve("budgetFine",0,2,1);'}
    series {'solve("native",5,2,3);solve("native",4,2,1);solve("native",3,2,1);solve("native",2,2,1);solve("geo150",0,2,1);solve("plan150",0,2,1);solve("geo",0,2,2);solve("plan",0,2,2);'}
    fine {'solve("native",1,2,1);solve("geo80",0,2,1);solve("plan80",0,2,1);'}
    refs {'solve("native",2,3,1);'}
    local {'solve("ref",60,3,1);'}
}
$ErrorActionPreference="Stop"
$dir="$HOME\.comsol\v62\applications\files\user\ai-mesh-061"
$work="exports/bench/$Name"
New-Item -ItemType Directory -Force $work | Out-Null
$code=(Get-Content Bench.java.in -Raw).Replace('@DIR@',$dir.Replace('\','/')).Replace('@RUNS@',$Runs)
Push-Location $work
try{
Set-Content Bench.java $code -Encoding ascii
& "$Bin\comsolcompile.exe" Bench.java
if ($LASTEXITCODE -or !(Test-Path Bench.class) -or (Get-Item Bench.class).LastWriteTime -lt (Get-Item Bench.java).LastWriteTime) {throw 'compile'}
& "$Bin\comsolbatch.exe" -np 4 -inputfile Bench.class -batchlog run.log -nosave | Tee-Object output.txt
Get-Content run.log -Tail 14
if ($LASTEXITCODE -or @(Select-String -Path output.txt -Pattern '^DONE ').Count -ne [regex]::Matches($Runs,'solve\(').Count) {throw "Incomplete calculation. Inspect run.log and output.txt"}
if ($Name -eq 'series') {
    New-Item -ItemType Directory -Path ../results -Force | Out-Null
    foreach ($id in 'native5p2','geo0p2','plan0p2') {Copy-Item "$dir/$id.mph" ../results}
}
} finally {Pop-Location}
