$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location -LiteralPath $root
if (-not $env:CARGO_HOME) { $env:CARGO_HOME = Join-Path $HOME '.cargo' }
if (-not $env:RUSTUP_HOME) { $env:RUSTUP_HOME = Join-Path $HOME '.rustup' }
$cargo = (Get-Command cargo.exe -ErrorAction SilentlyContinue).Source
if (-not $cargo) { $cargo = Join-Path $env:CARGO_HOME 'bin\cargo.exe' }
$release = Join-Path $root 'release\Gon-PDF-0.1-windows-x64'
$exe = Join-Path $root 'target\release\pdf-tools-desktop.exe'
$cli = Join-Path $root 'target\release\pdf-tools-cli.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf) -or -not (Test-Path -LiteralPath $cli -PathType Leaf)) { throw 'Build release first.' }
if (Test-Path -LiteralPath $release) { throw 'Release already exists. Package in a fresh destination.' }
$tree = & $cargo tree --target x86_64-pc-windows-gnu --locked --offline --edges normal --prefix none --format '{p}|{l}'
if ($LASTEXITCODE) { throw 'Could not inspect dependency tree' }
$licDir = Join-Path $release 'licenses'
New-Item -ItemType Directory -Force -Path $licDir | Out-Null
$lines = @('Gon PDF -- Windows x64 build dependency notices','Generated from Cargo.lock; includes normal dependencies and their notices.','Official Windows.Data.Pdf is part of Windows; its binary is not bundled.','Segoe UI / Arial are loaded from the local Windows installation, not distributed.','Build tools (Rust, GNU binutils, MSYS2) are not redistributed here.','')
$seen = @{}
$missing = @()
$registries = @(Get-ChildItem -LiteralPath (Join-Path $env:CARGO_HOME 'registry\src') -Directory)
foreach ($row in $tree) {
    if ($row -notmatch '^([-\w]+) v([0-9][^ |]+)\|(.+?)(?: \(\*\))?$') { continue }
    $name,$version,$license=$Matches[1],$Matches[2],$Matches[3]
    $key="$name-$version"
    if ($seen.ContainsKey($key)) {continue}
    $seen[$key]=$true
    $crate = $registries | ForEach-Object { Join-Path $_.FullName $key } | Where-Object { Test-Path -LiteralPath $_ -PathType Container } | Select-Object -First 1
    if (-not $crate) { throw "Missing local crate source: $key" }
    $candidates = @(Get-ChildItem -LiteralPath $crate -File)
    foreach($sub in 'fonts','licenses','LICENSES') {
        $extra=Join-Path $crate $sub
        if(Test-Path -LiteralPath $extra -PathType Container){$candidates+=@(Get-ChildItem -LiteralPath $extra -File)}
    }
    $files=@($candidates | Where-Object { $_.Name -match '(?i)^(licen[cs]e|copying|copyright|notice|ofl[.-]|ufl[.-])|license|^Hack-Regular\.txt$' } | Sort-Object FullName -Unique)
    if($name -in @('khronos_api','gl_generator','glow')) {
        $files+=@((Get-ChildItem -LiteralPath $crate -File -Recurse) | Where-Object { $_.Name -match '(?i)^(copying|copyright|notice|license)' } | Where-Object { $_.FullName -notin $files.FullName })
    }
    $upstream = switch -Regex ($name) {
        '^(eframe|egui|emath|epaint|ecolor|egui-winit|egui_glow|epaint_default_fonts)$' { 'egui-LICENSE-MIT'; 'egui-LICENSE-APACHE'; break }
        '^profiling$' { 'profiling-LICENSE-MIT'; 'profiling-LICENSE-APACHE'; break }
        '^clipboard-win$' { 'clipboard-win-LICENSE'; break }
        '^winapi-x86_64-pc-windows-gnu$' { 'winapi-LICENSE-MIT'; 'winapi-LICENSE-APACHE'; break }
    }
    foreach($u in $upstream) {
        $uf=Join-Path $root "license-sources\$u"
        if(Test-Path -LiteralPath $uf -PathType Leaf){$files+=@(Get-Item -LiteralPath $uf)}
    }
    if($files.Count -eq 0){$missing+=$key}
    $lines+="$key  |  $license  |  https://crates.io/crates/$name/$version"
    if($files.Count) {
        $dest=Join-Path $licDir $key
        New-Item -ItemType Directory -Path $dest | Out-Null
        foreach($f in $files){
            $rel=if($f.FullName.StartsWith($crate+'\',[StringComparison]::OrdinalIgnoreCase)){$f.FullName.Substring($crate.Length+1).Replace('\','--')}else{$f.Name}
            Copy-Item -LiteralPath $f.FullName -Destination (Join-Path $dest $rel)
        }
    }
}
if ($missing.Count) {
    $lines += ''
    $lines += 'Packages without separate packaged notice file:'
    $lines += $missing
}
[IO.File]::WriteAllLines((Join-Path $release 'THIRD-PARTY.txt'),[string[]]$lines,[Text.UTF8Encoding]::new($false))
$rt=Join-Path $env:RUSTUP_HOME 'toolchains\stable-x86_64-pc-windows-gnu\share\doc\rust\COPYRIGHT-library.html'
if(Test-Path -LiteralPath $rt -PathType Leaf) {
  Copy-Item -LiteralPath $rt -Destination (Join-Path $licDir 'Rust-COPYRIGHT-library.html')
}
Copy-Item -LiteralPath $exe -Destination (Join-Path $release 'Gon-PDF.exe')
Copy-Item -LiteralPath $cli,(Join-Path $root 'README.md') -Destination $release
if(Test-Path -LiteralPath (Join-Path $root 'docs\README.md') -PathType Leaf) { Copy-Item -LiteralPath (Join-Path $root 'docs') -Destination $release -Recurse }
if($missing.Count) { Write-Warning ('No notice file in source: '+($missing -join ', ')) }
Get-ChildItem -LiteralPath $release -File | Select Name,Length
