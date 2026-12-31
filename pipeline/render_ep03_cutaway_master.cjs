/**
 * Generates an architecturally exact, flat 2D hand-inked cel-shaded cross-section master plate
 * (`masters/m7_pagoda_seismic_cutaway.jpg`, 1280x720) for EP03 Yingxian Wooden Pagoda:
 *   - Broad 2-tier grey carved stone foundation platform (y=600..662)
 *   - Exactly 5 tall visible interior stories (6 sweeping grey tiled eaves, double eave on Floor 1)
 *   - Exactly 4 narrow hidden mezzanine structural bands packed with bold diagonal timber X-braces
 *   - Concentric outer + inner red-brown larch timber columns (tube-in-tube skeleton)
 *   - Layered dougong timber bracket clusters beneath every eave
 *   - 10m dark cast-iron finial spire + taut corner chains at top
 *   - Zero text, zero arrows, zero borders, warm parchment palette matching m1..m6.
 */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright-core');

const outPath = path.resolve(
  process.argv[2] || path.join(__dirname, '..', 'episodes', 'ep03_yingxian_pagoda', 'masters', 'm7_pagoda_seismic_cutaway.jpg')
);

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

const CX = 640;

// Exact 9 internal levels from bottom to top (5 open halls + 4 hidden X-brace mezzanines)
// Base stone platform: y = 602..664
const FLOORS = [
  // Floor 1 (tall ground floor + double eave collar + ground-floor Buddha silhouette)
  { kind: 'hall', idx: 1, yBot: 602, yTop: 506, halfW: 190, innerW: 94, eaveW: 258, hasDoubleEave: true },
  { kind: 'mezz', idx: 1, yBot: 506, yTop: 472, halfW: 170, innerW: 86 },
  { kind: 'hall', idx: 2, yBot: 472, yTop: 400, halfW: 162, innerW: 82, eaveW: 224 },
  { kind: 'mezz', idx: 2, yBot: 400, yTop: 370, halfW: 148, innerW: 76 },
  { kind: 'hall', idx: 3, yBot: 370, yTop: 304, halfW: 140, innerW: 72, eaveW: 198 },
  { kind: 'mezz', idx: 3, yBot: 304, yTop: 276, halfW: 128, innerW: 66 },
  { kind: 'hall', idx: 4, yBot: 276, yTop: 214, halfW: 120, innerW: 62, eaveW: 174 },
  { kind: 'mezz', idx: 4, yBot: 214, yTop: 188, halfW: 108, innerW: 56 },
  { kind: 'hall', idx: 5, yBot: 188, yTop: 132, halfW: 100, innerW: 52, eaveW: 152, isTop: true },
];

function drawDougong(x, y, scale = 1.0) {
  const w1 = 22 * scale, h1 = 6 * scale;
  const w2 = 34 * scale, h2 = 6 * scale;
  const w3 = 44 * scale, h3 = 6 * scale;
  return `
    <g fill="#B65B32" stroke="#1E1C1A" stroke-width="1.8" stroke-linejoin="round">
      <rect x="${x - w1 / 2}" y="${y - h1}" width="${w1}" height="${h1}" rx="1"/>
      <rect x="${x - w2 / 2}" y="${y - h1 - h2}" width="${w2}" height="${h2}" rx="1"/>
      <rect x="${x - w3 / 2}" y="${y - h1 - h2 - h3}" width="${w3}" height="${h3}" rx="1"/>
      <rect x="${x - w1 * 0.8}" y="${y - h1 - h2 - h3 - 3}" width="${w1 * 0.45}" height="${h3 + 2}" fill="#8F3F1F"/>
      <rect x="${x + w1 * 0.35}" y="${y - h1 - h2 - h3 - 3}" width="${w1 * 0.45}" height="${h3 + 2}" fill="#8F3F1F"/>
    </g>
  `;
}

