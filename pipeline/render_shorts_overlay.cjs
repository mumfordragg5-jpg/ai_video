/**
 * High-Res Transparent 9:16 (1080x1920) Shorts Overlay Renderer (Playwright)
 * Renders a crisp RGBA PNG frame with:
 *   - Top viral hook badge + 2-line high-contrast headline (safe from Shorts top UI)
 *   - Precision bronze-gold frame border around the 1080x608 16:9 center stage (y=560..1168)
 *   - Bottom funnel CTA pill directing viewers to the full episode
 *
 * Usage:
 *   node pipeline/render_shorts_overlay.cjs <config.json>
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

function findBrowser() {
  const candidates = [
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  return undefined;
}

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function buildOverlayHtml(item) {
  const stageY = Number(item.stage_y ?? 560);
  const stageH = Number(item.stage_h ?? 608);
  const ctaTop = Number(item.cta_top ?? Math.min(1560, stageY + stageH + 322));
  const kicker = esc(item.kicker || 'BRONZE & JADE · ANCIENT ENGINEERING');
  const titleLine1 = esc(item.title_line1 || '');
  const titleLine2 = esc(item.title_line2 || '');
  const ctaText = esc(item.cta_text || 'FULL 18-MIN BREAKDOWN ON BRONZE & JADE');
  const epTag = esc(item.ep_tag || 'DUJIANGYAN · 256 BC');

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 1080px; height: 1920px; overflow: hidden;
      background: transparent;
      font-family: "Segoe UI", Arial, sans-serif;
      position: relative;
    }
    /* Subtle top & bottom readability gradients over blurred background */
    .top-scrim {
      position: absolute; top: 0; left: 0; right: 0; height: ${stageY}px;
      background: linear-gradient(180deg, rgba(10,14,19,0.78) 0%, rgba(10,14,19,0.45) 78%, rgba(10,14,19,0.20) 100%);
    }
    .bottom-scrim {
      position: absolute; top: ${stageY + stageH}px; left: 0; right: 0; bottom: 0;
      background: linear-gradient(180deg, rgba(10,14,19,0.22) 0%, rgba(10,14,19,0.62) 45%, rgba(10,14,19,0.88) 100%);
    }

    /* Top Hook Header Block (safe below top status bar, centered above 16:9 stage) */
    .header {
      position: absolute;
      top: 155px; left: 56px; right: 56px;
      height: ${stageY - 190}px;
      display: flex; flex-direction: column;
      align-items: center; justify-content: center;
      text-align: center;
    }
    .kicker-pill {
      display: inline-flex; align-items: center; gap: 10px;
      background: rgba(24, 30, 38, 0.90);
      border: 2px solid rgba(226, 197, 139, 0.78);
      border-radius: 999px;
      padding: 9px 26px;
      font-size: 24px; font-weight: 800; letter-spacing: 3px;
      color: #E2C58B; text-transform: uppercase;
      box-shadow: 0 8px 24px rgba(0,0,0,0.42);
      margin-bottom: 26px;
    }
    .kicker-dot {
      width: 11px; height: 11px; border-radius: 50%;
      background: #D97736; box-shadow: 0 0 10px rgba(217,119,54,0.9);
    }
    .title-1 {
      font-size: 54px; font-weight: 900; line-height: 1.12;
      letter-spacing: 0.8px; color: #FFFFFF;
      text-transform: uppercase;
      text-shadow: 0 6px 24px rgba(0,0,0,0.68);
    }
    .title-2 {
      margin-top: 12px;
      font-size: 62px; font-weight: 900; line-height: 1.10;
      letter-spacing: 0.8px; color: #7CE0D3;
      text-transform: uppercase;
      text-shadow: 0 6px 28px rgba(0,0,0,0.75), 0 0 28px rgba(124,224,211,0.30);
    }
    .accent-bar {
      margin-top: 22px;
      width: 140px; height: 6px; border-radius: 3px;
      background: linear-gradient(90deg, #D97736, #E8BE6E, #7CE0D3);
      box-shadow: 0 3px 12px rgba(0,0,0,0.5);
    }

    /* Frame borders right along top and bottom edge of the 16:9 stage */
    .stage-frame-top {
      position: absolute; top: ${stageY - 4}px; left: 0; right: 0; height: 4px;
      background: linear-gradient(90deg, rgba(217,119,54,0.5), rgba(232,190,110,0.95), rgba(217,119,54,0.5));
      box-shadow: 0 4px 18px rgba(0,0,0,0.6);
    }
    .stage-frame-bottom {
      position: absolute; top: ${stageY + stageH}px; left: 0; right: 0; height: 4px;
      background: linear-gradient(90deg, rgba(217,119,54,0.5), rgba(232,190,110,0.95), rgba(217,119,54,0.5));
      box-shadow: 0 -4px 18px rgba(0,0,0,0.6);
    }

    /* Bottom Funnel CTA (centered cleanly below subtitles, above YouTube/TikTok bottom description bar) */
    .cta-wrap {
      position: absolute;
      top: ${ctaTop}px; left: 56px; right: 56px;
      display: flex; flex-direction: column; align-items: center; gap: 12px;
    }
    .cta-pill {
      display: inline-flex; align-items: center; gap: 14px;
      background: rgba(22, 28, 36, 0.90);
      border: 2px solid rgba(232, 190, 110, 0.72);
      border-radius: 14px;
      padding: 13px 28px;
      box-shadow: 0 8px 26px rgba(0,0,0,0.5);
    }
    .cta-play {
      width: 0; height: 0;
      border-top: 10px solid transparent;
      border-bottom: 10px solid transparent;
      border-left: 16px solid #D97736;
    }
    .cta-text {
      font-size: 24px; font-weight: 800; letter-spacing: 1.6px;
      color: #F5EFE2; text-transform: uppercase;
    }
    .ep-tag {
      font-size: 20px; font-weight: 700; letter-spacing: 3px;
      color: rgba(226, 197, 139, 0.78); text-transform: uppercase;
    }
  </style></head><body>
    <div class="top-scrim"></div>
    <div class="bottom-scrim"></div>
    <div class="header">
      <div class="kicker-pill"><span class="kicker-dot"></span><span>${kicker}</span></div>
      <div class="title-1">${titleLine1}</div>
      <div class="title-2">${titleLine2}</div>
      <div class="accent-bar"></div>
    </div>
    <div class="stage-frame-top"></div>
    <div class="stage-frame-bottom"></div>
    <div class="cta-wrap">
      <div class="cta-pill">
        <span class="cta-play"></span>
        <span class="cta-text">${ctaText}</span>
      </div>
      <div class="ep-tag">${epTag}</div>
    </div>
  </body></html>`;
}

async function main() {
  const cfgPath = process.argv[2];
  if (!cfgPath) {
    console.error('Usage: node pipeline/render_shorts_overlay.cjs <config.json>');
    process.exit(1);
  }
  const items = JSON.parse(fs.readFileSync(cfgPath, 'utf8').replace(/^\uFEFF/, ''));
  const exePath = findBrowser();
  const browser = await chromium.launch({
    executablePath: exePath,
    headless: true,
  });

  try {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    for (const item of items) {
      const outPath = path.resolve(item.overlay_png);
      fs.mkdirSync(path.dirname(outPath), { recursive: true });
      await page.setContent(buildOverlayHtml(item), { waitUntil: 'load' });
      await page.screenshot({ path: outPath, omitBackground: true });
      console.log(`Rendered overlay: ${outPath}`);
    }
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
