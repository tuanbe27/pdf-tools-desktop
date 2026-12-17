param(
  [Parameter(Mandatory=$true)][string]$NodeExe,
  [Parameter(Mandatory=$true)][string]$Runtime,
  [Parameter(Mandatory=$true)][string]$Models,
  [Parameter(Mandatory=$true)][string]$NewOutput,
  [string]$Python = 'python',
  [ValidateSet('current-int','initial-float','finetuned-int')][string]$ModelVariant,
  [ValidatePattern('^[a-f0-9]{64}$')][string]$TrainedSha
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$NodeExe=(Resolve-Path -LiteralPath $NodeExe).Path
$Runtime=(Resolve-Path -LiteralPath $Runtime).Path
$Models=(Resolve-Path -LiteralPath $Models).Path
$dest=[IO.Path]::GetFullPath($NewOutput)
if(Test-Path -LiteralPath $dest){throw 'Chọn thư mục đầu ra mới.'}
[IO.Directory]::CreateDirectory($dest) | Out-Null
$scratch=Join-Path $dest 'rasters'
[IO.Directory]::CreateDirectory($scratch) | Out-Null
$utf8=[Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Drawing

$preset = @(
 @('base1',6,0,'vie',1.0,0,0,$false),
 @('scan15',6,0,'vie',1.5,0,0,$false),
 @('psm7',7,0,'vie',1.5,0,0,$false),
 @('spaces',6,1,'vie',1.5,0,0,$false),
 @('eng',6,0,'vie+eng',1.5,0,0,$false),
 @('grc',6,0,'vie+grc',1.5,0,0,$false),
 @('words',6,0,'vie',1.5,0,0,$true),
 @('scan2',6,0,'vie',2.0,0,0,$false),
 @('border15',6,0,'vie',1.5,15,0,$false),
 @('sauvola',6,0,'vie',1.5,0,2,$false)
)
$sets=@(
 @{Name='regression36'; Expected=Join-Path $root 'benchmarks/ocr/expected.json'; Folder=Join-Path $root 'benchmarks/ocr/crops'; Pattern='^[AMP][0-9]{2}-text-(clear|scan)$'; Count=36},
 @{Name='stem32'; Expected=Join-Path $root 'benchmarks/ocr/vie-stem-holdout/expected.json'; Folder=Join-Path $root 'benchmarks/ocr/vie-stem-holdout/inputs'; Pattern='^H[0-9]{2}-text-(clear|scan)$'; Count=32}
)

function Convert-Crop($inputFile,[double]$scale,[int]$border,$newFile) {
  $src=[Drawing.Image]::FromFile($inputFile)
  try{
    $w=[int][Math]::Round($src.Width*$scale); $h=[int][Math]::Round($src.Height*$scale)
    $dw=$w+2*$border; $dh=$h+2*$border
    if($dw*$dh -gt 8000000){throw 'Quá 8 triệu điểm ảnh.'}
    $bitmap=[Drawing.Bitmap]::new($dw,$dh)
    try{
      $g=[Drawing.Graphics]::FromImage($bitmap)
      try {
        $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.Clear([Drawing.Color]::White)
        $g.DrawImage($src,$border,$border,$w,$h)
      } finally {$g.Dispose()}
      $bitmap.Save($newFile,[Drawing.Imaging.ImageFormat]::Png)
    } finally {$bitmap.Dispose()}
  } finally {$src.Dispose()}
}

foreach($set in $sets){
  $setOut=Join-Path $dest $set.Name
  [IO.Directory]::CreateDirectory($setOut) | Out-Null
  $files=@(Get-ChildItem -LiteralPath $set.Folder -File | Where-Object {$_.Extension -eq '.png' -and $_.BaseName -match $set.Pattern} | Sort-Object Name)
  if($files.Count -ne $set.Count){throw "Thiếu hoặc thừa ảnh dev: $($set.Name)."}
  foreach($p in $preset){
    if($ModelVariant -and $p[0] -ne 'scan15'){continue}
    $config=[ordered]@{name=$p[0];psm=$p[1];spaces=$p[2];language=$p[3];scale=$p[4];white_border_px=$p[5];threshold=$p[6];lexicon=$p[7]}
    $job=Join-Path $scratch "$($set.Name)-$($config.name)"
    [IO.Directory]::CreateDirectory($job) | Out-Null
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $items=@(foreach($file in $files){
      $f=$file.FullName
      if($config.scale -ne 1 -or $config.white_border_px -ne 0){
        $f=Join-Path $job $file.Name
        Convert-Crop $file.FullName $config.scale $config.white_border_px $f
      }
      @{id=$file.BaseName;file=$f}
    })
    $timer.Stop()
    $man=Join-Path $job 'manifest.json'
    $input=[ordered]@{config=$config;items=$items;preprocessingMs=$timer.Elapsed.TotalMilliseconds}
    [IO.File]::WriteAllText($man,($input|ConvertTo-Json -Depth 4),$utf8)
    $out=Join-Path $setOut $config.name
    $variantArgs=if($ModelVariant){ @($ModelVariant,$TrainedSha) }else{ @() }
    & $NodeExe (Join-Path $PSScriptRoot 'run.cjs') $man $out $Models $Runtime @variantArgs
    if($LASTEXITCODE){
      Write-Warning "Không chạy được $($set.Name)/$($config.name): $LASTEXITCODE."
      continue
    }
    $scoreArgs=@((Join-Path $root 'benchmarks/ocr/score.py'),(Join-Path $out 'predictions.json'),'--kind','text','--out',(Join-Path $out 'score.json'))
    if($set.Name -eq 'stem32') { $scoreArgs+=@('--expected',$set.Expected) }
    & $Python @scoreArgs
    if($LASTEXITCODE) {throw 'Không chấm được dự đoán.'}
  }
}
