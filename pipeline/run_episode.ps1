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
    [string]$OutName = "final_pilot.mp4",
    [ValidateSet("kokoro", "cosyvoice")]
    [string]$TTSBackend = "kokoro",
    [string]$CosyVoiceRoot = "",
    [string]$CosyVoiceModelDir = "",
    [string]$CosyVoicePromptWav = "",
    [switch]$CosyVoiceFP32,
    [switch]$ForceTTS,
    [ValidateSet("kenburns", "static")]
    [string]$Motion = "kenburns",
    [switch]$WithSubtitles,
    [string]$SubtitledOutName = "",
    [string]$StoryboardCopy = ""
)
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
$EpPath = if ([System.IO.Path]::IsPathRooted($EpisodeDir)) { $EpisodeDir } else { Join-Path $RepoRoot $EpisodeDir }
$ProjectPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $ProjectPython)) {
    $pythonCommand = Get-Command python -ErrorAction Stop
    $ProjectPython = $pythonCommand.Source
}

if (-not (Test-Path "$EpPath\script_plan.json")) {
    Write-Error "script_plan.json not found in $EpPath"
    exit 1
}

$OutStem = [System.IO.Path]::GetFileNameWithoutExtension($OutName)
$TotalSteps = if ($WithSubtitles) { 5 } else { 4 }

if (-not $SkipTTS) {
    Write-Host "=== [1/$TotalSteps] Audio-First Narration & Timeline Alignment ($TTSBackend) ===" -ForegroundColor Cyan
    $ttsArgs = @(
        "$RepoRoot\pipeline\01_tts_align.py",
        $EpPath,
        "--tts-backend",
        $TTSBackend
    )
    if ($TTSBackend -eq "cosyvoice") {
        if ($CosyVoiceRoot) { $ttsArgs += @("--cosyvoice-root", $CosyVoiceRoot) }
        if ($CosyVoiceModelDir) { $ttsArgs += @("--cosyvoice-model-dir", $CosyVoiceModelDir) }
        if ($CosyVoicePromptWav) { $ttsArgs += @("--cosyvoice-prompt-wav", $CosyVoicePromptWav) }
        if ($CosyVoiceFP32) { $ttsArgs += "--cosyvoice-fp32" }
        if (-not $StoryboardCopy) { $StoryboardCopy = "storyboard_cosyvoice.json" }
    }
    if ($StoryboardCopy) {
        $ttsArgs += @("--storyboard-copy", $StoryboardCopy)
    }
    if ($ForceTTS) {
        $ttsArgs += "--force-tts"
    }
    & $ProjectPython @ttsArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "=== [1/$TotalSteps] Skipping TTS (reusing existing narration_full.wav & storyboard.json) ===" -ForegroundColor Yellow
}

Write-Host "=== [2/$TotalSteps] Clean Studio Audio Mixing ===" -ForegroundColor Cyan
& $ProjectPython "$RepoRoot\pipeline\04_mix_audio.py" $EpPath
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== [3/$TotalSteps] Render UI Overlays, Continuous Animations, Covers & Assemble MP4 (motion=$Motion) ===" -ForegroundColor Cyan
& $ProjectPython "$RepoRoot\pipeline\05_assemble_video.py" $EpPath --out-name $OutName --motion $Motion
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$FinalSubtitledName = ""
if ($WithSubtitles) {
    if (-not $SubtitledOutName) { $SubtitledOutName = "${OutStem}_subtitled.mp4" }
    $FinalSubtitledName = $SubtitledOutName
    Write-Host "=== [4/$TotalSteps] Export SRT & Burn Styled Subtitles ($FinalSubtitledName) ===" -ForegroundColor Cyan
    & $ProjectPython "$RepoRoot\pipeline\07_subtitles.py" $EpPath --video-name $OutName --out-video $FinalSubtitledName
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

if (-not $SkipQC) {
    $qcStep = $TotalSteps
    Write-Host "=== [$qcStep/$TotalSteps] Automated Audiovisual QC Check ===" -ForegroundColor Cyan
    $cleanSheet = if ($OutName -eq "final_pilot.mp4") { "qc_contact_sheet.jpg" } else { "qc_${OutStem}_contact_sheet.jpg" }
    & $ProjectPython "$RepoRoot\pipeline\06_qc_check.py" $EpPath --video-name $OutName --qc-sheet-name $cleanSheet
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    if ($WithSubtitles) {
        $subStem = [System.IO.Path]::GetFileNameWithoutExtension($FinalSubtitledName)
        $subSheet = "qc_${subStem}_contact_sheet.jpg"
        $assFile = Join-Path $EpPath "build_segs\${OutStem}_subtitles.ass"
        $subQcArgs = @("$RepoRoot\pipeline\06_qc_check.py", $EpPath, "--video-name", $FinalSubtitledName, "--qc-sheet-name", $subSheet)
        if (Test-Path $assFile) { $subQcArgs += @("--ass", $assFile) }
        & $ProjectPython @subQcArgs
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
}

Write-Host "`nDONE! Outputs in $EpPath\out:" -ForegroundColor Green
Get-ChildItem "$EpPath\out" | Select-Object Name, @{N='MB';E={[math]::Round($_.Length/1MB,2)}}, LastWriteTime
