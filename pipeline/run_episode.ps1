<#
.SYNOPSIS
  End-to-end automated episode renderer (portable across machines).
.EXAMPLE
  .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot
  .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot -SkipTTS
#>
param(
    [string]$EpisodeDir = "episodes\ep01_dujiangyan_pilot",
    [switch]$SkipTTS,
    [switch]$SkipQC,
    [string]$OutName = "final_pilot.mp4"
)
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
$EpPath = if ([System.IO.Path]::IsPathRooted($EpisodeDir)) { $EpisodeDir } else { Join-Path $RepoRoot $EpisodeDir }

if (-not (Test-Path "$EpPath\script_plan.json")) {
    Write-Error "script_plan.json not found in $EpPath"
    exit 1
}

if (-not $SkipTTS) {
    Write-Host "=== [1/4] Audio-First Narration & Timeline Alignment (Kokoro-82M) ===" -ForegroundColor Cyan
    python "$RepoRoot\pipeline\01_tts_align.py" $EpPath
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "=== [1/4] Skipping TTS (reusing existing narration_full.wav & storyboard.json) ===" -ForegroundColor Yellow
}

Write-Host "=== [2/4] Clean Studio Audio Mixing ===" -ForegroundColor Cyan
python "$RepoRoot\pipeline\04_mix_audio.py" $EpPath
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== [3/4] Render UI Overlays, Continuous Animations, Covers & Assemble MP4 ===" -ForegroundColor Cyan
python "$RepoRoot\pipeline\05_assemble_video.py" $EpPath --out-name $OutName
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (-not $SkipQC) {
    Write-Host "=== [4/4] Automated Audiovisual QC Check ===" -ForegroundColor Cyan
    python "$RepoRoot\pipeline\06_qc_check.py" $EpPath --video-name $OutName
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "`nDONE! Outputs in $EpPath\out:" -ForegroundColor Green
Get-ChildItem "$EpPath\out" | Select-Object Name, @{N='MB';E={[math]::Round($_.Length/1MB,2)}}, LastWriteTime
