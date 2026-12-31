/**
 * Renders EP02 Kang Thermal Cycle (`s036_kang_cutaway_anim` + `s037_kang_heat_flow_cont`)
 * as ONE completely continuous, native-1080p 30fps animated diagram directly over the
 * hand-drawn Kang architectural cutaway (`masters/m7_kang_cross_section.jpg`):
 *   Phase 1 (0 .. tSplit):       EVENING COOKING — hot orange-amber flue gas snakes from left
 *                                stove firebox through winding brick flues (huolong) to right chimney,
 *                                charging the clay masonry thermal battery (36-64% efficiency).
 *   Phase 2 (tSplit .. total):   MIDNIGHT RADIATION — stove fire fades & clay damper closes;
 *                                charged mud-brick bed glows warm amber and radiates 35-40°C warmth
 *                                straight upward to sleepers while upper bedroom air stays cool.
 *
 * NOTE: After generating `masters/m7_kang_cross_section.jpg`, calibrate FLUE_PATHS / BED_ZONE /
 * CHIMNEY_TOP coordinates in 1280x720 logical space to match the actual drawn geometry!
 */
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const { chromium } = require('playwright-core');

const REPO_ROOT = path.resolve(__dirname, '..');
const epDir = path.resolve(process.argv[2] || path.join(REPO_ROOT, 'episodes', 'ep02_ancient_winter'));
const outMp4 = process.argv[3] || path.join(epDir, 'build_segs', 'kang_continuous.mp4');
const sb = JSON.parse(fs.readFileSync(path.join(epDir, 'storyboard.json'), 'utf8').replace(/^\uFEFF/, ''));

const W = 1280;
const H = 720;
const OUT_W = Number(sb.width || 1920);
const OUT_H = Number(sb.height || 1080);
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

const kangIdx = sb.shots.findIndex(
  (s) => s.id === 's036_kang_cutaway_anim' || (s.custom_anim_script && s.custom_anim_script.includes('render_kang_anim'))
);
const baseIdx = kangIdx >= 0 ? kangIdx : 35;
const sA = sb.shots[baseIdx];
const sB = sb.shots[baseIdx + 1] || { duration_sec: 5.5 };
const tSplit = Number(sA.duration_sec);
const sBDur = Number(sB.duration_sec);
const totalDur = tSplit + sBDur;
const totalFrames = Math.round(totalDur * FPS);

const bgPath = path.join(epDir, sA.image_file);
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
const TOTAL = ${totalDur.toFixed(4)};
const BG_URI = ${JSON.stringify(bgUri)};

function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function lerp(a, b, t) { return a + (b - a) * t; }
function smoothstep(a, b, x) { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

// Piecewise cubic Bezier path sampler (returns x, y, tangent angle, and global progress u in 0..1)
function evalPolylineBez(segs, u) {
  const n = segs.length;
  const scaled = clamp(u, 0, 0.99999) * n;
  const idx = Math.floor(scaled);
  const t = scaled - idx;
  const pts = segs[idx];
  const m = 1 - t;
  const x = m*m*m*pts[0][0] + 3*m*m*t*pts[1][0] + 3*m*t*t*pts[2][0] + t*t*t*pts[3][0];
  const y = m*m*m*pts[0][1] + 3*m*m*t*pts[1][1] + 3*m*t*t*pts[2][1] + t*t*t*pts[3][1];
  const dx = 3*m*m*(pts[1][0]-pts[0][0]) + 6*m*t*(pts[2][0]-pts[1][0]) + 3*t*t*(pts[3][0]-pts[2][0]);
  const dy = 3*m*m*(pts[1][1]-pts[0][1]) + 6*m*t*(pts[2][1]-pts[1][1]) + 3*t*t*(pts[3][1]-pts[2][1]);
  return { x, y, ang: Math.atan2(dy, dx), u };
}

// Geometry calibrated precisely to masters/m7_kang_cross_section.jpg (1280x720 logical space)
const FIREBOX = { x: 192, y: 556, r: 62 };
const BED_DECK = { x: 345, y: 416, w: 648, h: 72 };
const FLUE_ZONE = { x: 392, y: 492, w: 618, h: 86 };
const FLUE_LANES = [
  // Lane 0 (upper winding flue pass -> tall right chimney center x=1092)
  [
    [[215, 540], [320, 534], [435, 504], [565, 520]],
    [[565, 520], [695, 536], [835, 504], [990, 518]],
    [[990, 518], [1072, 515], [1088, 360], [1090, 92]],
  ],
  // Lane 1 (mid winding flue pass -> tall right chimney center x=1094)
  [
    [[212, 558], [335, 556], [465, 534], [610, 548]],
    [[610, 548], [745, 560], [875, 528], [1005, 538]],
    [[1005, 538], [1080, 532], [1094, 370], [1094, 90]],
  ],
  // Lane 2 (lower winding flue pass -> tall right chimney center x=1098)
  [
    [[208, 570], [350, 574], [505, 560], [650, 568]],
    [[650, 568], [790, 574], [910, 554], [1020, 556]],
    [[1020, 556], [1086, 548], [1098, 385], [1098, 94]],
  ],
];

function seededRng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}
const rng = seededRng(1100);