function drawEaveWings(yBase, innerEdge, outerEdge, thickness = 22) {
  // Left & right upturned curved grey tiled eaves sticking out from the cut section
  const lx0 = CX - innerEdge, lx1 = CX - outerEdge;
  const rx0 = CX + innerEdge, rx1 = CX + outerEdge;
  const yTip = yBase - 8;
  const yRidge = yBase - thickness;
  const ribCount = 5;
  let ribs = '';
  for (let i = 1; i < ribCount; i++) {
    const f = i / ribCount;
    const xl = lx0 + (lx1 - lx0) * f;
    const xr = rx0 + (rx1 - rx0) * f;
    ribs += `<line x1="${xl}" y1="${yRidge + f * 9}" x2="${xl - 6}" y2="${yBase - f * 5}" stroke="#2F3338" stroke-width="1.3" opacity="0.65"/>`;
    ribs += `<line x1="${xr}" y1="${yRidge + f * 9}" x2="${xr + 6}" y2="${yBase - f * 5}" stroke="#2F3338" stroke-width="1.3" opacity="0.65"/>`;
  }
  return `
    <g stroke="#1E1C1A" stroke-width="2.2" stroke-linejoin="round">
      <!-- Left eave -->
      <path d="M ${lx0},${yBase} L ${lx1 + 14},${yBase - 2} Q ${lx1 + 2},${yBase - 4} ${lx1 - 6},${yTip - 6} Q ${lx1 + 12},${yRidge + 6} ${lx0},${yRidge} Z" fill="#6F777E"/>
      <path d="M ${lx0},${yBase} L ${lx1 + 10},${yBase - 1} L ${lx1 + 12},${yBase + 6} L ${lx0},${yBase + 7} Z" fill="#8C4828"/>
      <!-- Right eave -->
      <path d="M ${rx0},${yBase} L ${rx1 - 14},${yBase - 2} Q ${rx1 - 2},${yBase - 4} ${rx1 + 6},${yTip - 6} Q ${rx1 - 12},${yRidge + 6} ${rx0},${yRidge} Z" fill="#6F777E"/>
      <path d="M ${rx0},${yBase} L ${rx1 - 10},${yBase - 1} L ${rx1 - 12},${yBase + 6} L ${rx0},${yBase + 7} Z" fill="#8C4828"/>
      ${ribs}
    </g>
  `;
}

let svgLayers = '';

// 1. Subtle ground baseline & two-tiered carved stone masonry foundation platform
svgLayers += `
  <line x1="160" y1="664" x2="1120" y2="664" stroke="#2B2825" stroke-width="2.5" stroke-linecap="round"/>
  <!-- Lower stone tier -->
  <rect x="${CX - 266}" y="628" width="532" height="36" fill="#A6ABB0" stroke="#1E1C1A" stroke-width="2.5"/>
  <!-- Upper stone tier -->
  <rect x="${CX - 236}" y="602" width="472" height="26" fill="#BFC4C8" stroke="#1E1C1A" stroke-width="2.5"/>
`;
// Stone masonry brick lines
for (let sx = CX - 230; sx <= CX + 230; sx += 46) {
  svgLayers += `<line x1="${sx}" y1="628" x2="${sx}" y2="664" stroke="#4D5258" stroke-width="1.3"/>`;
}
for (let sx = CX - 205; sx <= CX + 205; sx += 42) {
  svgLayers += `<line x1="${sx}" y1="602" x2="${sx}" y2="628" stroke="#5A6066" stroke-width="1.3"/>`;
}
// Central stairs cutout on stone base
svgLayers += `
  <rect x="${CX - 34}" y="606" width="68" height="58" fill="#CFD3D6" stroke="#1E1C1A" stroke-width="2.2"/>
`;
for (let sy = 614; sy < 662; sy += 8) {
  svgLayers += `<line x1="${CX - 34}" y1="${sy}" x2="${CX + 34}" y2="${sy}" stroke="#4E5359" stroke-width="1.4"/>`;
}

