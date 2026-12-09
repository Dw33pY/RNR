# Screenshot helper — renders the site headlessly at a given width.
# Usage:  .\assets\shot.ps1 -Page index.html -Width 1440 -Height 1000 -Out home
param(
  [string]$Page = "index.html",
  [int]$Width = 1440,
  [int]$Height = 1000,
  [string]$Out = "shot",
  [string]$Anchor = ""
)

$root = Split-Path -Parent $PSScriptRoot
$shots = Join-Path $root "_shots"
New-Item -ItemType Directory -Force -Path $shots | Out-Null

$url = "file:///" + ($root -replace '\\', '/') + "/" + $Page
if ($Anchor) { $url += "#" + $Anchor }
$file = Join-Path $shots "$Out.png"
if (Test-Path $file) { Remove-Item $file }

$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$args = @(
  "--headless=new", "--disable-gpu", "--hide-scrollbars",
  "--force-device-scale-factor=1", "--virtual-time-budget=3000",
  "--window-size=$Width,$Height", "--screenshot=$file", $url
)
& $chrome @args 2>$null | Out-Null
Start-Sleep -Milliseconds 600
if (Test-Path $file) { Write-Output "ok $file" } else { Write-Output "FAILED $file" }