const flueParticles = Array.from({ length: 54 }, (_, i) => ({
  lane: i % FLUE_LANES.length,
  phase: rng(),
  speed: 0.21 + rng() * 0.08,
  len: 28 + rng() * 18,
  w: 3.6 + rng() * 2.2,
}));

const heatWaves = Array.from({ length: 18 }, (_, i) => ({
  x: BED_DECK.x + 115 + (i + 0.5) * ((BED_DECK.w - 140) / 18),
  phase: rng(),
  speed: 0.24 + rng() * 0.09,
  amp: 7 + rng() * 4.5,
  height: 105 + rng() * 38,
}));

function drawRoundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}

function drawBadge(ctx, cx, cy, lines, opts) {
  const { bg, border, fg, subFg, fontSize = 21, subSize = 14, padX = 18, padY = 10, alpha = 1 } = opts;
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.font = '900 ' + fontSize + 'px "Segoe UI", Arial, sans-serif';
  let maxW = ctx.measureText(lines[0]).width;
  if (lines[1]) {
    ctx.font = '700 ' + subSize + 'px "Segoe UI", Arial, sans-serif';
    maxW = Math.max(maxW, ctx.measureText(lines[1]).width);
  }
  const bw = maxW + padX * 2;
  const bh = padY * 2 + fontSize + (lines[1] ? subSize + 6 : 0);
  const x = cx - bw / 2;
  const y = cy - bh / 2;

  ctx.fillStyle = 'rgba(20, 24, 28, 0.18)';
  drawRoundRect(ctx, x + 3, y + 5, bw, bh, 10);
  ctx.fill();

  ctx.fillStyle = bg;
  ctx.strokeStyle = border;
  ctx.lineWidth = 2.5;
  drawRoundRect(ctx, x, y, bw, bh, 10);
  ctx.fill();
  ctx.stroke();

  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  ctx.fillStyle = fg;
  ctx.font = '900 ' + fontSize + 'px "Segoe UI", Arial, sans-serif';
  ctx.fillText(lines[0], cx, y + padY);

  if (lines[1]) {
    ctx.fillStyle = subFg || fg;
    ctx.font = '700 ' + subSize + 'px "Segoe UI", Arial, sans-serif';
    ctx.fillText(lines[1], cx, y + padY + fontSize + 5);
  }
  ctx.restore();
}

