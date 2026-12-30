/**
 * Renders Shot 05 + Shot 06 as ONE completely continuous, 30fps animated sequence
 * directly over the hand-drawn Yuzui diagram (`s05_diagram_yuzui.jpg`):
 *   Phase 1 (0 .. tSplit):          Overview — calm water streamlines & gentle silt particles
 *   Phase 2 (tSplit .. tFlood):     Dry Season — inner left channel surges (60% INNER -> FARMS), outer slows (40%)
 *   Phase 3 (tFlood .. totalDur):   Flood Season — outer right channel surges (60% OUTER) + heavy ~80% silt pushed outward
 * Zero jarring cuts, 100% consistent hand-drawn visual language bridging smoothly into the 3D flow demo!
 */
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const { chromium } = require('playwright-core');

const REPO_ROOT = path.resolve(__dirname, '..');
const epDir = path.resolve(process.argv[2] || path.join(REPO_ROOT, 'episodes', 'ep01_dujiangyan_pilot'));
const outMp4 = process.argv[3] || path.join(epDir, 'build_segs', '04_05_yuzui_continuous.mp4');
const sb = JSON.parse(fs.readFileSync(path.join(epDir, 'storyboard.json'), 'utf8').replace(/^\uFEFF/, ''));

const W = 1280;
const H = 720;
const OUT_W = Number(sb.width || 1280);
const OUT_H = Number(sb.height || 720);
const FPS = Number(sb.fps || 30);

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

const s05Idx = sb.shots.findIndex(
  (s) => s.id === 's05_diagram_yuzui' || (s.custom_anim_script && s.custom_anim_script.includes('render_yuzui_anim'))
);
const baseIdx = s05Idx >= 0 ? s05Idx : 4;
const s05 = sb.shots[baseIdx];
const s06 = sb.shots[baseIdx + 1];
const tSplit = Number(s05.duration_sec); // ~7.554s
const s06Dur = Number(s06.duration_sec); // ~8.854s
// "In dry months, sixty percent flows inward to the farms." is roughly first 42% of s06 speech
const tFlood = tSplit + s06Dur * 0.42;
const totalDur = tSplit + s06Dur;
const totalFrames = Math.round(totalDur * FPS);

const bgPath = path.join(epDir, s05.image_file);
const bgUri = `data:image/jpeg;base64,${fs.readFileSync(bgPath).toString('base64')}`;

const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; padding: 0; overflow: hidden; background: #F8F5EC; }
canvas { display: block; width: ${OUT_W}px; height: ${OUT_H}px; }
</style></head><body>
<canvas id="c" width="${OUT_W}" height="${OUT_H}"></canvas>
<script>
const W = ${W}, H = ${H};
const OUT_W = ${OUT_W}, OUT_H = ${OUT_H};
const SCALE_X = OUT_W / W, SCALE_Y = OUT_H / H;
const T_SPLIT = ${tSplit.toFixed(4)};
const T_FLOOD = ${tFlood.toFixed(4)};
const TOTAL = ${totalDur.toFixed(4)};
const BG_URI = ${JSON.stringify(bgUri)};

function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function lerp(a, b, t) { return a + (b - a) * t; }
function smoothstep(a, b, x) { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

// Cubic Bezier evaluator
function bez(pts, t) {
  const u = 1 - t;
  const x = u*u*u*pts[0][0] + 3*u*u*t*pts[1][0] + 3*u*t*t*pts[2][0] + t*t*t*pts[3][0];
  const y = u*u*u*pts[0][1] + 3*u*u*t*pts[1][1] + 3*u*t*t*pts[2][1] + t*t*t*pts[3][1];
  const dx = 3*u*u*(pts[1][0]-pts[0][0]) + 6*u*t*(pts[2][0]-pts[1][0]) + 3*t*t*(pts[3][0]-pts[2][0]);
  const dy = 3*u*u*(pts[1][1]-pts[0][1]) + 6*u*t*(pts[2][1]-pts[1][1]) + 3*t*t*(pts[3][1]-pts[2][1]);
  return { x, y, ang: Math.atan2(dy, dx) };
}

// Geometry carefully fitted to s05_diagram_yuzui.jpg (1280x720)
const INNER_PATHS = [
  [[292, 224], [435, 310], [568, 445], [648, 676]],
  [[328, 220], [462, 318], [595, 458], [678, 678]],
  [[368, 218], [486, 330], [622, 476], [708, 678]],
];
const OUTER_PATHS = [
  [[445, 212], [658, 266], [795, 385], [818, 676]],
  [[492, 200], [728, 255], [848, 392], [872, 676]],
  [[536, 194], [786, 258], [902, 405], [928, 676]],
];
const SILT_PATHS = [
  [[488, 208], [725, 272], [872, 368], [912, 520]],
  [[520, 200], [768, 268], [902, 390], [935, 610]],
  [[462, 218], [698, 290], [846, 412], [900, 668]],
];

// Deterministic particle seeds
function seededRng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}
const rng = seededRng(256);

