/**
 * Generic High-Res Plate, Overlay & Dual-Cover Renderer (Playwright)
 * Reads storyboard.json and renders crisp 1280x720 (or configured WxH) PNG plates:
 *   - `title_scene`  : Frame-1 impactful full-bleed hero title card (zero black frame!)
 *   - `scene`        : Clean hand-drawn plate with optional upper-left date/location badge
 *   - `diagram`      : Hand-drawn diagram with crisp zero-typo overlaid labels
 *   - `scene_stats`  : Continuous live scene + bottom bronze-gold stat pills (no jarring gray PPT!)
 *   - `end_scene`    : Finale plate with optional badge + channel footer
 *   - Dual covers    : 16:9 viral YouTube cover (`out/cover_16x9.jpg`) + 3:4 safe-zone cover (`out/cover_3x4.jpg`)
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const REPO_ROOT = path.resolve(__dirname, '..');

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

function imgToDataUri(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  const mime = ext === '.png' ? 'image/png' : 'image/jpeg';
  return `data:${mime};base64,${fs.readFileSync(filePath).toString('base64')}`;
}

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function renderSceneStatsHtml(shot, imgUri, w, h) {
  const st = shot.stats_overlay || {
    top: shot.card_data?.title || 'ENGINEERING SPECS',
    sub: 'HISTORICAL RECORD',
    items: [
      { num: '20m', label: 'WIDE' },
      { num: '40m', label: 'DEEP' },
      { num: '8 YRS', label: 'TO CARVE' },
    ],
  };
  const cols = st.items.length;
  const itemsHtml = st.items
    .map((it) => `<div class="pill-card"><span class="num">${esc(it.num)}</span><span class="lbl">${esc(it.label)}</span></div>`)
    .join('');

  const s = (px) => Math.round(px * (h / 720));
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${w}px; height: ${h}px; overflow: hidden; position: relative;
      background: #161C22; font-family: "Segoe UI", Arial, sans-serif;
    }
    img.bg {
      position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
      transform: scale(1.06); transform-origin: 68% 48%;
    }
    .scrim {
      position: absolute; inset: 0;
      background: linear-gradient(180deg, rgba(16,22,28,0.18) 0%, rgba(16,22,28,0.0) 45%, rgba(12,17,22,0.82) 100%);
    }
    .loc-badge {
      position: absolute; top: ${s(34)}px; left: ${s(36)}px;
      background: rgba(30, 35, 42, 0.86);
      border-left: ${s(6)}px solid #D97736;
      padding: ${s(12)}px ${s(22)}px ${s(13)}px ${s(18)}px; border-radius: ${s(8)}px;
      box-shadow: 0 ${s(6)}px ${s(20)}px rgba(0,0,0,0.34);
    }
    .loc-top { font-size: ${s(30)}px; font-weight: 800; color: #FFFFFF; letter-spacing: ${s(1)}px; line-height: 1.1; }
    .loc-sub { margin-top: ${s(4)}px; font-size: ${s(15)}px; font-weight: 600; color: #E2C58B; letter-spacing: ${(1.8 * h / 720).toFixed(1)}px; }
    .bottom-bar {
      position: absolute; left: ${s(52)}px; right: ${s(52)}px; bottom: ${s(34)}px;
      display: grid; grid-template-columns: repeat(${cols}, 1fr); gap: ${s(20)}px;
    }
    .pill-card {
      background: rgba(24, 30, 38, 0.88);
      border: ${Math.max(2, s(2))}px solid rgba(232, 190, 110, 0.85);
      border-radius: ${s(12)}px; padding: ${s(14)}px ${s(20)}px;
      display: flex; align-items: baseline; justify-content: center; gap: ${s(12)}px;
      box-shadow: 0 ${s(10)}px ${s(24)}px rgba(0,0,0,0.42);
    }
    .num { font-size: ${s(36)}px; font-weight: 900; color: #7CE0D3; line-height: 1; }
    .lbl { font-size: ${s(16)}px; font-weight: 800; color: #F5EFE2; letter-spacing: ${(1.5 * h / 720).toFixed(1)}px; }
  </style></head><body>
    <img class="bg" src="${imgUri}" />
    <div class="scrim"></div>
    <div class="loc-badge">
      <div class="loc-top">${esc(st.top)}</div>
      <div class="loc-sub">${esc(st.sub)}</div>
    </div>
    <div class="bottom-bar">${itemsHtml}</div>
  </body></html>`;
}

function renderSceneHtml(shot, imgUri, w, h) {
  const s = (px) => Math.round(px * (h / 720));
  let overlayHtml = '';

  if (shot.title_overlay) {
    const t = shot.title_overlay;
    overlayHtml += `
      <div class="hero-scrim"></div>
      <div class="hero-wrap">
        <div class="hero-kicker">${esc(t.kicker)}</div>
        <div class="hero-title">${esc(t.title)}</div>
        <div class="hero-sub">${esc(t.subtitle)}</div>
      </div>
    `;
  }

  if (shot.badge) {
    const b = shot.badge;
    const accent = b.accent || '#D97736';
    overlayHtml += `
      <div class="loc-badge" style="border-left: ${s(6)}px solid ${accent};">
        <div class="loc-top">${esc(b.top)}</div>
        <div class="loc-sub">${esc(b.sub)}</div>
      </div>
    `;
  }

  if (shot.diagram_labels && shot.diagram_labels.length) {
    for (const lbl of shot.diagram_labels) {
      const cls = lbl.style || 'tag_blue';
      overlayHtml += `<div class="diag-lbl ${cls}" style="left:${lbl.x}%; top:${lbl.y}%;">${esc(lbl.text)}</div>`;
    }
  }

  if (shot.end_footer) {
    overlayHtml += `<div class="end-footer">${esc(shot.end_footer)}</div>`;
  }

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${w}px; height: ${h}px; overflow: hidden;
      position: relative; background: #111;
      font-family: "Segoe UI", "Arial Narrow", Impact, Arial, sans-serif;
    }
    img.bg { width: 100%; height: 100%; object-fit: cover; display: block; }
    .hero-scrim {
      position: absolute; inset: 0;
      background: linear-gradient(180deg, rgba(12,18,26,0.72) 0%, rgba(12,18,26,0.28) 44%, rgba(12,18,26,0.0) 75%);
    }
    .hero-wrap {
      position: absolute; top: ${s(38)}px; left: 0; right: 0;
      display: flex; flex-direction: column; align-items: center; text-align: center;
    }
    .hero-kicker {
      background: rgba(20, 26, 32, 0.84);
      border: ${(1.5 * h / 720).toFixed(1)}px solid rgba(226, 185, 107, 0.78);
      color: #F4D799; font-size: ${s(15)}px; font-weight: 700;
      letter-spacing: ${(3.2 * h / 720).toFixed(1)}px; padding: ${s(6)}px ${s(18)}px; border-radius: 999px;
      margin-bottom: ${s(14)}px; box-shadow: 0 ${s(4)}px ${s(16)}px rgba(0,0,0,0.4);
    }
    .hero-title {
      font-size: ${s(92)}px; font-weight: 900; letter-spacing: ${s(6)}px; line-height: 1.0;
      color: #FFFFFF;
      text-shadow: 0 ${s(4)}px 0 #1B2632, 0 ${s(10)}px ${s(28)}px rgba(0,0,0,0.75), 0 0 ${s(32)}px rgba(235, 178, 84, 0.45);
    }
    .hero-sub {
      margin-top: ${s(8)}px; font-size: ${s(26)}px; font-weight: 800; letter-spacing: ${s(5)}px;
      color: #7CE0D3; text-shadow: 0 ${s(3)}px ${s(14)}px rgba(0,0,0,0.9);
    }
    .loc-badge {
      position: absolute; top: ${s(34)}px; left: ${s(36)}px;
      background: rgba(34, 38, 44, 0.84);
      padding: ${s(12)}px ${s(22)}px ${s(13)}px ${s(18)}px; border-radius: ${s(8)}px;
      box-shadow: 0 ${s(6)}px ${s(20)}px rgba(0,0,0,0.32);
    }
    .loc-top { font-size: ${s(32)}px; font-weight: 800; color: #FFFFFF; letter-spacing: ${s(1)}px; line-height: 1.1; }
    .loc-sub { margin-top: ${s(4)}px; font-size: ${s(16)}px; font-weight: 600; color: #D8DCE2; letter-spacing: ${(1.8 * h / 720).toFixed(1)}px; }
    .diag-lbl {
      position: absolute; transform: translate(-50%, -50%);
      font-family: "Segoe UI", Arial, sans-serif;
      font-weight: 800; letter-spacing: ${(1.4 * h / 720).toFixed(1)}px; white-space: nowrap;
      border: ${(2.5 * h / 720).toFixed(1)}px solid #1E1E1E; border-radius: ${s(8)}px;
      box-shadow: 0 ${s(4)}px ${s(12)}px rgba(0,0,0,0.14);
    }
    .diag-lbl.header { background: #22262C; color: #F9F5EB; font-size: ${s(24)}px; padding: ${s(8)}px ${s(22)}px; }
    .diag-lbl.tag_blue { background: #DCEEF8; color: #163B52; font-size: ${s(18)}px; padding: ${s(7)}px ${s(15)}px; }
    .diag-lbl.tag_amber { background: #F6E4C8; color: #543211; font-size: ${s(18)}px; padding: ${s(7)}px ${s(15)}px; }
    .end-footer {
      position: absolute; bottom: ${s(26)}px; left: 50%; transform: translateX(-50%);
      background: rgba(24, 28, 34, 0.86);
      border: ${(1.5 * h / 720).toFixed(1)}px solid rgba(226, 185, 107, 0.7);
      color: #F4D799; font-size: ${s(18)}px; font-weight: 800;
      letter-spacing: ${(3.5 * h / 720).toFixed(1)}px; padding: ${s(8)}px ${s(26)}px; border-radius: ${s(6)}px;
    }
  </style></head><body>
    <img class="bg" src="${imgUri}" />
    ${overlayHtml}
  </body></html>`;
}

function renderCover16x9Html(imgUri, coverCfg) {
  const year = coverCfg.year_text || '256 BC';
  const badge = coverCfg.badge_text || 'ZERO DAMS';
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { width: 1280px; height: 720px; overflow: hidden; position: relative; font-family: Impact, "Arial Black", "Segoe UI", sans-serif; }
    img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .vignette { position: absolute; inset: 0; background: linear-gradient(235deg, rgba(10,16,22,0.62) 0%, rgba(10,16,22,0.0) 52%); }
    .year {
      position: absolute; top: 24px; right: 44px; text-align: right;
      font-size: 158px; font-weight: 900; line-height: 0.92; letter-spacing: 2px;
      color: #FFFFFF;
      text-shadow: 0 8px 0 rgba(16,20,26,0.9), 0 18px 34px rgba(0,0,0,0.85);
    }
    .sub {
      position: absolute; top: 184px; right: 50px;
      background: #D9532F; color: #FFF; font-family: "Segoe UI", Arial, sans-serif;
      font-size: 30px; font-weight: 900; letter-spacing: 3px;
      padding: 6px 18px; border-radius: 6px; border: 3px solid #14181E;
      box-shadow: 0 8px 20px rgba(0,0,0,0.55);
    }
  </style></head><body>
    <img src="${imgUri}" />
    <div class="vignette"></div>
    <div class="year">${esc(year)}</div>
    <div class="sub">${esc(badge)}</div>
  </body></html>`;
}

function renderCover3x4Html(imgUri, coverCfg) {
  const kicker = coverCfg.kicker_3x4 || '256 BC  •  ANCIENT ENGINEERING';
  const title = coverCfg.title_3x4 || 'DUJIANGYAN';
  const sub = coverCfg.sub_3x4 || 'ZERO DAMS · 2,280 YEARS';
  const footer = coverCfg.footer_3x4 || 'STILL FEEDING 10 MILLION PEOPLE TODAY';
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: 1080px; height: 1440px; overflow: hidden; position: relative;
      background: #141A21; font-family: "Segoe UI", "Microsoft YaHei", Arial, sans-serif;
    }
    .bg-blur {
      position: absolute; inset: -40px; width: calc(100% + 80px); height: calc(100% + 80px);
      object-fit: cover; filter: blur(18px) brightness(0.45);
    }
    .safe-box {
      position: absolute; top: 135px; left: 80px; right: 80px; bottom: 150px;
      display: flex; flex-direction: column; align-items: center; justify-content: space-between;
    }
    .kicker {
      background: #D97736; color: #FFF; font-size: 28px; font-weight: 900;
      letter-spacing: 4px; padding: 10px 28px; border-radius: 999px; border: 3px solid #161616;
    }
    .big-title {
      text-align: center; color: #FFFFFF; font-size: 108px; font-weight: 900;
      line-height: 1.02; letter-spacing: 3px;
      text-shadow: 0 7px 0 #141A21, 0 14px 32px rgba(0,0,0,0.85);
    }
    .big-title span { color: #7CE0D3; display: block; font-size: 52px; margin-top: 8px; letter-spacing: 5px; }
    .frame-card {
      width: 920px; height: 540px; border-radius: 18px; overflow: hidden;
      border: 5px solid #F4D799; box-shadow: 0 18px 46px rgba(0,0,0,0.65);
    }
    .frame-card img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .bottom-tag {
      background: rgba(20, 26, 33, 0.88); border: 2.5px solid #7CE0D3;
      color: #F4F7F9; font-size: 32px; font-weight: 800; letter-spacing: 2px;
      padding: 16px 34px; border-radius: 12px; text-align: center;
    }
  </style></head><body>
    <img class="bg-blur" src="${imgUri}" />
    <div class="safe-box">
      <div class="kicker">${esc(kicker)}</div>
      <div class="big-title">${esc(title)}<span>${esc(sub)}</span></div>
      <div class="frame-card"><img src="${imgUri}" /></div>
      <div class="bottom-tag">${esc(footer)}</div>
    </div>
  </body></html>`;
}

async function main() {
  const epDir = path.resolve(process.argv[2] || path.join(REPO_ROOT, 'episodes', 'ep01_dujiangyan_pilot'));
  const sb = JSON.parse(fs.readFileSync(path.join(epDir, 'storyboard.json'), 'utf8').replace(/^\uFEFF/, ''));
  const platesDir = path.join(epDir, 'rendered_plates');
  const outDir = path.join(epDir, 'out');
  fs.mkdirSync(platesDir, { recursive: true });
  fs.mkdirSync(outDir, { recursive: true });

  const exe = findBrowser();
  const browser = await chromium.launch({ ...(exe ? { executablePath: exe } : {}), headless: true });
  const page = await browser.newPage({ viewport: { width: sb.width, height: sb.height } });

  for (let i = 0; i < sb.shots.length; i++) {
    const shot = sb.shots[i];
    if (shot.visual_type === 'video_clip' || shot.merged_into_prev || shot.custom_anim_script) continue;

    const outPng = path.join(platesDir, `${String(i).padStart(2, '0')}_${shot.id}.png`);
    const imgPath = path.join(epDir, shot.image_file);
    const uri = imgToDataUri(imgPath);
    await page.setViewportSize({ width: sb.width, height: sb.height });

    if (shot.visual_type === 'scene_stats' || shot.visual_type === 'notepad_card') {
      await page.setContent(renderSceneStatsHtml(shot, uri, sb.width, sb.height), { waitUntil: 'load' });
      await page.screenshot({ path: outPng });
      console.log('Rendered scene-stats plate:', path.basename(outPng));
    } else {
      await page.setContent(renderSceneHtml(shot, uri, sb.width, sb.height), { waitUntil: 'load' });
      await page.screenshot({ path: outPng });
      console.log('Rendered scene plate:', path.basename(outPng));
    }
  }

  // Dual covers: 16:9 viral YouTube cover + 3:4 safe-zone vertical cover
  const coverBase = fs.existsSync(path.join(epDir, 'frames', 'cover_base.jpg'))
    ? path.join(epDir, 'frames', 'cover_base.jpg')
    : path.join(epDir, sb.shots[0].image_file);
  const coverUri = imgToDataUri(coverBase);
  const coverCfg = sb.cover || {};

  await page.setViewportSize({ width: 1280, height: 720 });
  await page.setContent(renderCover16x9Html(coverUri, coverCfg), { waitUntil: 'load' });
  await page.screenshot({ path: path.join(outDir, 'cover_16x9.jpg'), type: 'jpeg', quality: 92 });
  console.log('Rendered cover_16x9.jpg');

  await page.setViewportSize({ width: 1080, height: 1440 });
  await page.setContent(renderCover3x4Html(coverUri, coverCfg), { waitUntil: 'load' });
  await page.screenshot({ path: path.join(outDir, 'cover_3x4.jpg'), type: 'jpeg', quality: 92 });
  console.log('Rendered cover_3x4.jpg');

  await browser.close();
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
