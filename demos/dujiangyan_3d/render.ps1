# Dujiangyan 256 BC — 10s Pure-Code 3D Engineering Demo (nano-code2video Three.js stack)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force out, build | Out-Null
$env:NODE_PATH = (Resolve-Path "$PSScriptRoot\..\..\.tools\node_modules").Path
python audio.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
node capture.cjs build/silent.mp4
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
ffmpeg -v error -y -i build/silent.mp4 -i build/audio.wav `
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -movflags +faststart out/final.mp4
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Remove-Item -Recurse -Force build
Write-Output "Rendered: $((Resolve-Path out/final.mp4).Path)"
