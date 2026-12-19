param(
    [Parameter(Mandatory=$true)] [string] $NodeExe,
    [string] $BuildName='Gon-PDF-OCR-Lab-02-preview-windows-x64',
    [switch] $FormulaOrt,
    [ValidateSet('x86_64-pc-windows-gnu','x86_64-pc-windows-msvc')] [string] $Target='x86_64-pc-windows-gnu'
)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if($BuildName -notmatch '^[A-Za-z0-9-]+$'){throw 'Invalid build name'}
$out=Join-Path $root "target\$BuildName"
$zip=$out+'.zip'
if((Test-Path -LiteralPath $out) -or (Test-Path -LiteralPath $zip)){throw 'Package destination already exists'}
# Both commands use the exact same target and features.
$buildRoot=Join-Path $root "target\package-build-$BuildName"
$sourceExe=Join-Path $buildRoot "$Target\release\formula-review.exe"
$cargoArgs=@('--offline','--locked','--manifest-path',(Join-Path $root 'Cargo.toml'),'--target',$Target,'--no-default-features')
if($FormulaOrt){$cargoArgs+=@('--features','formula-ort')}
$ts=Join-Path $root 'ocr\node_modules\tesseract.js-core'
$model=Join-Path $root 'ocr\node_modules\@tesseract.js-data\vie\4.0.0\vie.traineddata.gz'
$NodeExe=(Resolve-Path -LiteralPath $NodeExe).Path
$nodeLicense=Join-Path (Split-Path -Parent $NodeExe) 'LICENSE'
$required=@($nodeLicense)
if(!$FormulaOrt){$required+=$model}
foreach($file in $required){if(!(Test-Path -LiteralPath $file -PathType Leaf)){throw "Missing $file"}}
$nodeSig=Get-AuthenticodeSignature -LiteralPath $NodeExe
if($nodeSig.Status -ne 'Valid' -or $nodeSig.SignerCertificate.Subject -notmatch 'CN=OpenJS Foundation,'){throw 'Use signed node.exe from the official Windows x64 Node distribution.'}
& cargo build @cargoArgs --release --target-dir $buildRoot -j 2
if($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $sourceExe -PathType Leaf)){throw 'Could not build OCR Lab'}
$moduleDest=Join-Path $out 'ocr\node_modules'
$licenses=Join-Path $out 'licenses'
New-Item -ItemType Directory -Path $moduleDest,$licenses | Out-Null
Copy-Item -LiteralPath $sourceExe -Destination (Join-Path $out 'gon-pdf-ocr.exe')
Copy-Item -LiteralPath $NodeExe -Destination (Join-Path $out 'ocr\node.exe')
Copy-Item -LiteralPath $nodeLicense -Destination (Join-Path $licenses 'node-LICENSE.txt')
Copy-Item -LiteralPath (Join-Path $root 'PORTABLE.md') -Destination (Join-Path $out 'README.md')
if($FormulaOrt){
    Copy-Item -LiteralPath (Join-Path $root 'FORMULA-PACK.md') -Destination $out
    [IO.File]::AppendAllText((Join-Path $out 'README.md'), @'

### Bản thử công thức không kèm model

ZIP này không kèm DLL hay model. Đặt gói +M rời theo FORMULA-PACK.md.
Nếu dùng OCR tiếng Việt, chép đúng model vi 4.0.0 từ gói mặc định có sẵn
vào ocr\node_modules\@tesseract.js-data\vie\4.0.0\vie.traineddata.gz.
'@)
}
Copy-Item -LiteralPath (Join-Path $root 'ocr\run.cjs') -Destination (Join-Path $out 'ocr\run.cjs')
Copy-Item -LiteralPath (Join-Path $root 'ocr\suggestions.cjs') -Destination (Join-Path $out 'ocr\suggestions.cjs')
Copy-Item -LiteralPath (Join-Path $root 'ocr\package-lock.json') -Destination (Join-Path $out 'ocr\package-lock.json')
Get-ChildItem -LiteralPath (Join-Path $root 'ocr\node_modules') -Directory | Where-Object { $_.Name -notin @('tesseract.js-core','@tesseract.js-data') -and $_.Name -notlike '.*' } | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $moduleDest -Recurse
}
$coreDest=Join-Path $moduleDest 'tesseract.js-core'
$vieDest=Join-Path $moduleDest '@tesseract.js-data\vie'
New-Item -ItemType Directory -Path $coreDest,(Join-Path $vieDest '4.0.0') | Out-Null
Get-ChildItem -LiteralPath $ts -File | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $coreDest }
$vieFiles=@('index.js','package.json','README.md')
if(!$FormulaOrt){$vieFiles+='4.0.0\vie.traineddata.gz'}
foreach($file in $vieFiles){
    Copy-Item -LiteralPath (Join-Path $root "ocr\node_modules\@tesseract.js-data\vie\$file") -Destination (Join-Path $vieDest $file)
}
Copy-Item -LiteralPath (Join-Path $root 'ocr\tessdata-LICENSE.txt') -Destination (Join-Path $licenses 'tessdata-LICENSE.txt')

