param([Parameter(Mandatory=$true)][string]$OutputDirectory)

$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $OutputDirectory).Path
$source=Join-Path $root 'word-omml.docx'
$dest=Join-Path $root 'word-omml.pdf'
if (!(Test-Path -LiteralPath $source -PathType Leaf)) { throw 'Không tìm thấy tệp phiếu tự soạn.' }
if (Test-Path -LiteralPath $dest) { throw 'Không ghi đè PDF đã tồn tại.' }
if (Get-Process WINWORD -ErrorAction SilentlyContinue) { throw 'Word đang mở. Không tự đóng Word của người dùng.' }

$app=$null
$doc=$null
try {
    $app=New-Object -ComObject Word.Application
    $app.Visible=$false
    $app.DisplayAlerts=0
    $app.AutomationSecurity=3
    $doc=$app.Documents.Open($source,$false,$true,$false)
    if ($doc.OMaths.Count -ne 8) { throw "OMML count $($doc.OMaths.Count) != 8" }
    $doc.ExportAsFixedFormat($dest,17)
    Write-Output "Word $($app.Version), build $($app.Build), $($doc.OMaths.Count) equations"
} finally {
    if ($null -ne $doc) { $doc.Close(0) }
    if ($null -ne $app) { $app.Quit(0) }
}