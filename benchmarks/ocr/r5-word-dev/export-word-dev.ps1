param([Parameter(Mandatory=$true)][string]$Root,[int]$ExpectedEquationCount=1)
$ErrorActionPreference='Stop'
if (Get-Process WINWORD -ErrorAction SilentlyContinue) { throw 'Word already open; leaving user documents alone.' }
$Root=(Resolve-Path -LiteralPath $Root).Path
$exe='C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE'
$ver=(Get-Item -LiteralPath $exe).VersionInfo.FileVersion
$app=$null; $doc=$null; $oldPrinter=$null
try {
 $app=New-Object -ComObject Word.Application
 $app.Visible=$false; $app.DisplayAlerts=0; $app.AutomationSecurity=3
 $oldPrinter=$app.ActivePrinter
 foreach($group in @('free','windows')) {
  $src=Join-Path $Root "$group.docx"
  $native=Join-Path $Root "$group-export.pdf"
  $print=Join-Path $Root "$group-print.pdf"
  if ((Test-Path -LiteralPath $native) -or (Test-Path -LiteralPath $print)) { throw 'Outputs already exist.' }
  $doc=$app.Documents.Open($src,$false,$true,$false)
  if ($doc.OMaths.Count -ne $ExpectedEquationCount) { throw "Unexpected OMath count: $($doc.OMaths.Count)" }
  $doc.ExportAsFixedFormat($native,17)
  $app.ActivePrinter='Microsoft Print to PDF'
  $missing=[Type]::Missing
  $doc.PrintOut($false,$false,0,$print,$missing,$missing,0,1,$missing,0,$true,$false)
  $app.ActivePrinter=$oldPrinter
  $doc.Close(0); $doc=$null
 }
 "Word $ver | Word COM $($app.Version) build $($app.Build)"
} finally {
 if($null -ne $doc){$doc.Close(0)}
 if($null -ne $app){
  if($oldPrinter){$app.ActivePrinter=$oldPrinter}
  $app.Quit(0)
 }
}