// 2. Render all 9 internal levels (5 open halls + 4 hidden X-brace mezzanines)
for (const f of FLOORS) {
  const xL = CX - f.halfW;
  const wTot = f.halfW * 2;
  const h = f.yBot - f.yTop;
  const colW = f.kind === 'hall' ? 14 : 11;
  const xInL = CX - f.innerW;
  const xInR = CX + f.innerW;

  if (f.kind === 'hall') {
    // Open hollow interior hall backdrop (warm soft sunlit cream)
    svgLayers += `
      <rect x="${xL}" y="${f.yTop}" width="${wTot}" height="${h}" fill="#F2E4C8" stroke="#1E1C1A" stroke-width="2.4"/>
      <!-- Inner sanctuary recess slightly warmer -->
      <rect x="${xInL}" y="${f.yTop + 8}" width="${f.innerW * 2}" height="${h - 8}" fill="#E8D3AD" stroke="none"/>
    `;

    // Floor 1: Ground-floor clay-brick shear side panels + serene golden Buddha silhouette in sanctuary
    if (f.idx === 1) {
      svgLayers += `
        <!-- Original thick clay-brick perimeter shear infill panels on left & right bays -->
        <rect x="${xL + colW}" y="${f.yTop + 14}" width="${f.halfW - f.innerW - colW - 8}" height="${h - 14}" fill="#D6BA92" stroke="#1E1C1A" stroke-width="1.8"/>
        <rect x="${xInR + 8}" y="${f.yTop + 14}" width="${f.halfW - f.innerW - colW - 8}" height="${h - 14}" fill="#D6BA92" stroke="#1E1C1A" stroke-width="1.8"/>
        <!-- Serene 11m gilded Buddha silhouette inside central core -->
        <g stroke="#5E4620" stroke-width="1.6" fill="#D4A64A">
          <ellipse cx="${CX}" cy="${f.yBot - 52}" rx="20" ry="20" fill="#E6C36B" opacity="0.55" stroke="none"/>
          <path d="M ${CX - 34},${f.yBot - 10} L ${CX + 34},${f.yBot - 10} L ${CX + 26},${f.yBot - 22} L ${CX - 26},${f.yBot - 22} Z" fill="#B58536"/>
          <path d="M ${CX - 24},${f.yBot - 22} Q ${CX - 20},${f.yBot - 44} ${CX - 10},${f.yBot - 48} L ${CX + 10},${f.yBot - 48} Q ${CX + 20},${f.yBot - 44} ${CX + 24},${f.yBot - 22} Z"/>
          <circle cx="${CX}" cy="${f.yBot - 56}" r="10"/>
          <circle cx="${CX}" cy="${f.yBot - 67}" r="4"/>
        </g>
        <!-- Stone pedestal drums under floor-1 columns (free-resting base isolation!) -->
        <rect x="${xL - 3}" y="${f.yBot - 9}" width="${colW + 6}" height="9" rx="2" fill="#8C9298" stroke="#1E1C1A" stroke-width="1.8"/>
        <rect x="${xInL - 3}" y="${f.yBot - 9}" width="${colW + 6}" height="9" rx="2" fill="#8C9298" stroke="#1E1C1A" stroke-width="1.8"/>
        <rect x="${xInR - colW - 3}" y="${f.yBot - 9}" width="${colW + 6}" height="9" rx="2" fill="#8C9298" stroke="#1E1C1A" stroke-width="1.8"/>
        <rect x="${CX + f.halfW - colW - 3}" y="${f.yBot - 9}" width="${colW + 6}" height="9" rx="2" fill="#8C9298" stroke="#1E1C1A" stroke-width="1.8"/>
      `;
    } else {
      // Smaller seated shrine figure in upper open halls for authentic scale
      const figScale = Math.max(0.55, 0.85 - (f.idx - 2) * 0.09);
      svgLayers += `
        <g transform="translate(${CX},${f.yBot - 6}) scale(${figScale})" fill="#CEA24C" stroke="#6E5225" stroke-width="1.5">
          <rect x="-18" y="-10" width="36" height="10" rx="2" fill="#B18339"/>
          <path d="M -14,-10 Q -10,-28 0,-30 Q 10,-28 14,-10 Z"/>
          <circle cx="0" cy="-35" r="7"/>
        </g>
      `;
    }

    // Concentric Outer + Inner Red-Brown Timber Columns (4 sliced columns visible in section!)
    const colXs = [xL, xInL, xInR - colW, CX + f.halfW - colW];
    for (const cxCol of colXs) {
      svgLayers += `<rect x="${cxCol}" y="${f.yTop}" width="${colW}" height="${h - (f.idx === 1 ? 9 : 0)}" fill="#9E3B27" stroke="#1E1C1A" stroke-width="2"/>`;
    }

    // Horizontal heavy floor tie beam & ceiling ring beam
    svgLayers += `
      <rect x="${xL - 4}" y="${f.yTop}" width="${wTot + 8}" height="10" fill="#7D3B22" stroke="#1E1C1A" stroke-width="2"/>
    `;

    // Stacked dougong bracket clusters atop outer & inner columns right under eaves!
    const dgScale = Math.max(0.68, 1.0 - (f.idx - 1) * 0.07);
    svgLayers += drawDougong(xL + colW * 0.5, f.yTop + 18, dgScale);
    svgLayers += drawDougong(CX + f.halfW - colW * 0.5, f.yTop + 18, dgScale);
    svgLayers += drawDougong(xInL + colW * 0.5, f.yTop + 16, dgScale * 0.85);
    svgLayers += drawDougong(xInR - colW * 0.5, f.yTop + 16, dgScale * 0.85);

    // Sweeping grey tiled eaves on left & right!
    if (f.hasDoubleEave) {
      // Lower skirt eave on Floor 1 (authentic Liao double-eave ground story!)
      svgLayers += drawEaveWings(f.yTop + 56, f.halfW - 2, f.eaveW + 18, 20);
      svgLayers += drawEaveWings(f.yTop + 4, f.halfW - 4, f.eaveW - 14, 22);
    } else if (!f.isTop) {
      svgLayers += drawEaveWings(f.yTop + 4, f.halfW - 4, f.eaveW, 21);
    }
  } else {
    // HIDDEN MEZZANINE STRUCTURAL FLOOR (暗层): darker timber cavity packed wall-to-wall with bold diagonal X-braces!
    svgLayers += `
      <rect x="${xL}" y="${f.yTop}" width="${wTot}" height="${h}" fill="#4A3A2E" stroke="#1E1C1A" stroke-width="2.4"/>
    `;
    // 3 bays (left, center, right) each jammed with bold wooden diagonal X-braces!
    const bays = [
      [xL + colW, xInL],
      [xInL + colW, xInR - colW],
      [xInR, CX + f.halfW - colW],
    ];
    for (const [bx0, bx1] of bays) {
      svgLayers += `
        <g stroke="#1E1C1A" stroke-width="1.8" stroke-linecap="round">
          <line x1="${bx0 + 3}" y1="${f.yBot - 3}" x2="${bx1 - 3}" y2="${f.yTop + 3}" stroke="#C98A4B" stroke-width="7"/>
          <line x1="${bx0 + 3}" y1="${f.yBot - 3}" x2="${bx1 - 3}" y2="${f.yTop + 3}" stroke="#1E1C1A" stroke-width="1.6" stroke-dasharray="none" opacity="0.25"/>
          <line x1="${bx1 - 3}" y1="${f.yBot - 3}" x2="${bx0 + 3}" y2="${f.yTop + 3}" stroke="#B37438" stroke-width="7"/>
          <!-- Clean crisp ink outlines along X-braces -->
          <polygon points="${bx0+2},${f.yBot-6} ${bx0+7},${f.yBot-2} ${bx1-2},${f.yTop+6} ${bx1-7},${f.yTop+2}" fill="#CC8E4F" stroke="#1E1C1A" stroke-width="1.7"/>
          <polygon points="${bx1-2},${f.yBot-6} ${bx1-7},${f.yBot-2} ${bx0+2},${f.yTop+6} ${bx0+7},${f.yTop+2}" fill="#BA7B3E" stroke="#1E1C1A" stroke-width="1.7"/>
        </g>
      `;
    }
    // Vertical columns passing continuously through mezzanine + top/bottom ring beams
    const colXs = [xL, xInL, xInR - colW, CX + f.halfW - colW];
    for (const cxCol of colXs) {
      svgLayers += `<rect x="${cxCol}" y="${f.yTop}" width="${colW}" height="${h}" fill="#8C3320" stroke="#1E1C1A" stroke-width="2"/>`;
    }
    svgLayers += `
      <rect x="${xL - 3}" y="${f.yTop}" width="${wTot + 6}" height="7" fill="#6E351E" stroke="#1E1C1A" stroke-width="1.8"/>
      <rect x="${xL - 3}" y="${f.yBot - 6}" width="${wTot + 6}" height="6" fill="#6E351E" stroke="#1E1C1A" stroke-width="1.8"/>
    `;
  }
}

