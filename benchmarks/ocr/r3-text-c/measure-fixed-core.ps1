param(
  [Parameter(Mandatory=$true)][string]$NodeExe,
  [Parameter(Mandatory=$true)][string]$Runtime,
  [Parameter(Mandatory=$true)][string]$Models,
  [Parameter(Mandatory=$true)][string]$NewOutput,
  [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{64}$')][string]$TrainedSha,
  [string]$Python='python'
)
$ErrorActionPreference='Stop'
$dest=[IO.Path]::GetFullPath($NewOutput)
if(Test-Path -LiteralPath $dest){throw 'Chọn thư mục đầu ra mới.'}
$copy=Join-Path $dest 'diagnostic-runtime'
[IO.Directory]::CreateDirectory($copy)|Out-Null
$source=(Resolve-Path -LiteralPath $Runtime).Path
Copy-Item -LiteralPath (Join-Path $source 'package.json') -Destination $copy
Copy-Item -LiteralPath (Join-Path $source 'node_modules') -Destination $copy -Recurse
# Node's upstream selector ignores WorkerOptions.corePath; pin the shipped
# non-relaxed SIMD core in this isolated diagnostic copy only.
$selector=Join-Path $copy 'node_modules/tesseract.js/src/worker-script/node/getCore.js'
$selectorText="module.exports = async () => require('tesseract.js-core/tesseract-core-simd-lstm');"
[IO.File]::WriteAllText($selector,$selectorText,[Text.UTF8Encoding]::new($false))
foreach($model in 'current-int','initial-float','finetuned-int'){
  $out=Join-Path $dest $model
  & (Join-Path $PSScriptRoot '../r3-text-a/measure.ps1') -NodeExe $NodeExe -Runtime $copy -Models $Models -NewOutput $out -ModelVariant $model -TrainedSha $TrainedSha -Python $Python
  foreach($set in 'regression36','stem32'){
    if(!(Test-Path -LiteralPath (Join-Path $out "$set/scan15/score.json"))){throw "Không chấm được $model/$set."}
  }
}