function heatColor(u) {
  // u = 0 (stove firebox: hot orange-red) -> 0.65 (warm terracotta-amber) -> 1.0 (cool grey-blue chimney exhaust)
  if (u < 0.65) {
    const k = u / 0.65;
    const r = Math.round(lerp(236, 214, k));
    const g = Math.round(lerp(88, 146, k));
    const b = Math.round(lerp(28, 48, k));
    return \`rgb(\${r},\${g},\${b})\`;
  }
  const k = (u - 0.65) / 0.35;
  const r = Math.round(lerp(214, 132, k));
  const g = Math.round(lerp(146, 152, k));
  const b = Math.round(lerp(48, 168, k));
  return \`rgb(\${r},\${g},\${b})\`;
}

window.initAnim = async () => {
  const img = new Image();
  img.src = BG_URI;
  await img.decode();
  const canvas = document.getElementById('c');
  const ctx = canvas.getContext('2d', { willReadFrequently: true });

  let flueClock = 0;
  let lastT = 0;

  window.renderFrame = (t) => {
    const dt = Math.max(0, t - lastT);
    lastT = t;

    const chargeW = 1 - smoothstep(T_SPLIT - 0.25, T_SPLIT + 0.45, t);
    const nightW  = smoothstep(T_SPLIT - 0.25, T_SPLIT + 0.45, t);
    const chargeBadgeA = 1 - smoothstep(T_SPLIT - 0.28, T_SPLIT - 0.02, t);
    const nightBadgeA  = smoothstep(T_SPLIT + 0.02, T_SPLIT + 0.28, t);

    flueClock += dt * (0.15 + 0.85 * chargeW);

    // Subtle steady camera breath
    const zoom = 1.0 + 0.04 * smoothstep(0, TOTAL, t);
    const panX = -16 * smoothstep(0, TOTAL, t);
    const panY = -8 * smoothstep(T_SPLIT, TOTAL, t);

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, OUT_W, OUT_H);
    ctx.setTransform(SCALE_X, 0, 0, SCALE_Y, 0, 0);
    ctx.save();
    ctx.translate(W / 2 + panX, H / 2 + panY);
    ctx.scale(zoom, zoom);
    ctx.translate(-W / 2, -H / 2);

    // 1. Hand-drawn Kang cross-section base plate
    ctx.drawImage(img, 0, 0, W, H);

    // 2. Subtle midnight cool atmospheric wash in upper room during Phase 2
    if (nightW > 0.01) {
      const gradNight = ctx.createLinearGradient(0, 0, 0, BED_DECK.y);
      gradNight.addColorStop(0, \`rgba(18, 38, 62, \${(0.24 * nightW).toFixed(3)})\`);
      gradNight.addColorStop(1, \`rgba(18, 38, 62, \${(0.06 * nightW).toFixed(3)})\`);
      ctx.fillStyle = gradNight;
      ctx.fillRect(0, 0, W, BED_DECK.y);
    }

    // 3. Firebox ember glow (bright during dinner charging, dims when damper closes)
    const flicker = 0.88 + 0.12 * Math.sin(t * 17.3);
    const fireAlpha = (0.12 + 0.52 * chargeW) * flicker;
    const fg = ctx.createRadialGradient(FIREBOX.x, FIREBOX.y, 6, FIREBOX.x, FIREBOX.y, FIREBOX.r * 1.45);
    fg.addColorStop(0, \`rgba(255, 198, 72, \${fireAlpha.toFixed(3)})\`);
    fg.addColorStop(0.55, \`rgba(232, 92, 24, \${(fireAlpha * 0.65).toFixed(3)})\`);
    fg.addColorStop(1, 'rgba(232, 92, 24, 0)');
    ctx.fillStyle = fg;
    ctx.beginPath();
    ctx.arc(FIREBOX.x, FIREBOX.y, FIREBOX.r * 1.45, 0, Math.PI * 2);
    ctx.fill();

    // 4. Thermal masonry battery glow building inside the Kang brick deck & flue chamber
    const deckHeat = clamp(smoothstep(0.6, T_SPLIT, t) * 0.72 + nightW * 0.28, 0, 1);
    const deckGrad = ctx.createLinearGradient(BED_DECK.x, BED_DECK.y, BED_DECK.x + BED_DECK.w, BED_DECK.y);
    deckGrad.addColorStop(0, \`rgba(234, 112, 34, \${(0.32 * deckHeat).toFixed(3)})\`);
    deckGrad.addColorStop(0.65, \`rgba(234, 146, 52, \${(0.24 * deckHeat).toFixed(3)})\`);
    deckGrad.addColorStop(1, \`rgba(220, 166, 86, \${(0.14 * deckHeat).toFixed(3)})\`);
    ctx.fillStyle = deckGrad;
    drawRoundRect(ctx, FLUE_ZONE.x, FLUE_ZONE.y, FLUE_ZONE.w, FLUE_ZONE.h, 8);
    ctx.fill();
    drawRoundRect(ctx, BED_DECK.x, BED_DECK.y, BED_DECK.w, BED_DECK.h, 10);
    ctx.fill();

    // 5. Phase 1: Animated hot exhaust streamlines snaking through winding flues to chimney
    if (chargeW > 0.02) {
      for (const p of flueParticles) {
        const u = (p.phase + flueClock * p.speed) % 1;
        const fade = Math.sin(Math.PI * u) * chargeW;
        const pos = evalPolylineBez(FLUE_LANES[p.lane], u);
        ctx.save();
        ctx.translate(pos.x, pos.y);
        ctx.rotate(pos.ang);
        ctx.globalAlpha = fade * 0.88;
        const col = heatColor(u);
        ctx.strokeStyle = col;
        ctx.lineWidth = p.w;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(-p.len * 0.6, 0);
        ctx.lineTo(p.len * 0.4, 0);
        ctx.stroke();
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.moveTo(p.len * 0.56, 0);
        ctx.lineTo(p.len * 0.16, -p.w * 1.15);
        ctx.lineTo(p.len * 0.16, p.w * 1.15);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }
    }

    // 6. Phase 2: Gentle rising radiant warmth waves directly above the Kang sleeping surface
    const radStrength = smoothstep(T_SPLIT - 0.5, T_SPLIT + 0.6, t);
    if (radStrength > 0.01) {
      for (const hw of heatWaves) {
        const u = (hw.phase + t * hw.speed) % 1;
        const yBase = BED_DECK.y - 6 - u * hw.height;
        const alpha = Math.sin(Math.PI * u) * radStrength * 0.78;
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.strokeStyle = '#E87E2A';
        ctx.lineWidth = 3.2;
        ctx.lineCap = 'round';
        ctx.beginPath();
        for (let k = 0; k <= 12; k++) {
          const f = k / 12;
          const wy = yBase - f * 38;
          const wx = hw.x + Math.sin(f * Math.PI * 2.2 + t * 5.0 + hw.phase * 10) * hw.amp;
          if (k === 0) ctx.moveTo(wx, wy);
          else ctx.lineTo(wx, wy);
        }
        ctx.stroke();
        ctx.restore();
      }
    }

    ctx.restore(); // end camera transform — UI labels stay crisp & unblurred!

    // 7. Strictly non-overlapping top header & mid-height callout badges (clear of right chimney x>=1040 & subtitles y>=590!)
    if (chargeBadgeA > 0.01) {
      drawBadge(ctx, 540, 66, ['EVENING DINNER  •  CHARGING THE KANG'], {
        bg: '#B84B1D', border: '#16181C', fg: '#FFFFFF', fontSize: 23, padX: 26, padY: 11, alpha: chargeBadgeA,
      });
      drawBadge(ctx, 205, 225, ['KITCHEN STOVE', 'COOKS DINNER + HEATS BED'], {
        bg: '#FBE1C5', border: '#A84317', fg: '#6B280A', subFg: '#8E3710',
        fontSize: 18, subSize: 13, padX: 16, padY: 9, alpha: chargeBadgeA,
      });
      drawBadge(ctx, 680, 215, ['HUOLONG BRICK FLUES', 'SLOWS SMOKE → STORES 36–64% HEAT'], {
        bg: '#22262C', border: '#D97736', fg: '#F5B85B', subFg: '#EFECE3',
        fontSize: 19, subSize: 13, padX: 18, padY: 10, alpha: chargeBadgeA,
      });
    }

    if (nightBadgeA > 0.01) {
      drawBadge(ctx, 540, 66, ['MIDNIGHT  •  RADIANT THERMAL BATTERY'], {
        bg: '#163B52', border: '#16181C', fg: '#F9F5EB', fontSize: 23, padX: 26, padY: 11, alpha: nightBadgeA,
      });
      drawBadge(ctx, 205, 225, ['CLAY DAMPER SHUT', 'ZERO HEAT ESCAPES'], {
        bg: '#EFECE3', border: '#4A545E', fg: '#232A30', subFg: '#525C66',
        fontSize: 18, subSize: 13, padX: 16, padY: 9, alpha: nightBadgeA,
      });
      drawBadge(ctx, 680, 205, ['35–40°C OVERNIGHT BED', 'RADIANT WARMTH STRAIGHT TO SLEEPER'], {
        bg: '#22262C', border: '#E88A38', fg: '#F7C26B', subFg: '#F5F1E6',
        fontSize: 20, subSize: 13, padX: 20, padY: 10, alpha: nightBadgeA,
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
        console.log(`Kang anim frame ${got}/${totalFrames} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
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
  console.log(`Saved continuous Kang animation: ${outMp4} (${totalDur.toFixed(2)}s)`);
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
