/**
 * Renders EP03 Yingxian Wooden Pagoda Seismic Damping Cycle (`s067_seismic_anim` + `s068_seismic_anim_cont`)
 * as ONE completely continuous, native-1080p 30fps animated engineering diagram directly over the
 * hand-drawn vertical cutaway (`masters/m7_pagoda_seismic_cutaway.jpg`):
 *   Phase 1 (0 .. tSplit):       EARTHQUAKE SHOCKWAVE — horizontal seismic waves rock the stone base;
 *                                upper wooden tiers flex smoothly along a damped shear curve while
 *                                glowing teal highlights illuminate the 4 hidden X-brace belt floors
 *                                and free-resting column pedestals (base isolation).
 *   Phase 2 (tSplit .. total):   DOUGONG FRICTION DAMPING — warm amber energy rings pulse across every
 *                                bracketed eave layer as microscopic wood-on-wood friction sheds kinetic
 *                                shock into harmless heat and gravity gently self-centers the tower!
 *
 * NOTE: After generating `masters/m7_pagoda_seismic_cutaway.jpg`, calibrate BASE_Y, SPIRE_Y,
 * TOWER_CX, MEZZ_YS, and EAVE_YS in 1280x720 logical coordinates to match exact drawn geometry!
 */
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const { chromium } = require('playwright-core');

const REPO_ROOT = path.resolve(__dirname, '..');
const epDir = path.resolve(process.argv[2] || path.join(REPO_ROOT, 'episodes', 'ep03_yingxian_pagoda'));
const outMp4 = process.argv[3] || path.join(epDir, 'build_segs', 'pagoda_seismic_continuous.mp4');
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

const idx0 = sb.shots.findIndex(
  (s) => s.id === 's067_seismic_anim' || (s.custom_anim_script && s.custom_anim_script.includes('render_pagoda_seismic_anim'))
);
const baseIdx = idx0 >= 0 ? idx0 : 66;
const sA = sb.shots[baseIdx];
const sB = sb.shots[baseIdx + 1] || { duration_sec: 5.5 };
const tSplit = Number(sA.duration_sec);
const sBDur = Number(sB.duration_sec);
const totalDur = tSplit + sBDur;
const totalFrames = Math.round(totalDur * FPS);

const bgPath = path.join(epDir, sA.image_file);
const bgUri = `data:image/jpeg;base64,${fs.readFileSync(bgPath).toString('base64')}`;

const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; padding: 0; overflow: hidden; background: #F8F4E8; }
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

// Exact 1280x720 geometry matching masters/m7_pagoda_seismic_cutaway.jpg (sub-pixel aligned!)
const TOWER_CX = 640;
const BASE_Y = 602;
const SPIRE_Y = 14;
const MEZZ_BANDS = [
  { y: 489, w: 340, h: 34 },
  { y: 385, w: 296, h: 30 },
  { y: 290, w: 256, h: 28 },
  { y: 201, w: 216, h: 26 },
];
const DOUGONG_NODES = [
  { y: 514, spread: 185 },
  { y: 408, spread: 158 },
  { y: 312, spread: 136 },
  { y: 222, spread: 116 },
  { y: 140, spread: 96 },
];

function seededRng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}
const rng = seededRng(1056);

const heatSparks = Array.from({ length: 44 }, (_, i) => {
  const n = DOUGONG_NODES[i % DOUGONG_NODES.length];
  const side = (i % 2 === 0) ? -1 : 1;
  return {
    baseX: TOWER_CX + side * (n.spread * (0.45 + 0.58 * rng())),
    baseY: n.y + (rng() - 0.5) * 14,
    dir: side,
    phase: rng(),
    speed: 0.45 + rng() * 0.35,
    r: 3.0 + rng() * 2.8,
  };
});

function drawRoundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
}

