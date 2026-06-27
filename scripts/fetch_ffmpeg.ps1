# Downloads a static FFmpeg build and places ffmpeg.exe + ffprobe.exe in bin/.
# Run from the project root:  powershell -ExecutionPolicy Bypass -File scripts\fetch_ffmpeg.ps1
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$bin  = Join-Path $root "bin"
$url  = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
$zip  = Join-Path $env:TEMP "ffmpeg-vm.zip"
$tmp  = Join-Path $env:TEMP "ffmpeg-vm-extract"

New-Item -ItemType Directory -Force -Path $bin | Out-Null

if ((Test-Path (Join-Path $bin "ffmpeg.exe")) -and (Test-Path (Join-Path $bin "ffprobe.exe"))) {
    Write-Host "FFmpeg already present in bin/. Nothing to do."
    return
}

Write-Host "Downloading FFmpeg (~110 MB) ..."
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = "SilentlyContinue"
Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing

Write-Host "Extracting ..."
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
Expand-Archive -Path $zip -DestinationPath $tmp -Force

Get-ChildItem $tmp -Recurse -Include ffmpeg.exe, ffprobe.exe |
    ForEach-Object { Copy-Item $_.FullName -Destination $bin -Force }

Remove-Item $zip -Force
Remove-Item $tmp -Recurse -Force
Write-Host "Done. FFmpeg is in $bin"
