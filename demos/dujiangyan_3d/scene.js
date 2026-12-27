import * as THREE from 'three';

const { sin, cos, PI, min, max, pow, abs, exp, sqrt, atan2 } = Math;
const clamp = (x, a = 0, b = 1) => min(b, max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const easeIO = t => t < 0.5 ? 4 * t * t * t : 1 - pow(-2 * t + 2, 3) / 2;

function makeRng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Dujiangyan valley geometry: upstream z=-58 -> Yuzui z=-14..16 -> Feishayan z=16..26 -> Baopingkou z=26..37 -> plain z=58
const upCenter = z => -6.2 * pow(clamp((-14 - z) / 42), 1.45);
const outerCenter = z => -5.8 - 6.8 * smooth(-14, 46, z);
const innerCenter = z => 5.4 + 4.2 * smooth(-14, 24, z) + 0.6 * smooth(36, 52, z);

function terrainH(x, z) {
  const n1 = sin(x * 0.12 + z * 0.09) * cos(x * 0.08 - z * 0.14);
  const n2 = sin(x * 0.27 - z * 0.21) * 0.48 + cos(x * 0.41 + z * 0.33) * 0.24;
  const ridge = abs(n1) * 3.6 + n2 * 1.3;

  let dMin = 999;
  if (z < -13.5) {
    dMin = abs(x - upCenter(z)) - 9.5;
  } else {
    const cO = outerCenter(z), hwO = 5.4 + 1.2 * smooth(-14, 30, z);
    const cI = innerCenter(z), hwI = 4.5 - 1.85 * smooth(18, 29, z) + 3.4 * smooth(36, 48, z);
    dMin = min(abs(x - cO) - hwO, abs(x - cI) - hwI);
    if (z > 15 && z < 26.5 && x > cO + 3.0 && x < cI - 2.0) {
      return -0.3 + 0.55 * exp(-pow((x - lerp(0.8, 3.8, (z - 16) / 10)) / 1.4, 2));
    }
  }
  if (dMin < 0) return -1.8 + 0.22 * n2;

  let h = smooth(0, 7.2, dMin) * (3.8 + ridge);
  h += smooth(-16, -35, x) * (11.5 + ridge * 2.0);
  // Mount Yulei dramatic eastern shoulder overlooking Baopingkou
  const yulei = exp(-pow((x - 19.0) / 8.0, 2) - pow((z - 31.0) / 11.5, 2));
  h += yulei * (11.2 + ridge * 0.9) + smooth(15.5, 32, x) * (7.5 + ridge * 1.4) * (1 - smooth(38, 52, z));
  h += smooth(-34, -56, z) * (10.5 + ridge * 1.6) * smooth(6, 18, abs(x - upCenter(z)));
  // Lidui isolated carved rock hill (z=26..38, x=0.5..6.8)
  const lidui = exp(-pow((x - 3.6) / 2.5, 2) - pow((z - 31.6) / 5.0, 2));
  if (z > 25.5 && z < 39.0 && x > -0.5 && x < 7.2) {
    h = max(h, lidui * (6.8 + abs(n2) * 1.1) * smooth(0, 1.2, 6.9 - x));
  }
  if (z > 37 && x > 2) h *= 1 - 0.88 * smooth(37, 46, z);
  return h;
}

// Camera shots: [t0, t1, pos0, pos1, look0, look1, fov0, fov1]
const SHOTS = [
  // Shot 1: High dramatic aerial descending toward the splitting Fish-Mouth levee
  [0.0, 3.5, [22, 23.5, -39], [9.5, 10.5, -22.5], [0.5, 1.0, 4.0], [0.6, 1.1, 1.5], 45, 42],
  // Shot 2: Silky push-in across upstream flank keeping Yuzui, Inner & Outer channels uncrossed
  [3.5, 7.2, [-16.5, 10.6, -25.0], [-5.2, 8.6, -13.5], [0.5, 0.9, 3.0], [1.0, 0.9, 5.5], 43, 41],
  // Shot 3: Sweeping downstream over Feishayan spillway cleanly past Fulong Temple on Lidui & Baopingkou Gorge
  [7.2, 10.0, [-7.2, 10.6, 8.5], [1.8, 12.6, 13.0], [6.5, 2.8, 28.0], [7.8, 3.6, 31.5], 45, 47],
];

// Soft radial glow sprite texture for silt orbs
function makeGlowTex() {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d');
  const rad = g.createRadialGradient(32, 32, 2, 32, 32, 30);
  rad.addColorStop(0, 'rgba(255,255,255,1)');
  rad.addColorStop(0.35, 'rgba(255,235,180,0.85)');
  rad.addColorStop(1, 'rgba(255,180,60,0)');
  g.fillStyle = rad; g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}

window.initFilm = async (W, H) => {
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: true });
  renderer.setSize(W, H, false);
  renderer.setPixelRatio(1);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.24;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#081018');
  scene.fog = new THREE.FogExp2('#0b1822', 0.0092);

  const cam = new THREE.PerspectiveCamera(44, W / H, 0.3, 240);

  // Rich twilight museum lighting: jade-blue ambient + warm golden key + teal canyon rim
  scene.add(new THREE.HemisphereLight('#72b2c4', '#1a232b', 1.15));
  const sun = new THREE.DirectionalLight('#ffc482', 2.65);
  sun.position.set(36, 26, -24);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.left = -45; sun.shadow.camera.right = 45;
  sun.shadow.camera.top = 55; sun.shadow.camera.bottom = -55;
  sun.shadow.bias = -0.0005;
  scene.add(sun);

  const rim = new THREE.DirectionalLight('#54e4cc', 1.25);
  rim.position.set(-30, 14, 28);
  scene.add(rim);

  // Twilight gradient sky dome with warm golden horizon glow
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    uniforms: { uTop: { value: new THREE.Color('#060c14') }, uMid: { value: new THREE.Color('#132c3b') }, uHor: { value: new THREE.Color('#5a3d28') } },
    vertexShader: `varying vec3 vP; void main(){ vP=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `uniform vec3 uTop,uMid,uHor; varying vec3 vP; void main(){ float h=clamp(vP.y,0.,1.); vec3 c=mix(uHor,uMid,smoothstep(0.,.20,h)); c=mix(c,uTop,smoothstep(.16,.70,h)); gl_FragColor=vec4(c,1.); }`
  });
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(170, 32, 16), skyMat));

  // Procedural terrain mesh with subtle topographic bronze contour lines & fire-carved Baopingkou cliff glow
  const tGeo = new THREE.PlaneGeometry(112, 126, 170, 190);
  tGeo.rotateX(-PI / 2);
  const pos = tGeo.attributes.position, cols = new Float32Array(pos.count * 3);
  const cBed = new THREE.Color('#0a1d26'), cStone = new THREE.Color('#474f52'), cMoss = new THREE.Color('#234942'), cPeak = new THREE.Color('#635748'), cCut = new THREE.Color('#c28748'), cContour = new THREE.Color('#8e7a52');
  const tmpC = new THREE.Color();
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i), h = terrainH(x, z);
    pos.setY(i, h);
    if (h < 0.25) tmpC.copy(cBed);
    else if (h < 2.6) tmpC.copy(cStone).lerp(cMoss, smooth(0.4, 2.6, h));
    else tmpC.copy(cMoss).lerp(cPeak, smooth(3.0, 12.5, h));
    // Subtle museum relief-map contour lines every 1.6m above water
    if (h > 0.7 && abs(((h * 0.62) % 1) - 0.5) > 0.455) tmpC.lerp(cContour, 0.38);
    // Fire-and-water fractured Baopingkou sheer cliff faces in warm bronze-ochre
    if (z > 25 && z < 38 && (abs(x - 6.7) < 1.2 || abs(x - 12.7) < 1.4) && h > 0.5) tmpC.lerp(cCut, 0.78);
    cols[i * 3] = tmpC.r; cols[i * 3 + 1] = tmpC.g; cols[i * 3 + 2] = tmpC.b;
  }
  tGeo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
  tGeo.computeVertexNormals();
  const terrain = new THREE.Mesh(tGeo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0.08 }));
  terrain.receiveShadow = true; terrain.castShadow = true;
  scene.add(terrain);

  // Custom GLSL Min River shader
  const waterUniforms = { uTime: { value: 0 }, uSun: { value: new THREE.Vector3(0.6, 0.45, -0.5).normalize() } };
  const waterMat = new THREE.ShaderMaterial({
    transparent: true, uniforms: waterUniforms,
    vertexShader: `
      uniform float uTime; varying vec3 vW;
      void main(){
        vec3 p = position;
        p.y += sin(p.z * 0.45 - uTime * 4.0 + p.x * 0.25) * 0.07 + cos(p.x * 0.6 - uTime * 2.5) * 0.04;
        vec4 wp = modelMatrix * vec4(p, 1.); vW = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }`,
    fragmentShader: `
      uniform float uTime; uniform vec3 uSun; varying vec3 vW;
      float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
      void main(){
        vec2 uv = vec2(vW.x * 0.34, vW.z * 0.26 - uTime * 1.55);
        float n1 = noise(uv * 2.3), n2 = noise(uv * 5.6 + vec2(0.0, -uTime * 0.9));
        float streak = smoothstep(0.54, 0.86, n1 * 0.6 + n2 * 0.4);
        float innerMask = smoothstep(-2.0, 3.0, vW.x) * smoothstep(-15.0, -8.0, vW.z);
        vec3 col = mix(vec3(0.06, 0.22, 0.28), vec3(0.07, 0.36, 0.38), innerMask);
        float dNose = length((vW.xz - vec2(0.4, -13.8)) * vec2(0.85, 0.42));
        float dGorge = length((vW.xz - vec2(9.6, 31.0)) * vec2(0.58, 0.22));
        float dWeir = length((vW.xz - vec2(2.2, 20.8)) * vec2(0.62, 0.20));
        float foam = (exp(-dNose * 1.05) + exp(-dGorge * 1.25) * 0.72 + exp(-dWeir * 0.95) * 0.95) * (0.55 + 0.45 * n2);
        vec3 N = normalize(vec3((n1 - 0.5) * 0.26, 1.0, (n2 - 0.5) * 0.26));
        vec3 V = normalize(cameraPosition - vW);
        float fres = pow(1.0 - max(dot(N, V), 0.0), 2.8);
        float spec = pow(max(dot(reflect(-uSun, N), V), 0.0), 38.0);
        col += vec3(0.20, 0.60, 0.56) * streak * 0.30 + vec3(0.62, 0.92, 0.88) * foam * 0.65;
        col += vec3(0.20, 0.42, 0.48) * fres * 0.58 + vec3(1.0, 0.78, 0.48) * spec * 0.90;
        float fog = 1.0 - exp(-pow(length(cameraPosition - vW) * 0.0092, 2.0));
        col = mix(col, vec3(0.043, 0.094, 0.133), clamp(fog, 0.0, 1.0));
        gl_FragColor = vec4(col, 0.93);
      }`
  });
  scene.add(new THREE.Mesh(new THREE.PlaneGeometry(68, 124, 96, 140).rotateX(-PI / 2), waterMat));

  // Build YUZUI (Fish-Mouth Dividing Levee, z = -14.2 -> +16.0)
  const yuzuiGroup = new THREE.Group();
  const stoneMat = new THREE.MeshStandardMaterial({ color: '#7b7466', roughness: 0.74, metalness: 0.14 });
  const trimMat = new THREE.MeshStandardMaterial({ color: '#cfa55c', roughness: 0.38, metalness: 0.62 });
  const gabionMat = new THREE.MeshStandardMaterial({ color: '#a8834b', roughness: 0.82, metalness: 0.10 });
  const lanternMat = new THREE.MeshStandardMaterial({ color: '#ffd485', emissive: '#ff9d33', emissiveIntensity: 3.2, roughness: 0.25 });

  const makeTier = (yBase, height, wScale, z0, z1, mat) => {
    const sh = new THREE.Shape();
    sh.moveTo(0.4, z0);
    sh.bezierCurveTo(2.9 * wScale, z0 + 6, 3.6 * wScale, z0 + 17, 2.1 * wScale, z1);
    sh.lineTo(-1.1 * wScale, z1);
    sh.bezierCurveTo(-3.4 * wScale, z0 + 17, -2.5 * wScale, z0 + 6, 0.4, z0);
    const geo = new THREE.ExtrudeGeometry(sh, { depth: height, bevelEnabled: true, bevelThickness: 0.16, bevelSize: 0.14, bevelSegments: 2 });
    geo.rotateX(PI / 2);
    const m = new THREE.Mesh(geo, mat);
    m.position.y = yBase + height;
    m.castShadow = true; m.receiveShadow = true;
    return m;
  };
  yuzuiGroup.add(makeTier(-0.5, 1.35, 1.06, -14.3, 16.0, stoneMat));
  yuzuiGroup.add(makeTier(0.85, 0.92, 0.80, -13.0, 15.2, stoneMat));
  yuzuiGroup.add(makeTier(1.77, 0.30, 0.56, -11.4, 14.0, trimMat));

  // Bamboo gabion bolsters (Zhulong) lying TANGENT along the curved waterline (not sticking out!)
  const gCyl = new THREE.CylinderGeometry(0.28, 0.28, 2.4, 10);
  gCyl.rotateX(PI / 2);
  for (let k = 0; k < 7; k++) {
    const zPos = -12.6 + k * 2.3;
    const halfW = 0.72 + sqrt(k + 0.35) * 0.92;
    const slopeAng = 0.34 / sqrt(k + 0.7);
    for (const s of [-1, 1]) {
      const b = new THREE.Mesh(gCyl, gabionMat);
      b.position.set(0.4 + s * halfW, 0.28, zPos);
      b.rotation.y = s * slopeAng;
      b.castShadow = true;
      yuzuiGroup.add(b);
    }
  }
  // Stone ridge monument + glowing bronze beacons down the spine of Yuzui
  const postGeo = new THREE.CylinderGeometry(0.08, 0.12, 1.55, 8);
  const capGeo = new THREE.ConeGeometry(0.32, 0.26, 4);
  const orbGeo = new THREE.SphereGeometry(0.20, 12, 10);
  for (const lz of [-10.2, -3.4, 3.4, 10.2]) {
    const post = new THREE.Mesh(postGeo, trimMat); post.position.set(0.5, 2.75, lz); yuzuiGroup.add(post);
    const orb = new THREE.Mesh(orbGeo, lanternMat); orb.position.set(0.5, 3.55, lz); yuzuiGroup.add(orb);
    const cap = new THREE.Mesh(capGeo, trimMat); cap.position.set(0.5, 3.85, lz); cap.rotation.y = PI / 4; yuzuiGroup.add(cap);
  }
  const yuzuiLight = new THREE.PointLight('#ffaa44', 12, 28); yuzuiLight.position.set(0.5, 4.4, -9.5);
  yuzuiGroup.add(yuzuiLight);
  scene.add(yuzuiGroup);

  // Build FEISHAYAN (Flying Sand Spillway, z = 16 -> 26): curved low stone blocks + animated shader waterfall cascade
  for (let i = 0; i <= 11; i++) {
    const u = i / 11;
    const wx = lerp(0.7, 3.6, u), wz = lerp(16.0, 25.8, u);
    const blk = new THREE.Mesh(new THREE.BoxGeometry(1.55, 1.28, 0.92), stoneMat);
    blk.position.set(wx, 0.14, wz);
    blk.rotation.y = -0.29;
    blk.castShadow = true; blk.receiveShadow = true;
    scene.add(blk);
  }
  // Smooth curved overflowing water-sheet shader (organic translucent foaming cascade, never blocky!)
  const spillGeo = new THREE.PlaneGeometry(4.4, 9.6, 20, 24);
  spillGeo.rotateX(-PI / 2);
  const spPos = spillGeo.attributes.position;
  for (let i = 0; i < spPos.count; i++) {
    const lx = spPos.getX(i); // +2.2 (inner side) -> -2.2 (outer side)
    const u = clamp((lx + 2.2) / 4.4);
    spPos.setY(i, 0.08 + 0.78 * sin(u * PI * 0.72));
  }
  spillGeo.computeVertexNormals();
  const spillMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    uniforms: { uTime: waterUniforms.uTime },
    vertexShader: `varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `
      uniform float uTime; varying vec2 vUv;
      float hash(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
      float noise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
      void main(){
        float flow = noise(vec2(vUv.x * 7.0 + uTime * 3.8, vUv.y * 14.0));
        float streaks = smoothstep(0.32, 0.85, flow);
        float edge = smoothstep(0.0, 0.18, vUv.x) * smoothstep(1.0, 0.80, vUv.x) * smoothstep(0.0, 0.12, vUv.y) * smoothstep(1.0, 0.88, vUv.y);
        vec3 col = mix(vec3(0.24, 0.82, 0.78), vec3(0.86, 0.98, 0.96), streaks);
        gl_FragColor = vec4(col, edge * (0.35 + 0.55 * streaks));
      }`
  });
  const spillMesh = new THREE.Mesh(spillGeo, spillMat);
  spillMesh.position.set(1.6, 0.02, 20.9);
  spillMesh.rotation.y = -0.29;
  scene.add(spillMesh);

  // Build Fulong Temple (伏龙观) perched historically atop Lidui (离堆) overlooking Baopingkou Gorge
  const pav = new THREE.Group();
  const px0 = 3.6, pz0 = 31.6;
  pav.position.set(px0, terrainH(px0, pz0) - 0.45, pz0);
  pav.scale.setScalar(0.58);
  const redWood = new THREE.MeshStandardMaterial({ color: '#7a261c', roughness: 0.55 });
  const roofMat = new THREE.MeshStandardMaterial({ color: '#1b3d3e', roughness: 0.42, metalness: 0.45 });
  const plinth = new THREE.Mesh(new THREE.BoxGeometry(5.8, 3.6, 5.8), stoneMat); plinth.position.y = -0.3; pav.add(plinth);
  const deckTrim = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.25, 6.8), trimMat); deckTrim.position.y = 1.6; pav.add(deckTrim);
  for (const [cx, cz] of [[-2.1, -2.1], [2.1, -2.1], [-2.1, 2.1], [2.1, 2.1]]) {
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.20, 3.0, 8), redWood);
    col.position.set(cx, 3.1, cz); pav.add(col);
  }
  const core = new THREE.Mesh(new THREE.BoxGeometry(3.4, 2.6, 3.4), new THREE.MeshStandardMaterial({ color: '#ffc978', emissive: '#ff8e26', emissiveIntensity: 2.2 }));
  core.position.y = 3.0; pav.add(core);
  const r1 = new THREE.Mesh(new THREE.ConeGeometry(5.2, 1.55, 4), roofMat); r1.position.y = 5.1; r1.rotation.y = PI / 4; pav.add(r1);
  const r2 = new THREE.Mesh(new THREE.ConeGeometry(3.5, 1.45, 4), roofMat); r2.position.y = 6.55; r2.rotation.y = PI / 4; pav.add(r2);
  const spire = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.18, 1.1, 8), trimMat); spire.position.y = 7.7; pav.add(spire);
  const pavLight = new THREE.PointLight('#ffaa42', 26, 42); pavLight.position.set(0, 3.6, 0); pav.add(pavLight);
  scene.add(pav);

  // Glowing Chengdu Plain settlements beyond Baopingkou
  const rngCity = makeRng(2560);
  const cityPos = [];
  for (let i = 0; i < 160; i++) {
    const cx = 3 + rngCity() * 36, cz = 41 + rngCity() * 20;
    cityPos.push(cx, terrainH(cx, cz) + 0.45, cz);
  }
  const cityGeo = new THREE.BufferGeometry();
  cityGeo.setAttribute('position', new THREE.Float32BufferAttribute(cityPos, 3));
  const glowTex = makeGlowTex();
  scene.add(new THREE.Points(cityGeo, new THREE.PointsMaterial({ color: '#ffc670', map: glowTex, size: 1.35, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false })));

  // 1,200 Elongated 3D Glowing Water Streamlines (InstancedMesh ribbons aligned to exact river flow tangent!)
  const rng = makeRng(777);
  const N_FLOW = 1150, N_SILT = 550;
  const fBranch = new Uint8Array(N_FLOW), fPhase = new Float32Array(N_FLOW), fLat = new Float32Array(N_FLOW), fSpd = new Float32Array(N_FLOW);
  const flowGeo = new THREE.BoxGeometry(0.11, 0.05, 1.65);
  const flowMat = new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false });
  const flowMesh = new THREE.InstancedMesh(flowGeo, flowMat, N_FLOW);
  const cJade = new THREE.Color('#66ffea'), cAqua = new THREE.Color('#3bc5e8'), cSpill = new THREE.Color('#b6fff6');
  for (let i = 0; i < N_FLOW; i++) {
    fPhase[i] = rng(); fLat[i] = (rng() - 0.5) * 2.0; fSpd[i] = 0.18 + rng() * 0.05;
    const u = rng();
    fBranch[i] = u < 0.55 ? 0 : (u < 0.69 ? 2 : 1);
    flowMesh.setColorAt(i, fBranch[i] === 1 ? cJade : (fBranch[i] === 2 ? cSpill : cAqua));
  }
  flowMesh.instanceColor.needsUpdate = true;
  scene.add(flowMesh);

  // 550 Soft Glowing Amber-Gold Silt Orbs (80% swept into Outer Channel + Feishayan ejection)
  const sBranch = new Uint8Array(N_SILT), sPhase = new Float32Array(N_SILT), sLat = new Float32Array(N_SILT), sSpd = new Float32Array(N_SILT);
  const sPos = new Float32Array(N_SILT * 3);
  for (let i = 0; i < N_SILT; i++) {
    sPhase[i] = rng(); sLat[i] = (rng() - 0.5) * 2.0; sSpd[i] = 0.14 + rng() * 0.04;
    const u = rng();
    sBranch[i] = u < 0.78 ? 0 : (u < 0.94 ? 2 : 1);
  }
  const sGeo = new THREE.BufferGeometry();
  sGeo.setAttribute('position', new THREE.BufferAttribute(sPos, 3));
  scene.add(new THREE.Points(sGeo, new THREE.PointsMaterial({ color: '#ffbb42', map: glowTex, size: 1.05, transparent: true, opacity: 0.92, blending: THREE.AdditiveBlending, depthWrite: false })));

  function samplePath(z, lat, br) {
    let x = 0, y = 0.22;
    if (z < -14) {
      const splitBias = smooth(-26, -14, z) * (br === 0 ? -4.2 : 4.2);
      x = upCenter(z) + lat * 6.5 * (1 - 0.45 * smooth(-26, -14, z)) + splitBias;
    } else if (br === 0) {
      x = outerCenter(z) + lat * 3.8;
    } else if (br === 1) {
      const w = z > 24 && z < 38 ? 1.8 : 3.2;
      x = innerCenter(z) + lat * w;
    } else {
      const jump = smooth(16.5, 25.5, z);
      x = lerp(innerCenter(z) + lat * 2.1, outerCenter(z) + lat * 3.1, jump);
      y += 0.72 * sin(jump * PI);
    }
    return [x, y];
  }

  const dummy = new THREE.Object3D();
  function updateFlow(t) {
    for (let i = 0; i < N_FLOW; i++) {
      const s = (fPhase[i] + t * fSpd[i]) % 1.0;
      const z = lerp(-52, 52, s);
      const [x, y] = samplePath(z, fLat[i], fBranch[i]);
      const [x2, y2] = samplePath(z + 0.8, fLat[i], fBranch[i]);
      dummy.position.set(x, y + 0.08 * sin(z * 0.4 - t * 5 + i), z);
      dummy.rotation.set(0, atan2(x2 - x, 0.8), 0);
      dummy.updateMatrix();
      flowMesh.setMatrixAt(i, dummy.matrix);
    }
    flowMesh.instanceMatrix.needsUpdate = true;

    for (let i = 0; i < N_SILT; i++) {
      const s = (sPhase[i] + t * sSpd[i]) % 1.0;
      const z = lerp(-52, 52, s);
      const [x, y] = samplePath(z, sLat[i], sBranch[i]);
      sPos[i * 3] = x; sPos[i * 3 + 1] = y + 0.10; sPos[i * 3 + 2] = z;
    }
    sGeo.attributes.position.needsUpdate = true;
  }

  // Pixel-sharp 1:1 2D HUD Overlay
  const hudCanvas = document.createElement('canvas'); hudCanvas.width = W; hudCanvas.height = H;
  const ctx = hudCanvas.getContext('2d');
  const hudTex = new THREE.CanvasTexture(hudCanvas);
  hudTex.minFilter = THREE.LinearFilter; hudTex.magFilter = THREE.LinearFilter; hudTex.generateMipmaps = false;
  const hudScene = new THREE.Scene(), hudCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const hudQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.MeshBasicMaterial({ map: hudTex, transparent: true, depthTest: false }));
  hudQuad.frustumCulled = false;
  hudScene.add(hudQuad);

  const S = W / 1280, proj = new THREE.Vector3();

  // Fixed-slot screen card anchored with a clean leader line to exact 3D world point (guarantees ZERO collisions!)
  function drawPinnedCallout(worldPos, boxX, boxY, label, sub, color, alpha) {
    if (alpha <= 0.01) return;
    proj.set(worldPos[0], worldPos[1], worldPos[2]).project(cam);
    if (proj.z > 1) return;
    const sx = (proj.x * 0.5 + 0.5) * W, sy = (-proj.y * 0.5 + 0.5) * H;
    const bx = boxX * S, by = boxY * S, bw = 278 * S, bh = 52 * S;
    const attachX = sx < bx ? bx : (sx > bx + bw ? bx + bw : bx + bw * 0.5);
    const attachY = by + bh * 0.5;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.strokeStyle = color; ctx.lineWidth = 2 * S;
    ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(attachX, attachY); ctx.stroke();
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(sx, sy, 4.5 * S, 0, PI * 2); ctx.fill();
    ctx.strokeStyle = 'rgba(255,255,255,0.9)'; ctx.lineWidth = 1.6 * S;
    ctx.beginPath(); ctx.arc(sx, sy, 8.5 * S, 0, PI * 2); ctx.stroke();
    ctx.fillStyle = 'rgba(7, 15, 21, 0.84)'; ctx.fillRect(bx, by, bw, bh);
    ctx.fillStyle = color; ctx.fillRect(bx, by, 4 * S, bh);
    ctx.strokeStyle = 'rgba(214,168,86,0.38)'; ctx.lineWidth = 1 * S; ctx.strokeRect(bx, by, bw, bh);
    ctx.fillStyle = '#f5f0e6'; ctx.font = `700 ${15 * S}px "Segoe UI", Arial, sans-serif`;
    ctx.fillText(label, bx + 13 * S, by + 22 * S);
    ctx.fillStyle = color; ctx.font = `600 ${12 * S}px "Segoe UI", Arial, sans-serif`;
    ctx.fillText(sub, bx + 13 * S, by + 41 * S);
    ctx.restore();
  }

  function drawHud(t) {
    ctx.clearRect(0, 0, W, H);
    const vig = ctx.createRadialGradient(W * 0.5, H * 0.5, W * 0.30, W * 0.5, H * 0.5, W * 0.74);
    vig.addColorStop(0, 'rgba(0,0,0,0)'); vig.addColorStop(1, 'rgba(3,7,11,0.46)');
    ctx.fillStyle = vig; ctx.fillRect(0, 0, W, H);

    // 1. FRAME 1 HERO TITLE CARD (full brightness at t = 0.0s!)
    const heroA = 1.0 - smooth(1.9, 2.75, t);
    if (heroA > 0.01) {
      ctx.save(); ctx.globalAlpha = heroA;
      const bg = ctx.createRadialGradient(W * 0.5, H * 0.47, 10 * S, W * 0.5, H * 0.47, 440 * S);
      bg.addColorStop(0, 'rgba(5,10,15,0.82)'); bg.addColorStop(1, 'rgba(5,10,15,0.0)');
      ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

      const pillW = 432 * S, pillH = 34 * S, px = (W - pillW) / 2, py = 212 * S;
      ctx.fillStyle = 'rgba(13, 29, 36, 0.90)';
      ctx.beginPath(); ctx.roundRect(px, py, pillW, pillH, 17 * S); ctx.fill();
      ctx.strokeStyle = 'rgba(79, 212, 184, 0.80)'; ctx.lineWidth = 1.5 * S; ctx.stroke();
      ctx.fillStyle = '#5ee8cd'; ctx.font = `700 ${14 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.textAlign = 'center';
      ctx.fillText('BRONZE & JADE   ·   ANCIENT ENGINEERING   ·   256 BC', W / 2, py + 22 * S);

      ctx.shadowColor = 'rgba(235, 175, 76, 0.68)'; ctx.shadowBlur = 24 * S;
      ctx.fillStyle = '#f5d28c'; ctx.font = `900 ${86 * S}px Georgia, "Times New Roman", serif`;
      ctx.fillText('DUJIANGYAN', W / 2, 346 * S);

      ctx.shadowColor = 'rgba(79, 212, 184, 0.55)'; ctx.shadowBlur = 16 * S;
      ctx.fillStyle = '#5ee8cd'; ctx.font = `800 ${34 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.fillText('THE DAMLESS RIVER ENGINE', W / 2, 404 * S);
      ctx.shadowBlur = 0;

      ctx.strokeStyle = 'rgba(214, 168, 86, 0.78)'; ctx.lineWidth = 2 * S;
      ctx.beginPath(); ctx.moveTo(W / 2 - 220 * S, 430 * S); ctx.lineTo(W / 2 + 220 * S, 430 * S); ctx.stroke();
      ctx.fillStyle = '#eae5d9'; ctx.font = `600 ${19 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.fillText('2,280 Years Active   ·   Zero Dams   ·   Still Feeding 10 Million People', W / 2, 466 * S);
      ctx.textAlign = 'left';
      ctx.restore();
    }

    // 2. Top-Left Chapter Cue
    const barA = smooth(2.5, 3.1, t) * (1.0 - smooth(9.1, 9.75, t));
    if (barA > 0.01) {
      const ch = t < 7.2 ? ['01 / YUZUI LEVEE', '40:60 SELF-REGULATING SPLIT'] : ['02 / FEISHAYAN & BAOPINGKOU', 'AUTOMATIC SILT EJECTION & GORGE'];
      ctx.save(); ctx.globalAlpha = barA;
      ctx.fillStyle = 'rgba(7, 15, 21, 0.80)'; ctx.fillRect(28 * S, 24 * S, 368 * S, 54 * S);
      ctx.fillStyle = '#d6a856'; ctx.fillRect(28 * S, 24 * S, 4 * S, 54 * S);
      ctx.fillStyle = '#d6a856'; ctx.font = `700 ${13 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.fillText(`BRONZE & JADE   ·   ${ch[0]}`, 42 * S, 46 * S);
      ctx.fillStyle = '#f5f0e6'; ctx.font = `700 ${16 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.fillText(ch[1], 42 * S, 68 * S);
      ctx.restore();
    }

    // 3. Shot 2: Collision-free fixed-slot pinned callouts + live hydraulic split gauge
    const s2A = smooth(3.65, 4.15, t) * (1.0 - smooth(6.75, 7.15, t));
    if (s2A > 0.01) {
      drawPinnedCallout([0.4, 2.2, -12.6], 36, 130, 'YUZUI · FISH-MOUTH', 'SPLITS MIN RIVER BY BEND PHYSICS', '#f0be67', s2A);
      drawPinnedCallout([6.4, 0.8, 3.5], 966, 98, 'INNER CHANNEL (IRRIGATION)', 'DEEP BED · 60% DRY / 40% FLOOD', '#5ee8cd', s2A);
      drawPinnedCallout([-7.2, 0.8, -1.5], 36, 548, 'OUTER CHANNEL (FLOOD)', 'WIDE BED · 60% FLOOD + 80% SILT', '#ffaa44', s2A);

      ctx.save(); ctx.globalAlpha = s2A;
      const gx = W - 362 * S, gy = H - 104 * S, gw = 334 * S, gh = 78 * S;
      ctx.fillStyle = 'rgba(7, 15, 21, 0.86)'; ctx.fillRect(gx, gy, gw, gh);
      ctx.strokeStyle = 'rgba(79,212,184,0.50)'; ctx.lineWidth = 1.2 * S; ctx.strokeRect(gx, gy, gw, gh);
      const flood = smooth(4.5, 6.2, t);
      const innerPct = Math.round(lerp(60, 40, flood)), outerPct = 100 - innerPct;
      ctx.fillStyle = '#f5f0e6'; ctx.font = `700 ${13 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.fillText(flood < 0.5 ? 'SEASON MODE: DRY SEASON' : 'SEASON MODE: SUMMER FLOOD', gx + 14 * S, gy + 24 * S);
      const bx = gx + 14 * S, by = gy + 36 * S, bw = gw - 28 * S, bh = 14 * S;
      ctx.fillStyle = '#4fd4b8'; ctx.fillRect(bx, by, bw * (innerPct / 100), bh);
      ctx.fillStyle = '#e89d3c'; ctx.fillRect(bx + bw * (innerPct / 100), by, bw * (outerPct / 100), bh);
      ctx.fillStyle = '#5ee8cd'; ctx.font = `700 ${12 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.fillText(`INNER ${innerPct}%`, bx, gy + 66 * S);
      ctx.fillStyle = '#ffbe66'; ctx.textAlign = 'right';
      ctx.fillText(`OUTER ${outerPct}% (+80% SILT)`, bx + bw, gy + 66 * S);
      ctx.textAlign = 'left';
      ctx.restore();
    }

    // 4. Shot 3: Spillway, Baopingkou Gorge & Mount Yulei Pavilion callouts + End Signature
    const s3A = smooth(7.35, 7.8, t) * (1.0 - smooth(8.9, 9.25, t));
    if (s3A > 0.01) {
      drawPinnedCallout([1.8, 0.8, 20.8], 36, 488, 'FEISHAYAN SPILLWAY', 'OVERFLOW DISCHARGES EXCESS FLOOD', '#5ee8cd', s3A);
      drawPinnedCallout([9.6, 2.2, 31.0], 966, 130, 'BAOPINGKOU GORGE', '20M FIRE-CARVED FLOW REGULATOR', '#f0be67', s3A);
    }

    const endA = smooth(8.95, 9.45, t);
    if (endA > 0.01) {
      ctx.save(); ctx.globalAlpha = endA;
      ctx.fillStyle = 'rgba(5, 11, 16, 0.78)'; ctx.fillRect(0, H - 152 * S, W, 152 * S);
      ctx.strokeStyle = 'rgba(214, 168, 86, 0.78)'; ctx.lineWidth = 2 * S;
      ctx.beginPath(); ctx.moveTo(0, H - 152 * S); ctx.lineTo(W, H - 152 * S); ctx.stroke();
      ctx.textAlign = 'center';
      ctx.fillStyle = '#f5d28c'; ctx.font = `900 ${46 * S}px Georgia, "Times New Roman", serif`;
      ctx.fillText('BRONZE & JADE', W / 2, H - 82 * S);
      ctx.fillStyle = '#5ee8cd'; ctx.font = `700 ${17 * S}px "Segoe UI", Arial, sans-serif`;
      ctx.fillText('ANCIENT CHINESE ENGINEERING  ·  PURE CODE 3D PROTOTYPE  (nano-code2video)', W / 2, H - 42 * S);
      ctx.textAlign = 'left';
      ctx.restore();
    }

    ctx.fillStyle = 'rgba(255,255,255,0.14)'; ctx.fillRect(0, H - 4 * S, W, 4 * S);
    ctx.fillStyle = '#d6a856'; ctx.fillRect(0, H - 4 * S, W * clamp(t / 10.0), 4 * S);
    hudTex.needsUpdate = true;
  }

  function setCamera(t) {
    const sh = SHOTS.find(s => t >= s[0] && t < s[1]) || SHOTS[SHOTS.length - 1];
    const u = easeIO(clamp((t - sh[0]) / (sh[1] - sh[0])));
    cam.position.set(lerp(sh[2][0], sh[3][0], u), lerp(sh[2][1], sh[3][1], u), lerp(sh[2][2], sh[3][2], u));
    cam.lookAt(lerp(sh[4][0], sh[5][0], u), lerp(sh[4][1], sh[5][1], u), lerp(sh[4][2], sh[5][2], u));
    cam.fov = lerp(sh[6], sh[7], u);
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld();
  }

  renderer.autoClear = false;
  return {
    gl: renderer.getContext(),
    draw(t) {
      waterUniforms.uTime.value = t;
      setCamera(t);
      updateFlow(t);
      drawHud(t);
      renderer.clear();
      renderer.render(scene, cam);
      renderer.clearDepth();
      renderer.render(hudScene, hudCam);
    }
  };
};
