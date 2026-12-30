/**
 * Bronze & Jade (@BronzeAndJade) Official YouTube Channel Branding Kit Renderer (Playwright)
 * Uses the canonical Bronze-and-Jade Conical Hat Stickman mascot (`protagonist_v2_alpha.png`):
 *   1. `avatar_800x800.png`          — 800x800 YouTube profile picture (circular-crop safe)
 *   2. `avatar_size_qa.png`          — Multi-size QA preview (280px / 112px / 48px light-mode comment)
 *   3. `banner_2560x1440.jpg`        — 2560x1440 multi-device YouTube banner (1546x423 safe zone)
 *   4. `banner_safezone_preview.jpg` — Multi-device crop lines QA preview
 *   5. `watermark_150x150.png`       — 150x150 transparent circular video watermark
 *
 * Usage:
 *   NODE_PATH=.tools/node_modules node pipeline/render_branding.cjs
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const REPO_ROOT = path.resolve(__dirname, '..');
const BRAND_DIR = path.join(REPO_ROOT, 'assets_shared', 'branding');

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

function toDataUri(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  const mime = ext === '.png' ? 'image/png' : 'image/jpeg';
  return `data:${mime};base64,${fs.readFileSync(filePath).toString('base64')}`;
}

function buildAvatarHtml(charUri, size = 800, transparentOuter = false) {
  const s = (px) => Math.round(px * (size / 800));
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: ${size}px; height: ${size}px; overflow: hidden; position: relative;
      background: ${transparentOuter ? 'transparent' : '#101B21'};
    }
    .medallion {
      position: absolute;
      inset: ${transparentOuter ? s(8) : 0}px;
      border-radius: ${transparentOuter ? '50%' : '0'};
      overflow: hidden;
      background: radial-gradient(circle at 50% 42%, #2F4F59 0%, #1C313A 56%, #0F1A20 100%);
      ${transparentOuter ? `border: ${Math.max(4, s(22))}px solid #E8BE6E; box-shadow: 0 ${s(8)}px ${s(22)}px rgba(0,0,0,0.52);` : ''}
    }
    .sun-halo {
      position: absolute;
      width: ${s(560)}px; height: ${s(560)}px;
      left: 50%; top: 50%; transform: translate(-50%, -48%);
      border-radius: 50%;
      background: radial-gradient(circle, rgba(244,210,138,0.30) 0%, rgba(124,224,211,0.14) 52%, rgba(0,0,0,0) 74%);
    }
    .ring-outer {
      position: absolute;
      inset: ${s(30)}px;
      border-radius: 50%;
      border: ${Math.max(2, s(12))}px solid rgba(232, 190, 110, 0.90);
      box-shadow: inset 0 0 ${s(26)}px rgba(124, 224, 211, 0.22);
      pointer-events: none;
    }
    .ring-inner {
      position: absolute;
      inset: ${s(48)}px;
      border-radius: 50%;
      border: ${Math.max(1, s(3))}px solid rgba(124, 224, 211, 0.50);
      pointer-events: none;
    }
    /* Framed so the ENTIRE bronze-and-jade conical hat sits comfortably inside the circular gold ring */
    img.char {
      position: absolute;
      width: ${s(640)}px;
      height: auto;
      left: 50%;
      top: ${s(148)}px;
      transform: translateX(-50%);
      filter: drop-shadow(0 ${s(12)}px ${s(18)}px rgba(0,0,0,0.55));
    }
  </style></head><body>
    <div class="medallion">
      <div class="sun-halo"></div>
      <img class="char" src="${charUri}" />
      ${transparentOuter ? '' : '<div class="ring-outer"></div><div class="ring-inner"></div>'}
    </div>
  </body></html>`;
}

function buildAvatarQaHtml(avatarUri) {
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: 960px; height: 420px; background: #14181E; color: #E5E7EB;
      font-family: "Segoe UI", Arial, sans-serif;
      display: flex; align-items: center; justify-content: space-evenly; padding: 24px;
    }
    .col { display: flex; flex-direction: column; align-items: center; gap: 16px; }
    .lbl { font-size: 16px; font-weight: 700; color: #E8BE6E; letter-spacing: 1px; }
    .circle { border-radius: 50%; overflow: hidden; box-shadow: 0 10px 28px rgba(0,0,0,0.55); border: 2px solid rgba(255,255,255,0.14); }
    .c300 { width: 280px; height: 280px; }
    .c120 { width: 112px; height: 112px; }
    .c48  { width: 48px; height: 48px; }
    .circle img { width: 100%; height: 100%; display: block; }
    .yt-mock {
      background: #FFFFFF; color: #0F0F0F; padding: 18px 22px; border-radius: 14px;
      display: flex; align-items: center; gap: 14px; box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }
    .yt-title { font-size: 20px; font-weight: 800; }
    .yt-sub { font-size: 13px; color: #606060; margin-top: 2px; }
  </style></head><body>
    <div class="col">
      <div class="circle c300"><img src="${avatarUri}"/></div>
      <div class="lbl">CHANNEL PAGE (280px)</div>
    </div>
    <div class="col">
      <div class="circle c120"><img src="${avatarUri}"/></div>
      <div class="lbl">SUBSCRIPTIONS (112px)</div>
    </div>
    <div class="col">
      <div class="yt-mock">
        <div class="circle c48"><img src="${avatarUri}"/></div>
        <div>
          <div class="yt-title">Bronze &amp; Jade</div>
          <div class="yt-sub">@BronzeAndJade • Light-mode comment preview</div>
        </div>
      </div>
      <div class="lbl">COMMENT / FEED (48px)</div>
    </div>
  </body></html>`;
}