$crates=@(Get-ChildItem -LiteralPath (Join-Path $env:CARGO_HOME 'registry\src') -Directory)
if(!$crates.Count){throw 'Missing Cargo source notices'}
$tree=& cargo tree @cargoArgs --prefix none --edges normal,build --format '{p}|{l}'
if($LASTEXITCODE -ne 0){throw 'Could not collect Rust licenses'}
$seen=@{}
$lines=@('Gon PDF OCR Lab - dependency notices','Node.js from official signed Windows build; Tesseract.js / core from pinned npm packages.','https://nodejs.org/download/release/','https://github.com/naptha/tesseract.js-core','Vietnamese model (Apache-2.0): https://github.com/naptha/tessdata/tree/gh-pages/4.0.0','This package preserves all WASM variants.')
if($FormulaOrt){$lines+='Rust feature: formula-ort. No OCR models or ORT DLL are included.'}
else{$lines+='Rust features: default (none). Only Vietnamese model 4.0.0 is included.'}
$lines+=''
foreach($row in $tree){
    if($row -match '^formula-review v'){continue}
    if($row -notmatch '^([-A-Za-z_0-9]+) v([0-9][^ |]+)(?: \(proc-macro\))?\|(.+?)(?: \(\*\))?$'){throw "Unexpected license row: $row"}
    $name=$Matches[1]; $version=$Matches[2]; $spdx=$Matches[3]
    if($name -eq 'formula-review'){continue}
    $key="$name-$version"
    if($seen.ContainsKey($key)){continue}
    $seen[$key]=$true
    $lines+="$key | $spdx | https://crates.io/crates/$name/$version"
    $crate=$crates | ForEach-Object { Join-Path $_.FullName $key } | Where-Object { Test-Path -LiteralPath $_ -PathType Container } | Select-Object -First 1
    if(!$crate){throw "Missing source crate $key"}
    $notice=New-Item -ItemType Directory -Path (Join-Path $licenses $key)
    $files=@(Get-ChildItem -LiteralPath $crate -File | Where-Object { $_.Name -match '^(license|notice|copying|copyright)' })
    if(!$files.Count){throw "Missing packaged notice $key"}
    foreach($f in $files){Copy-Item -LiteralPath $f.FullName -Destination $notice.FullName}
}
[IO.File]::WriteAllLines((Join-Path $licenses 'THIRD-PARTY.txt'),[string[]]$lines)
if($FormulaOrt -and (!($seen.Keys -match '^ort-[0-9]') -or !($seen.Keys -match '^ort-sys-'))){
    throw 'Missing required formula-ort notices'
}
if($FormulaOrt -and (Get-ChildItem -LiteralPath $out -File -Recurse |
    Where-Object {$_.Name -match '\.(dll|onnx|ort|pdiparams|traineddata)(\.gz)?$'})){
    throw 'The formula package cannot include model weights or DLLs'
}
Compress-Archive -LiteralPath $out -DestinationPath $zip -CompressionLevel Fastest
Get-Item -LiteralPath $zip | Select-Object FullName,Length
$artifacts=@($sourceExe,$zip)
if(!$FormulaOrt){$artifacts+=$model}
Get-FileHash -LiteralPath $artifacts