const innerParticles = Array.from({ length: 42 }, (_, i) => ({
  lane: i % INNER_PATHS.length,
  phase: rng(),
  speed: 0.24 + rng() * 0.10,
  len: 26 + rng() * 18,
  w: 3.5 + rng() * 2.2,
  tier: i / 42, // used to smoothly scale density between 40% and 60%
}));

const outerParticles = Array.from({ length: 44 }, (_, i) => ({
  lane: i % OUTER_PATHS.length,
  phase: rng(),
  speed: 0.23 + rng() * 0.11,
  len: 26 + rng() * 20,
  w: 3.5 + rng() * 2.4,
  tier: i / 44,
}));

const siltParticles = Array.from({ length: 48 }, (_, i) => ({
  lane: i % SILT_PATHS.length,
  phase: rng(),
  speed: 0.17 + rng() * 0.10,
  r: 3.2 + rng() * 3.8,
  jitter: (rng() - 0.5) * 26,
  tier: i / 48,
}));

function drawRoundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}

function drawBadge(ctx, cx, cy, lines, opts) {
  const { bg, border, fg, subFg, fontSize = 22, subSize = 15, padX = 20, padY = 12, alpha = 1, barPct = null, barColor = '#2D82A8' } = opts;
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.font = '800 ' + fontSize + 'px "Segoe UI", Arial, sans-serif';
  let maxW = ctx.measureText(lines[0]).width;
  if (lines[1]) {
    ctx.font = '700 ' + subSize + 'px "Segoe UI", Arial, sans-serif';
    maxW = Math.max(maxW, ctx.measureText(lines[1]).width);
  }
  const bw = Math.max(maxW + padX * 2, barPct !== null ? 248 : 0);
  const bh = padY * 2 + fontSize + (lines[1] ? subSize + 6 : 0) + (barPct !== null ? 22 : 0);
  const x = cx - bw / 2;
  const y = cy - bh / 2;

  // Soft shadow
  ctx.fillStyle = 'rgba(20, 24, 28, 0.16)';
  drawRoundRect(ctx, x + 3, y + 5, bw, bh, 10);
  ctx.fill();

  // Box
  ctx.fillStyle = bg;
  ctx.strokeStyle = border;
  ctx.lineWidth = 2.6;
  drawRoundRect(ctx, x, y, bw, bh, 10);
  ctx.fill();
  ctx.stroke();

  // Main text
  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  ctx.fillStyle = fg;
  ctx.font = '900 ' + fontSize + 'px "Segoe UI", Arial, sans-serif';
  ctx.fillText(lines[0], cx, y + padY);

  let curY = y + padY + fontSize + 5;
  if (lines[1]) {
    ctx.fillStyle = subFg || fg;
    ctx.font = '700 ' + subSize + 'px "Segoe UI", Arial, sans-serif';
    ctx.fillText(lines[1], cx, curY);
    curY += subSize + 8;
  }
  if (barPct !== null) {
    const barX = x + padX;
    const barW = bw - padX * 2;
    const barH = 12;
    ctx.fillStyle = 'rgba(20,24,28,0.12)';
    drawRoundRect(ctx, barX, curY, barW, barH, 5);
    ctx.fill();
    ctx.fillStyle = barColor;
    drawRoundRect(ctx, barX, curY, Math.max(8, barW * clamp(barPct, 0, 1)), barH, 5);
    ctx.fill();
    ctx.strokeStyle = '#1E1E1E';
    ctx.lineWidth = 1.5;
    drawRoundRect(ctx, barX, curY, barW, barH, 5);
    ctx.stroke();
  }
  ctx.restore();
}

function drawChannelGlow(ctx, paths, color, width, alpha) {
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = 'butt';
  const p = paths[1];
  ctx.beginPath();
  for (let k = 0; k <= 24; k++) {
    const u = 0.08 + (k / 24) * 0.84;
    const pt = bez(p, u);
    if (k === 0) ctx.moveTo(pt.x, pt.y);
    else ctx.lineTo(pt.x, pt.y);
  }
  ctx.stroke();
  ctx.restore();
}

