<#
.SYNOPSIS
  One-click environment bootstrap for Bronze & Jade AI Video Production Pipeline.
  Run after `git clone` on any new Windows workstation (including RTX 5060 Ti).
#>
param(
    [string]$Proxy = ""
)
$ErrorActionPreference = "Stop"
$RepoRoot = $PSScriptRoot
Set-Location $RepoRoot

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Bronze & Jade · Automated Video Pipeline Environment Setup" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Check required CLIs
foreach ($tool in @("python", "node", "npm", "ffmpeg", "ffprobe")) {
    $cmd = Get-Command $tool -ErrorAction SilentlyContinue
    if (-not $cmd) {
        Write-Error "Missing required tool '$tool' in PATH. Please install it first (see SETUP_5060Ti.md)."
        exit 1
    }
    Write-Host "[OK] $tool -> $($cmd.Source)" -ForegroundColor Green
}

# 2. Check headless Chromium / Edge availability for Playwright
$browserPaths = @(
    "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
)
$foundBrowser = $browserPaths | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($foundBrowser) {
    Write-Host "[OK] Browser -> $foundBrowser" -ForegroundColor Green
} else {
    Write-Warning "No Edge/Chrome found in standard paths. Playwright may need `npx playwright install chromium`."
}

# 3. Auto-detect local proxy if not explicitly passed
if (-not $Proxy) {
    foreach ($p in @(7897, 7890, 10809)) {
        try {
            $tcp = New-Object System.Net.Sockets.TcpClient
            $iar = $tcp.BeginConnect("127.0.0.1", $p, $null, $null)
            if ($iar.AsyncWaitHandle.WaitOne(300, $false) -and $tcp.Connected) {
                $Proxy = "http://127.0.0.1:$p"
                $tcp.Close()
                break
            }
            $tcp.Close()
        } catch {}
    }
}
if ($Proxy) {
    Write-Host "[INFO] Using detected local proxy: $Proxy" -ForegroundColor Yellow
    $env:AI_VIDEO_PROXY = $Proxy
} else {
    Write-Host "[INFO] No local proxy detected; using direct connection / domestic mirrors." -ForegroundColor Yellow
}

# 4. Install Python dependencies
Write-Host "`n[Step 1/3] Installing Python dependencies from requirements.txt..." -ForegroundColor Cyan
python -m pip install --quiet -r "$RepoRoot\requirements.txt"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# 5. Install Node.js helper packages (.tools)
Write-Host "`n[Step 2/3] Installing .tools Node packages (playwright-core, three)..." -ForegroundColor Cyan
Push-Location "$RepoRoot\.tools"
npm install --no-audit --no-fund
$npmCode = $LASTEXITCODE
Pop-Location
if ($npmCode -ne 0) { exit $npmCode }

# 6. Pre-download offline Kokoro-82M ONNX models (~115 MB total)
Write-Host "`n[Step 3/3] Ensuring Kokoro-82M offline English narration models..." -ForegroundColor Cyan
python "$RepoRoot\pipeline\01_tts_align.py" --download-only
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n============================================================" -ForegroundColor Green
Write-Host "  Setup Complete! Quick commands:" -ForegroundColor Green
Write-Host "  1) Watch existing pilot:  start episodes\ep01_dujiangyan_pilot\out\final_pilot.mp4" -ForegroundColor White
Write-Host "  2) Re-render full pilot:  .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot" -ForegroundColor White
Write-Host "  3) Create new episode:    python pipeline\new_episode.py ep02_ancient_winter" -ForegroundColor White
Write-Host "============================================================" -ForegroundColor Green