// 3. Top octagonal pitched grey tiled roof + slender 10-meter cast-iron finial spire (tacha) + taut iron chains!
svgLayers += `
  <g stroke="#1E1C1A" stroke-width="2.4" stroke-linejoin="round">
    <!-- Top sweeping pitched roof -->
    <path d="M ${CX - 156},134 Q ${CX - 70},122 ${CX - 16},84 L ${CX + 16},84 Q ${CX + 70},122 ${CX + 156},134 L ${CX + 104},136 L ${CX - 104},136 Z" fill="#6B737A"/>
    <!-- Roof internal wooden truss cutout center peek -->
    <polygon points="${CX - 74},132 ${CX},92 ${CX + 74},132" fill="#4A3A2E" stroke="#1E1C1A" stroke-width="2"/>
    <line x1="${CX}" y1="94" x2="${CX}" y2="132" stroke="#9E3B27" stroke-width="7"/>
    <line x1="${CX - 38}" y1="132" x2="${CX}" y2="108" stroke="#C98A4B" stroke-width="5"/>
    <line x1="${CX + 38}" y1="132" x2="${CX}" y2="108" stroke="#C98A4B" stroke-width="5"/>
    <!-- 10-meter Cast-Iron Finial Spire (tacha) -->
    <rect x="${CX - 16}" y="76" width="32" height="10" rx="2" fill="#4A5056"/>
    <path d="M ${CX - 11},76 L ${CX - 7},42 L ${CX + 7},42 L ${CX + 11},76 Z" fill="#3E444A"/>
    <line x1="${CX - 9}" y1="68" x2="${CX + 9}" y2="68" stroke="#1E1C1A" stroke-width="1.6"/>
    <line x1="${CX - 8}" y1="60" x2="${CX + 8}" y2="60" stroke="#1E1C1A" stroke-width="1.6"/>
    <line x1="${CX - 7}" y1="52" x2="${CX + 7}" y2="52" stroke="#1E1C1A" stroke-width="1.6"/>
    <circle cx="${CX}" cy="36" r="6" fill="#4A5056"/>
    <line x1="${CX}" y1="30" x2="${CX}" y2="14" stroke="#1E1C1A" stroke-width="3.2" stroke-linecap="round"/>
    <!-- Iron lightning-grounding chains down to top eaves -->
    <path d="M ${CX - 7},48 Q ${CX - 72},94 ${CX - 146},130" fill="none" stroke="#2D3136" stroke-width="2.1" stroke-dasharray="5 3"/>
    <path d="M ${CX + 7},48 Q ${CX + 72},94 ${CX + 146},130" fill="none" stroke="#2D3136" stroke-width="2.1" stroke-dasharray="5 3"/>
    <path d="M ${CX - 5},54 Q ${CX - 48},98 ${CX - 98},131" fill="none" stroke="#2D3136" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.75"/>
    <path d="M ${CX + 5},54 Q ${CX + 48},98 ${CX + 98},131" fill="none" stroke="#2D3136" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.75"/>
  </g>
`;

const html = `<!doctype html><html><head><meta charset="utf-8"><style>
html, body { margin: 0; padding: 0; width: 1280px; height: 720px; overflow: hidden; background: #F7F1E1; }
</style></head><body>
<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
  <defs>
    <radialGradient id="parch" cx="50%" cy="48%" r="68%">
      <stop offset="0%" stop-color="#FAF6EA"/>
      <stop offset="100%" stop-color="#EFE6D0"/>
    </radialGradient>
  </defs>
  <rect width="1280" height="720" fill="url(#parch)"/>
  <!-- Subtle horizontal parchment engineering ground wash -->
  <rect x="0" y="664" width="1280" height="56" fill="#E8DEC7"/>
  ${svgLayers}
</svg>
</body></html>`;

(async () => {
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  const exe = findBrowser();
  const browser = await chromium.launch({ ...(exe ? { executablePath: exe } : {}), headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
    await page.setContent(html, { waitUntil: 'load' });
    await page.screenshot({ path: outPath, type: 'jpeg', quality: 95 });
    console.log('Rendered exact architectural cutaway master:', outPath);
  } finally {
    await browser.close();
  }
})();