window.initAnim = async () => {
  const img = new Image();
  img.src = BG_URI;
  await img.decode();
  const canvas = document.getElementById('c');
  const ctx = canvas.getContext('2d', { willReadFrequently: true });

  // Maintain integrated phase offsets so flow speed transitions smoothly with zero jumps
  let innerClock = 0;
  let outerClock = 0;
  let siltClock = 0;
  let lastT = 0;

  window.renderFrame = (t) => {
    const dt = Math.max(0, t - lastT);
    lastT = t;

    // Smooth seasonal blend weights for fluid flow physics
    const dryW = smoothstep(T_SPLIT - 0.15, T_SPLIT + 0.45, t) * (1 - smoothstep(T_FLOOD - 0.15, T_FLOOD + 0.45, t));
    const floodW = smoothstep(T_FLOOD - 0.15, T_FLOOD + 0.45, t);

    // Strictly non-overlapping staggered alpha windows for UI badges (zero text ghosting!)
    const introBadgeA = 1 - smoothstep(T_SPLIT - 0.28, T_SPLIT - 0.02, t);
    const dryBadgeA   = smoothstep(T_SPLIT + 0.02, T_SPLIT + 0.28, t) * (1 - smoothstep(T_FLOOD - 0.28, T_FLOOD - 0.02, t));
    const floodBadgeA = smoothstep(T_FLOOD + 0.02, T_FLOOD + 0.28, t);

    // Channel flow ratios & speeds
    const innerRate = 0.78 + dryW * 0.55 - floodW * 0.18;
    const outerRate = 0.75 - dryW * 0.28 + floodW * 0.85;
    const siltRate  = 0.55 - dryW * 0.25 + floodW * 0.95;

    innerClock += dt * innerRate;
    outerClock += dt * outerRate;
    siltClock  += dt * siltRate;

    // Very subtle continuous camera breath (1.00 -> 1.045 across 16s, centered on Yuzui split)
    const zoom = 1.0 + 0.045 * smoothstep(0, TOTAL, t);
    const panX = -28 * smoothstep(T_SPLIT, TOTAL, t);
    const panY = -12 * smoothstep(T_SPLIT, TOTAL, t);

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, OUT_W, OUT_H);
    ctx.setTransform(SCALE_X, 0, 0, SCALE_Y, 0, 0);
    ctx.save();
    ctx.translate(W / 2 + panX, H / 2 + panY);
    ctx.scale(zoom, zoom);
    ctx.translate(-W / 2, -H / 2);

    // 1. Hand-drawn Yuzui base diagram (100% consistent across all 16.4 seconds!)
    ctx.drawImage(img, 0, 0, W, H);

    // 2. Soft seasonal tint highlight cleanly inside riverbanks
    drawChannelGlow(ctx, INNER_PATHS, '#2BA0CE', 46, dryW * 0.20);
    drawChannelGlow(ctx, OUTER_PATHS, '#1E73A8', 68, floodW * 0.18);
    drawChannelGlow(ctx, SILT_PATHS,  '#C9772E', 40, floodW * 0.20);

    // 3. Animated hand-drawn water flow streaks (Inner Channel)
    const innerCutoff = 0.52 + dryW * 0.48 - floodW * 0.14;
    for (const p of innerParticles) {
      if (p.tier > innerCutoff) continue;
      const u = (p.phase + innerClock * p.speed) % 1;
      const fade = Math.sin(Math.PI * u);
      const pos = bez(INNER_PATHS[p.lane], u);
      ctx.save();
      ctx.translate(pos.x, pos.y);
      ctx.rotate(pos.ang);
      ctx.globalAlpha = fade * (0.55 + dryW * 0.40);
      ctx.strokeStyle = dryW > 0.3 ? '#0C5278' : '#1E6C92';
      ctx.lineWidth = p.w * (1 + dryW * 0.25);
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(-p.len * 0.6, 0);
      ctx.lineTo(p.len * 0.4, 0);
      ctx.stroke();
      // Small crisp arrowhead
      ctx.fillStyle = ctx.strokeStyle;
      ctx.beginPath();
      ctx.moveTo(p.len * 0.55, 0);
      ctx.lineTo(p.len * 0.18, -p.w * 1.15);
      ctx.lineTo(p.len * 0.18, p.w * 1.15);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    // 4. Animated water flow streaks (Outer Channel)
    const outerCutoff = 0.50 - dryW * 0.22 + floodW * 0.50;
    for (const p of outerParticles) {
      if (p.tier > outerCutoff) continue;
      const u = (p.phase + outerClock * p.speed) % 1;
      const fade = Math.sin(Math.PI * u);
      const pos = bez(OUTER_PATHS[p.lane], u);
      ctx.save();
      ctx.translate(pos.x, pos.y);
      ctx.rotate(pos.ang);
      ctx.globalAlpha = fade * (0.45 - dryW * 0.18 + floodW * 0.50);
      ctx.strokeStyle = floodW > 0.3 ? '#0E4870' : '#2C7CA3';
      ctx.lineWidth = p.w * (1 + floodW * 0.35);
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(-p.len * 0.6, 0);
      ctx.lineTo(p.len * 0.4, 0);
      ctx.stroke();
      ctx.fillStyle = ctx.strokeStyle;
      ctx.beginPath();
      ctx.moveTo(p.len * 0.55, 0);
      ctx.lineTo(p.len * 0.18, -p.w * 1.15);
      ctx.lineTo(p.len * 0.18, p.w * 1.15);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    // 5. Animated river silt & cobble dots pushed toward outer bank (explodes during Flood Season!)
    const siltCutoff = 0.26 - dryW * 0.14 + floodW * 0.74;
    for (const s of siltParticles) {
      if (s.tier > siltCutoff) continue;
      const u = (s.phase + siltClock * s.speed) % 1;
      const fade = Math.sin(Math.PI * u);
      const pos = bez(SILT_PATHS[s.lane], u);
      const nx = -Math.sin(pos.ang) * s.jitter * (0.4 + 0.6 * u);
      const ny = Math.cos(pos.ang) * s.jitter * (0.4 + 0.6 * u);
      ctx.save();
      ctx.globalAlpha = fade * (0.55 + floodW * 0.42);
      ctx.fillStyle = '#B86A28';
      ctx.strokeStyle = '#2A1D12';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(pos.x + nx, pos.y + ny, s.r * (0.85 + floodW * 0.45), 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    ctx.restore(); // end camera transform — UI labels stay razor sharp!

    // 6. Clean, strictly non-overlapping top header across Overview -> Dry -> Flood!
    if (introBadgeA > 0.01) {
      drawBadge(ctx, W * 0.5, 72, ['YUZUI FISH-MOUTH LEVEE'], {
        bg: '#22262C', border: '#16181C', fg: '#F9F5EB', fontSize: 24, padX: 28, padY: 12, alpha: introBadgeA,
      });
    }
    if (dryBadgeA > 0.01) {
      drawBadge(ctx, W * 0.5, 72, ['DRY SEASON  •  IRRIGATION MODE'], {
        bg: '#164A66', border: '#16181C', fg: '#FFFFFF', fontSize: 24, padX: 28, padY: 12, alpha: dryBadgeA,
      });
    }
    if (floodBadgeA > 0.01) {
      drawBadge(ctx, W * 0.5, 72, ['FLOOD SEASON  •  PROTECTION MODE'], {
        bg: '#B84B1D', border: '#16181C', fg: '#FFFFFF', fontSize: 24, padX: 28, padY: 12, alpha: floodBadgeA,
      });
    }

    // 7. Left & Right live channel callouts anchored in clean margins beside the river!
    if (introBadgeA > 0.01) {
      drawBadge(ctx, 245, 555, ['INNER CHANNEL (DEEP)'], {
        bg: '#DCEEF8', border: '#1E1E1E', fg: '#163B52', fontSize: 19, padX: 18, padY: 10, alpha: introBadgeA,
      });
      drawBadge(ctx, 1020, 555, ['OUTER CHANNEL', 'WIDE + HEAVY SILT'], {
        bg: '#F6E4C8', border: '#1E1E1E', fg: '#543211', subFg: '#7A4818', fontSize: 19, subSize: 14, padX: 18, padY: 10, alpha: introBadgeA,
      });
    }

    if (dryBadgeA > 0.01) {
      drawBadge(ctx, 245, 520, ['60% INNER → FARMS', 'DEEP CHANNEL DRAWS WATER'], {
        bg: '#D4EEF9', border: '#164A66', fg: '#0E3A52', subFg: '#1D5E7E',
        fontSize: 23, subSize: 14, padX: 20, padY: 12, alpha: dryBadgeA, barPct: 0.60, barColor: '#1E7EA6',
      });
      drawBadge(ctx, 1030, 520, ['40% OUTER', 'REDUCED FLOW'], {
        bg: '#EFECE3', border: '#6A6E74', fg: '#4B5056', subFg: '#6A7078',
        fontSize: 21, subSize: 14, padX: 20, padY: 12, alpha: dryBadgeA * 0.94, barPct: 0.40, barColor: '#8A96A0',
      });
    }

    if (floodBadgeA > 0.01) {
      drawBadge(ctx, 245, 520, ['40% INNER (SAFE CAP)', 'FARMS PROTECTED'], {
        bg: '#EFECE3', border: '#5A636B', fg: '#39424A', subFg: '#5A646E',
        fontSize: 21, subSize: 14, padX: 20, padY: 12, alpha: floodBadgeA * 0.95, barPct: 0.40, barColor: '#6C8494',
      });
      drawBadge(ctx, 1025, 492, ['60% OUTER (FLOOD)', 'EXCESS WATER FLUSHED'], {
        bg: '#FBE1C5', border: '#A84317', fg: '#6B280A', subFg: '#963B14',
        fontSize: 23, subSize: 14, padX: 20, padY: 12, alpha: floodBadgeA, barPct: 0.60, barColor: '#CC5922',
      });
      drawBadge(ctx, 1025, 608, ['~80% SILT PUSHED OUT'], {
        bg: '#22262C', border: '#D97736', fg: '#F5B85B',
        fontSize: 20, padX: 22, padY: 11, alpha: smoothstep(T_FLOOD + 0.45, T_FLOOD + 0.95, t),
      });
    }

    return ctx.getImageData(0, 0, OUT_W, OUT_H).data;
  };
};
</script>
</body></html>`;

const ff = spawn(
  'ffmpeg',
  [
    '-v', 'error', '-y',
    '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${OUT_W}x${OUT_H}`, '-r', String(FPS), '-i', 'pipe:0',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '18',
    '-movflags', '+faststart',
    outMp4,
  ],
  { stdio: ['pipe', 'inherit', 'inherit'] }
);

let got = 0;
let bad = false;
let browser;
const t0 = Date.now();

ff.stdin.on('error', (e) => {
  console.error('ffmpeg stdin err:', e);
  bad = true;
  browser?.close();
});
const ffDone = once(ff, 'close').then(([c]) => {
  if (c) {
    process.exitCode = 1;
    bad = true;
    console.error('ffmpeg exit', c);
  }
});

const srv = http.createServer((req, res) => {
  if (req.url === '/f' && req.method === 'POST') {
    let n = 0;
    req.on('data', (c) => { n += c.length; });
    req.pipe(ff.stdin, { end: false });
    req.on('end', () => {
      if (n !== OUT_W * OUT_H * 4) {
        bad = true;
        res.statusCode = 400;
      } else if (++got % 90 === 0 || got === totalFrames) {
        console.log(`Yuzui anim frame ${got}/${totalFrames} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
      }
      res.end();
    });
  } else if (req.url === '/') {
    res.setHeader('Content-Type', 'text/html');
    res.end(html);
  } else {
    res.writeHead(204).end();
  }
});

(async () => {
  fs.mkdirSync(path.dirname(outMp4), { recursive: true });
  srv.listen(0, '127.0.0.1');
  await once(srv, 'listening');
  const exe = findBrowser();
  browser = await chromium.launch({ ...(exe ? { executablePath: exe } : {}), headless: true });
  const page = await browser.newPage({ viewport: { width: OUT_W, height: OUT_H } });
  page.on('pageerror', (e) => { console.error(e); bad = true; });
  await page.goto('http://127.0.0.1:' + srv.address().port, { waitUntil: 'load' });
  await page.evaluate(async () => { await window.initAnim(); });

  await page.evaluate(async ([N, fps]) => {
    let pending = Promise.resolve();
    for (let i = 0; i < N; i++) {
      const rgba = window.renderFrame(i / fps);
      const copy = new Uint8Array(rgba);
      await pending;
      pending = fetch('/f', { method: 'POST', body: new Blob([copy]) }).then((r) => {
        if (!r.ok) throw new Error('pipe fail ' + r.status);
      });
    }
    await pending;
  }, [totalFrames, FPS]);

  if (bad || got !== totalFrames) {
    throw new Error(`Rendered ${got}/${totalFrames} frames`);
  }
  console.log(`Saved continuous Yuzui animation: ${outMp4} (${totalDur.toFixed(2)}s)`);
})()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(async () => {
    ff.stdin.end();
    await Promise.allSettled([ffDone, browser?.close()]);
    srv.close();
  });