function buildBannerHtml(bgUri, charUri, showGuides = false) {
  const guidesHtml = showGuides
    ? `
      <div class="guide-desktop"><span>DESKTOP (2560×423)</span></div>
      <div class="guide-tablet"><span>TABLET (1855×423)</span></div>
      <div class="guide-mobile"><span>ALL-DEVICE SAFE ZONE (1546×423)</span></div>
    `
    : '';

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 2560px; height: 1440px; overflow: hidden; position: relative;
      background: #0D151B;
      font-family: "Segoe UI", Arial, sans-serif;
    }
    img.bg {
      position: absolute; inset: 0; width: 100%; height: 100%;
      object-fit: cover; object-position: 50% 56%;
      filter: saturate(0.95) brightness(0.70) contrast(1.06);
    }
    .band-scrim {
      position: absolute; inset: 0;
      background:
        radial-gradient(ellipse 68% 36% at 50% 50%, rgba(11, 18, 24, 0.90) 0%, rgba(11, 18, 24, 0.74) 55%, rgba(11, 18, 24, 0.25) 100%),
        linear-gradient(180deg, rgba(10,15,20,0.74) 0%, rgba(10,15,20,0.18) 32%, rgba(10,15,20,0.18) 68%, rgba(10,15,20,0.82) 100%);
    }
    .strip-line-top {
      position: absolute; left: 0; right: 0; top: 508px; height: 3px;
      background: linear-gradient(90deg, rgba(232,190,110,0.05) 0%, rgba(232,190,110,0.65) 25%, rgba(124,224,211,0.78) 50%, rgba(232,190,110,0.65) 75%, rgba(232,190,110,0.05) 100%);
    }
    .strip-line-bottom {
      position: absolute; left: 0; right: 0; top: 928px; height: 3px;
      background: linear-gradient(90deg, rgba(232,190,110,0.05) 0%, rgba(232,190,110,0.65) 25%, rgba(124,224,211,0.78) 50%, rgba(232,190,110,0.65) 75%, rgba(232,190,110,0.05) 100%);
    }

    /* Core Branding Lockup strictly inside 1546x423 Safe Zone */
    .safe-stage {
      position: absolute;
      left: 530px; top: 526px; width: 1500px; height: 388px;
      display: flex; align-items: center; justify-content: center; gap: 58px;
    }
    .emblem-circle {
      width: 282px; height: 282px; flex: 0 0 282px;
      border-radius: 50%; overflow: hidden; position: relative;
      border: 8px solid #E8BE6E;
      box-shadow: 0 14px 38px rgba(0,0,0,0.68), 0 0 28px rgba(124,224,211,0.22);
      background: radial-gradient(circle at 50% 42%, #2F4F59 0%, #1C313A 56%, #0F1A20 100%);
    }
    .emblem-halo {
      position: absolute; width: 210px; height: 210px;
      left: 50%; top: 50%; transform: translate(-50%, -48%);
      border-radius: 50%;
      background: radial-gradient(circle, rgba(244,210,138,0.28) 0%, rgba(124,224,211,0.12) 55%, rgba(0,0,0,0) 75%);
    }
    .emblem-circle img {
      position: absolute; width: 226px; height: auto;
      left: 50%; top: 44px; transform: translateX(-50%);
      filter: drop-shadow(0 6px 10px rgba(0,0,0,0.52));
    }
    .copy-block {
      display: flex; flex-direction: column; align-items: flex-start;
    }
    .kicker {
      display: inline-flex; align-items: center; gap: 12px;
      background: rgba(18, 28, 35, 0.90);
      border: 2px solid rgba(232, 190, 110, 0.72);
      border-radius: 999px;
      padding: 7px 22px;
      font-size: 20px; font-weight: 800; letter-spacing: 3.6px;
      color: #E8BE6E; text-transform: uppercase;
      margin-bottom: 16px;
    }
    .kicker-dot {
      width: 9px; height: 9px; border-radius: 50%;
      background: #7CE0D3; box-shadow: 0 0 10px #7CE0D3;
    }
    .brand-title {
      font-size: 112px; font-weight: 900; line-height: 0.96; letter-spacing: 5px;
      text-transform: uppercase;
      text-shadow: 0 6px 0 #0C141A, 0 14px 32px rgba(0,0,0,0.75);
      display: flex; align-items: baseline; gap: 22px;
    }
    .brand-title .bronze { color: #F4D28A; }
    .brand-title .amp { color: #FFFFFF; font-size: 92px; opacity: 0.92; }
    .brand-title .jade { color: #7CE0D3; }

    .subtitle {
      margin-top: 18px;
      font-size: 28px; font-weight: 800; letter-spacing: 4.5px;
      color: #F2F5F7; text-transform: uppercase;
      text-shadow: 0 3px 12px rgba(0,0,0,0.8);
    }
    .meta-row {
      margin-top: 18px;
      display: flex; align-items: center; gap: 22px;
    }
    .accent-rule {
      width: 110px; height: 5px; border-radius: 3px;
      background: linear-gradient(90deg, #D97736, #E8BE6E, #7CE0D3);
    }
    .handle {
      font-size: 22px; font-weight: 700; letter-spacing: 2.2px;
      color: rgba(232, 190, 110, 0.94);
    }

    .guide-desktop {
      position: absolute; left: 0; top: 508px; width: 2560px; height: 423px;
      border-top: 3px dashed #38BDF8; border-bottom: 3px dashed #38BDF8;
      pointer-events: none;
    }
    .guide-desktop span {
      position: absolute; top: 8px; left: 16px;
      background: rgba(56,189,248,0.9); color: #000; font-size: 18px; font-weight: 800; padding: 3px 10px;
    }
    .guide-tablet {
      position: absolute; left: 352px; top: 508px; width: 1855px; height: 423px;
      border-left: 3px dashed #FACC15; border-right: 3px dashed #FACC15;
      pointer-events: none;
    }
    .guide-tablet span {
      position: absolute; top: 8px; left: 10px;
      background: rgba(250,204,21,0.9); color: #000; font-size: 18px; font-weight: 800; padding: 3px 10px;
    }
    .guide-mobile {
      position: absolute; left: 507px; top: 508px; width: 1546px; height: 423px;
      border: 4px dashed #4ADE80;
      pointer-events: none;
    }
    .guide-mobile span {
      position: absolute; bottom: 8px; right: 12px;
      background: rgba(74,222,128,0.95); color: #000; font-size: 20px; font-weight: 900; padding: 4px 12px;
    }
  </style></head><body>
    <img class="bg" src="${bgUri}" />
    <div class="band-scrim"></div>
    <div class="strip-line-top"></div>
    <div class="strip-line-bottom"></div>
    <div class="safe-stage">
      <div class="emblem-circle">
        <div class="emblem-halo"></div>
        <img src="${charUri}" />
      </div>
      <div class="copy-block">
        <div class="kicker"><span class="kicker-dot"></span><span>ILLUSTRATED HISTORICAL DOCUMENTARIES</span></div>
        <div class="brand-title">
          <span class="bronze">BRONZE</span>
          <span class="amp">&amp;</span>
          <span class="jade">JADE</span>
        </div>
        <div class="subtitle">ANCIENT ENGINEERING &nbsp;•&nbsp; SURVIVAL &nbsp;•&nbsp; FORGOTTEN HISTORY</div>
        <div class="meta-row">
          <span class="accent-rule"></span>
          <span class="handle">@BronzeAndJade</span>
        </div>
      </div>
    </div>
    ${guidesHtml}
  </body></html>`;
}

async function main() {
  fs.mkdirSync(BRAND_DIR, { recursive: true });
  const charPng = path.join(BRAND_DIR, 'protagonist_v2_alpha.png');
  const bgJpg = path.join(REPO_ROOT, 'episodes', 'ep01_dujiangyan_full', 'masters', 'm1_river_valley.jpg');
  if (!fs.existsSync(charPng)) {
    throw new Error(`Missing protagonist alpha cutout: ${charPng}`);
  }
  const charUri = toDataUri(charPng);
  const bgUri = toDataUri(bgJpg);

  const exe = findBrowser();
  const browser = await chromium.launch({ ...(exe ? { executablePath: exe } : {}), headless: true });

  try {
    const pAvatar = await browser.newPage({ viewport: { width: 800, height: 800 } });
    await pAvatar.setContent(buildAvatarHtml(charUri, 800, false), { waitUntil: 'load' });
    const avatarPath = path.join(BRAND_DIR, 'avatar_800x800.png');
    await pAvatar.screenshot({ path: avatarPath });
    console.log('Rendered:', avatarPath);

    const pQa = await browser.newPage({ viewport: { width: 960, height: 420 } });
    await pQa.setContent(buildAvatarQaHtml(toDataUri(avatarPath)), { waitUntil: 'load' });
    const qaPath = path.join(BRAND_DIR, 'avatar_size_qa.png');
    await pQa.screenshot({ path: qaPath });
    console.log('Rendered:', qaPath);

    const pWm = await browser.newPage({ viewport: { width: 150, height: 150 } });
    await pWm.setContent(buildAvatarHtml(charUri, 150, true), { waitUntil: 'load' });
    const wmPath = path.join(BRAND_DIR, 'watermark_150x150.png');
    await pWm.screenshot({ path: wmPath, omitBackground: true });
    console.log('Rendered:', wmPath);

    const pBanner = await browser.newPage({ viewport: { width: 2560, height: 1440 } });
    await pBanner.setContent(buildBannerHtml(bgUri, charUri, false), { waitUntil: 'load' });
    const bannerPath = path.join(BRAND_DIR, 'banner_2560x1440.jpg');
    await pBanner.screenshot({ path: bannerPath, type: 'jpeg', quality: 92 });
    console.log('Rendered:', bannerPath);

    await pBanner.setContent(buildBannerHtml(bgUri, charUri, true), { waitUntil: 'load' });
    const previewPath = path.join(BRAND_DIR, 'banner_safezone_preview.jpg');
    await pBanner.screenshot({ path: previewPath, type: 'jpeg', quality: 88 });
    console.log('Rendered:', previewPath);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
