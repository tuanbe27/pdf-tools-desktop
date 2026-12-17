param([Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if (Get-Process WINWORD -ErrorAction SilentlyContinue) { throw 'Word already open; leaving user documents alone.' }
$Root=(Resolve-Path -LiteralPath $Root).Path
$ver=(Get-Item -LiteralPath 'C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE').VersionInfo.FileVersion
$app=$null; $doc=$null; $oldPrinter=$null
try {
 $app=New-Object -ComObject Word.Application
 $app.Visible=$false; $app.DisplayAlerts=0; $app.AutomationSecurity=3
 $oldPrinter=$app.ActivePrinter
 foreach($id in @('truyen-am','vuon-truong','binh-nhiet')) {
  $src=Join-Path $Root "$id.docx"
  $native=Join-Path $Root "$id-export.pdf"
  $print=Join-Path $Root "$id-print.pdf"
  if ((Test-Path -LiteralPath $native) -or (Test-Path -LiteralPath $print)) { throw 'Outputs already exist.' }
  $doc=$app.Documents.Open($src,$false,$true,$false)
  if ($doc.OMaths.Count -ne 24) { throw "Unexpected word equation count: $($doc.OMaths.Count)" }
  $doc.ExportAsFixedFormat($native,17)
  $app.ActivePrinter='Microsoft Print to PDF'
  $missing=[Type]::Missing
  $doc.PrintOut($false,$false,0,$print,$missing,$missing,0,1,$missing,0,$true,$false)
  $app.ActivePrinter=$oldPrinter
  $doc.Close(0); $doc=$null
 }
 $cv=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
 $msg="Word $ver | Word COM $($app.Version) build $($app.Build) | Windows $($cv.DisplayVersion) $($cv.CurrentBuild).$($cv.UBR)"
 [IO.File]::WriteAllText((Join-Path $Root 'versions.txt'),$msg,[Text.UTF8Encoding]::new($false))
 $msg
} finally {
 if($null -ne $doc){$doc.Close(0)}
 if($null -ne $app){
  if($oldPrinter){$app.ActivePrinter=$oldPrinter}
  $app.Quit(0)
 }
}
