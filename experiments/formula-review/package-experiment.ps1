param(
    [Parameter(Mandatory=$true)] [string] $NodeExe,
    [string] $BuildName='Gon-PDF-OCR-Lab-02-preview-windows-x64'
)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
if($BuildName -notmatch '^[A-Za-z0-9-]+$'){throw 'Invalid build name'}
$out=Join-Path $root "target\$BuildName"
if(Test-Path -LiteralPath $out){throw 'Package destination already exists'}
$sourceExe=Join-Path $root 'target\release\formula-review.exe'
$ts=Join-Path $root 'ocr\node_modules\tesseract.js-core'
$model=Join-Path $root 'ocr\node_modules\@tesseract.js-data\vie\4.0.0\vie.traineddata.gz'
$NodeExe=(Resolve-Path -LiteralPath $NodeExe).Path
$nodeLicense=Join-Path (Split-Path -Parent $NodeExe) 'LICENSE'
foreach($file in $sourceExe,$model,$nodeLicense){if(!(Test-Path -LiteralPath $file -PathType Leaf)){throw "Missing $file"}}
$nodeSig=Get-AuthenticodeSignature -LiteralPath $NodeExe
if($nodeSig.Status -ne 'Valid' -or $nodeSig.SignerCertificate.Subject -notmatch 'CN=OpenJS Foundation,'){throw 'Use signed node.exe from the official Windows x64 Node distribution.'}
$moduleDest=Join-Path $out 'ocr\node_modules'
$licenses=Join-Path $out 'licenses'
New-Item -ItemType Directory -Path $moduleDest,$licenses | Out-Null
Copy-Item -LiteralPath $sourceExe -Destination (Join-Path $out 'gon-pdf-ocr.exe')
Copy-Item -LiteralPath $NodeExe -Destination (Join-Path $out 'ocr\node.exe')
Copy-Item -LiteralPath $nodeLicense -Destination (Join-Path $licenses 'node-LICENSE.txt')
Copy-Item -LiteralPath (Join-Path $root 'PORTABLE.md') -Destination (Join-Path $out 'README.md')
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
foreach($file in 'index.js','package.json','README.md','4.0.0\vie.traineddata.gz'){
    Copy-Item -LiteralPath (Join-Path $root "ocr\node_modules\@tesseract.js-data\vie\$file") -Destination (Join-Path $vieDest $file)
}
Copy-Item -LiteralPath (Join-Path $root 'ocr\tessdata-LICENSE.txt') -Destination (Join-Path $licenses 'tessdata-LICENSE.txt')

$crates=@(Get-ChildItem -LiteralPath (Join-Path $env:CARGO_HOME 'registry\src') -Directory)
if(!$crates.Count){throw 'Missing Cargo source notices'}
$tree=& cargo tree --offline --locked --manifest-path (Join-Path $root 'Cargo.toml') --prefix none --edges normal --format '{p}|{l}'
if($LASTEXITCODE -ne 0){throw 'Could not collect Rust licenses'}
$seen=@{}
$lines=@('Gon PDF OCR Lab - dependency notices','Node.js from official signed Windows build; Tesseract.js / core from pinned npm packages.','https://nodejs.org/download/release/','https://github.com/naptha/tesseract.js-core','Vietnamese model (Apache-2.0): https://github.com/naptha/tessdata/tree/gh-pages/4.0.0','This package preserves all WASM variants. Only Vietnamese model 4.0.0 is included.','')
foreach($row in $tree){
    if($row -notmatch '^([-A-Za-z_0-9]+) v([0-9][^ |]+)\|(.+?)(?: \(\*\))?$'){continue}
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
$zip=$out+'.zip'
if(Test-Path -LiteralPath $zip){throw 'Zip already exists'}
Compress-Archive -LiteralPath $out -DestinationPath $zip -CompressionLevel Fastest
Get-Item -LiteralPath $zip | Select-Object FullName,Length
Get-FileHash -LiteralPath $sourceExe,$model,$zip