function drawBadge(ctx, cx, cy, lines, opts) {
  const { bg, border, fg, subFg, fontSize = 20, subSize = 13, padX = 18, padY = 10, alpha = 1 } = opts;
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

  ctx.fillStyle = 'rgba(20, 24, 28, 0.16)';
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

function drawPointer(ctx, x1, y1, x2, y2, color, alpha) {
  if (alpha <= 0.01) return;
  ctx.save();
  ctx.globalAlpha = alpha * 0.9;
  ctx.strokeStyle = color;
  ctx.lineWidth = 2.6;
  ctx.setLineDash([6, 5]);
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x2, y2, 5.5, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

window.initAnim = async () => {
  const img = new Image();
  img.src = BG_URI;
  await img.decode();
  const canvas = document.getElementById('c');
  const ctx = canvas.getContext('2d', { willReadFrequently: true });

  // Horizontal slice shear offset at logical height y
  function swayOffsetAt(y, t) {
    const hNorm = clamp((BASE_Y - y) / Math.max(1, BASE_Y - SPIRE_Y), 0, 1);
    // Quake energy ramps up fast in Phase 1, flexes smoothly in Phase 2, and gently damps down toward end
    const envelope = smoothstep(0.15, 0.85, t) * (1 - 0.62 * smoothstep(TOTAL - 2.2, TOTAL, t));
    const groundShift = Math.sin(t * 7.8) * 5.0 * (1 - smoothstep(T_SPLIT + 0.5, TOTAL - 0.8, t)) * smoothstep(0.1, 0.7, t);
    // First-mode flexible timber shear curve with slight traveling phase lag up the 9 stories
    const flexShift = Math.sin(t * 4.6 - hNorm * 1.15) * (15.5 * Math.pow(hNorm, 1.35)) * envelope;
    return groundShift + flexShift;
  }

  window.renderFrame = (t) => {
    const p1A = 1 - smoothstep(T_SPLIT - 0.28, T_SPLIT - 0.02, t);
    const p2A = smoothstep(T_SPLIT + 0.02, T_SPLIT + 0.28, t);
    const p1W = 1 - smoothstep(T_SPLIT - 0.30, T_SPLIT + 0.45, t);
    const p2W = smoothstep(T_SPLIT - 0.30, T_SPLIT + 0.45, t);

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, OUT_W, OUT_H);
    ctx.setTransform(SCALE_X, 0, 0, SCALE_Y, 0, 0);

    // Fill warm parchment backdrop cleanly so edge pixels never show during subtle horizontal sway
    ctx.fillStyle = '#F7F1E1';
    ctx.fillRect(0, 0, W, H);

    // 1. Render hand-drawn cutaway via fine horizontal strips so the actual tower subtly flexes in real time!
    const stripH = 6;
    const srcScaleY = img.height / H;
    for (let y = 0; y < H; y += stripH) {
      const dx = swayOffsetAt(y + stripH * 0.5, t);
      const sy = Math.floor(y * srcScaleY);
      const sh = Math.max(1, Math.ceil(stripH * srcScaleY));
      ctx.drawImage(img, 0, sy, img.width, sh, dx, y, W, stripH + 0.6);
    }

    // 2. Seismic ground-wave ripples pulsing beneath the stone foundation platform
    const quakeInt = smoothstep(0.15, 0.8, t) * (1 - 0.65 * smoothstep(TOTAL - 2.0, TOTAL, t));
    if (quakeInt > 0.02) {
      ctx.save();
      for (let k = 0; k < 3; k++) {
        const yWave = BASE_Y + 14 + k * 14;
        ctx.strokeStyle = k === 0 ? '#C94A2A' : '#D97736';
        ctx.globalAlpha = quakeInt * (0.68 - k * 0.16);
        ctx.lineWidth = 3.2 - k * 0.6;
        ctx.beginPath();
        for (let x = 180; x <= 1100; x += 12) {
          const atten = Math.sin(Math.PI * (x - 180) / 920);
          const wy = yWave + Math.sin((x - t * 290) * 0.045 + k * 1.4) * (6.5 * atten * quakeInt);
          if (x === 180) ctx.moveTo(x, wy);
          else ctx.lineTo(x, wy);
        }
        ctx.stroke();
      }
      ctx.restore();
    }

    // 3. Phase 1 Highlight: 4 Hidden Mezzanine X-Brace Belt Rings pulsing in crisp Jade-Teal
    if (p1W > 0.02) {
      const pulse = 0.55 + 0.45 * Math.sin(t * 6.5);
      for (const b of MEZZ_BANDS) {
        const dx = swayOffsetAt(b.y, t);
        ctx.save();
        ctx.globalAlpha = p1W * (0.28 + 0.22 * pulse);
        ctx.fillStyle = '#2E8B6E';
        drawRoundRect(ctx, TOWER_CX - b.w / 2 + dx, b.y - b.h / 2, b.w, b.h, 6);
        ctx.fill();
        ctx.globalAlpha = p1W * 0.85;
        ctx.strokeStyle = '#1D6B53';
        ctx.lineWidth = 2.4;
        ctx.stroke();
        ctx.restore();
      }
    }

    // 4. Phase 2 Highlight: Dougong Friction Damper Rings + Floating Friction Heat Dissipation Sparks!
    if (p2W > 0.02) {
      const pulse = 0.5 + 0.5 * Math.sin(t * 8.0);
      for (const n of DOUGONG_NODES) {
        const dx = swayOffsetAt(n.y, t);
        for (const side of [-1, 1]) {
          const nx = TOWER_CX + side * n.spread * 0.72 + dx;
          const grad = ctx.createRadialGradient(nx, n.y, 4, nx, n.y, 34);
          grad.addColorStop(0, \`rgba(245, 168, 56, \${(p2W * (0.55 + 0.30 * pulse)).toFixed(3)})\`);
          grad.addColorStop(0.6, \`rgba(222, 102, 30, \${(p2W * 0.28).toFixed(3)})\`);
          grad.addColorStop(1, 'rgba(222, 102, 30, 0)');
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.arc(nx, n.y, 34, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      // Subtle glowing amber friction sparks drifting outward from bracket layers
      for (const sp of heatSparks) {
        const u = (sp.phase + t * sp.speed) % 1;
        const dx = swayOffsetAt(sp.baseY, t);
        const px = sp.baseX + dx + sp.dir * u * 54;
        const py = sp.baseY - u * 22 + Math.sin(u * Math.PI * 2) * 5;
        ctx.save();
        ctx.globalAlpha = Math.sin(Math.PI * u) * p2W * 0.85;
        ctx.fillStyle = '#E87E2A';
        ctx.beginPath();
        ctx.arc(px, py, sp.r * (1 - 0.35 * u), 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }

    // 5. Crisp Left & Right Margin Callout Badges (strictly clear of central tower x=430..850 & bottom subtitles y>=585!)
    if (p1A > 0.01) {
      drawBadge(ctx, 225, 92, ['SEISMIC SHOCKWAVE', 'TUBE-IN-TUBE + HIDDEN TRUSSES'], {
        bg: '#163B52', border: '#16181C', fg: '#F9F5EB', subFg: '#A5D6E7',
        fontSize: 20, subSize: 13, padX: 20, padY: 11, alpha: p1A,
      });
      drawBadge(ctx, 1055, 290, ['4 HIDDEN MEZZANINES', 'DIAGONAL X-BRACE BELTS'], {
        bg: '#E3F4EE', border: '#1D6B53', fg: '#134A38', subFg: '#1F6B52',
        fontSize: 18, subSize: 13, padX: 16, padY: 10, alpha: p1A,
      });
      drawPointer(ctx, 912, 290, TOWER_CX + 128 + swayOffsetAt(290, t), 290, '#1D6B53', p1A);

      drawBadge(ctx, 215, 470, ['FREE-RESTING BASES', 'SLIP ISOLATION ON STONE'], {
        bg: '#EFECE3', border: '#4A545E', fg: '#232A30', subFg: '#525C66',
        fontSize: 18, subSize: 13, padX: 16, padY: 10, alpha: p1A,
      });
      drawPointer(ctx, 350, 495, TOWER_CX - 184 + swayOffsetAt(596, t), 596, '#4A545E', p1A);
    }

    if (p2A > 0.01) {
      drawBadge(ctx, 225, 92, ['FRICTION SHOCK DAMPING', '54 TYPES OF DOUGONG BRACKETS'], {
        bg: '#B84B1D', border: '#16181C', fg: '#FFFFFF', subFg: '#FDE4C8',
        fontSize: 20, subSize: 13, padX: 20, padY: 11, alpha: p2A,
      });
      drawBadge(ctx, 1055, 312, ['~480 FRICTION NODES', 'SHEDS QUAKE ENERGY AS HEAT'], {
        bg: '#22262C', border: '#E88A38', fg: '#F7C26B', subFg: '#F5F1E6',
        fontSize: 18, subSize: 13, padX: 16, padY: 10, alpha: p2A,
      });
      drawPointer(ctx, 912, 312, TOWER_CX + 132 + swayOffsetAt(312, t), 312, '#D97736', p2A);

      drawBadge(ctx, 215, 410, ['ZERO IRON NAILS', 'GRAVITY SELF-CENTERS FRAME'], {
        bg: '#FBE1C5', border: '#A84317', fg: '#6B280A', subFg: '#8E3710',
        fontSize: 18, subSize: 13, padX: 16, padY: 10, alpha: p2A,
      });
      drawPointer(ctx, 350, 410, TOWER_CX - 152 + swayOffsetAt(408, t), 408, '#A84317', p2A);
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
        console.log(`Pagoda seismic anim frame ${got}/${totalFrames} (${((Date.now() - t0) / 1000).toFixed(1)}s)`);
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
  console.log(`Saved continuous Pagoda seismic animation: ${outMp4} (${totalDur.toFixed(2)}s)`);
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
