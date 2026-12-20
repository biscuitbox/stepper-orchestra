// Stepper Orchestra 시제품 3D 모델 (three.js)
// 단위: mm. 좌표: x = 오른쪽, y = 위, z = 앞쪽(관객 방향)
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

// ---------------------------------------------------------------------
// 설계 치수
// ---------------------------------------------------------------------
const P = 30;                 // 3030 프로파일
const TILT = THREE.MathUtils.degToRad(25);
const Y0 = 130;               // 울림통 앞쪽 아래 모서리 높이
const FEET = 15;              // 고무발 높이 (Ø20 x 15, M6 볼트형)
const CAB_W = 500, CAB_D = 360; // 울림통 바깥 크기 (판재 포함)
const GAP = 60;               // 두 울림통 사이
const T = 12;                 // 벽판·바닥판 합판 두께 (프레임 바깥에 볼트 고정)
const FW = CAB_W - 2 * T, FD = CAB_D - 2 * T;  // 프레임 바깥 크기 476 x 336

// Hf = 프레임 높이, hole/motors = 상판 좌표 (왼쪽 끝에서 가로, 앞 끝에서 깊이) — docs/build 도면과 같은 값
const CABINETS = [
  {
    key: 'bass', x0: 0, Hf: 180, topT: 4, holeD: 65, hole: [390, 180],
    topColor: 0xe2c08e,
    motors: [[150, 110], [320, 110], [180, 250], [350, 250]],
  },
  {
    key: 'melody', x0: CAB_W + GAP, Hf: 60, topT: 3, holeD: 80, hole: [110, 180],
    topColor: 0xf1dcae,
    motors: [[350, 110], [180, 110], [320, 250], [150, 250]],
  },
];

// ---------------------------------------------------------------------
// 렌더러 / 장면
// ---------------------------------------------------------------------
const params = new URLSearchParams(location.search);
const SHOT = params.has('shot');
const app = document.getElementById('app');
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
app.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xdedbd5);
scene.fog = new THREE.Fog(0xdedbd5, 2600, 5200);

const camera = new THREE.PerspectiveCamera(28, 1, 10, 20000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = !SHOT;

scene.add(new THREE.HemisphereLight(0xffffff, 0xb9b2a6, 1.4));
const sun = new THREE.DirectionalLight(0xffffff, 2.2);
sun.position.set(-900, 1800, 1200);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
Object.assign(sun.shadow.camera, { left: -1100, right: 1100, top: 1100, bottom: -1100, near: 100, far: 5000 });
sun.shadow.bias = -0.0004;
sun.target.position.set(530, 0, -170);
scene.add(sun, sun.target);
const fill = new THREE.DirectionalLight(0xfff4e6, 0.6);
fill.position.set(1600, 600, -900);
scene.add(fill);

const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(8000, 8000),
  new THREE.MeshStandardMaterial({ color: 0xe9e5de, roughness: 1 })
);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// ---------------------------------------------------------------------
// 재질
// ---------------------------------------------------------------------
const M = {
  alu: new THREE.MeshStandardMaterial({ color: 0xc8cdd3, metalness: 0.55, roughness: 0.38 }),
  slot: new THREE.MeshStandardMaterial({ color: 0x6d737b, metalness: 0.4, roughness: 0.6 }),
  side: new THREE.MeshStandardMaterial({ color: 0xa97b4f, roughness: 0.75 }),
  motor: new THREE.MeshStandardMaterial({ color: 0x24262a, metalness: 0.35, roughness: 0.45 }),
  cap: new THREE.MeshStandardMaterial({ color: 0xa3a8ae, metalness: 0.7, roughness: 0.3 }),
  shaft: new THREE.MeshStandardMaterial({ color: 0xe0e3e6, metalness: 0.9, roughness: 0.2 }),
  bracket: new THREE.MeshStandardMaterial({ color: 0x3b4047, metalness: 0.5, roughness: 0.4 }),
  angle: new THREE.MeshStandardMaterial({ color: 0x8d949c, metalness: 0.6, roughness: 0.35 }),
  rubber: new THREE.MeshStandardMaterial({ color: 0x151515, roughness: 0.9 }),
  bolt: new THREE.MeshStandardMaterial({ color: 0x55595f, metalness: 0.7, roughness: 0.3 }),
  dark: new THREE.MeshBasicMaterial({ color: 0x140e09 }),
  conn: new THREE.MeshStandardMaterial({ color: 0xf2f2ee, roughness: 0.6 }),
  shelf: new THREE.MeshStandardMaterial({ color: 0x2f3237, roughness: 0.7 }),
  psu: new THREE.MeshStandardMaterial({ color: 0xb4b9bf, metalness: 0.6, roughness: 0.35 }),
  mega: new THREE.MeshStandardMaterial({ color: 0x1d5fa6, roughness: 0.6 }),
  pcb: new THREE.MeshStandardMaterial({ color: 0x1f6b45, roughness: 0.6 }),
  drv: new THREE.MeshStandardMaterial({ color: 0x7a2fb0, roughness: 0.6 }),
  sink: new THREE.MeshStandardMaterial({ color: 0xd8dbde, metalness: 0.8, roughness: 0.3 }),
  header: new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.6 }),
  wire: new THREE.MeshStandardMaterial({ color: 0x1b1b1b, roughness: 0.7 }),
};

// ---------------------------------------------------------------------
// 도우미
// ---------------------------------------------------------------------
function mesh(geo, mat, x, y, z, parent) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  parent.add(m);
  return m;
}
// 중심 좌표 기준 상자
function box(w, h, d, mat, x, y, z, parent) {
  return mesh(new THREE.BoxGeometry(w, h, d), mat, x, y, z, parent);
}
function rbox(w, h, d, r, mat, x, y, z, parent) {
  return mesh(new RoundedBoxGeometry(w, h, d, 2, r), mat, x, y, z, parent);
}
function cyl(r, h, mat, x, y, z, parent, axis = 'y', seg = 32) {
  const m = mesh(new THREE.CylinderGeometry(r, r, h, seg), mat, x, y, z, parent);
  if (axis === 'x') m.rotation.z = Math.PI / 2;
  if (axis === 'z') m.rotation.x = Math.PI / 2;
  return m;
}
// 3030 프로파일: axis 방향으로 길이 len, 중심 (x,y,z). 네 면에 홈 표시
function profile(len, axis, x, y, z, parent) {
  const g = new THREE.Group();
  g.position.set(x, y, z);
  parent.add(g);
  const dims = { x: [len, P, P], y: [P, len, P], z: [P, P, len] }[axis];
  box(...dims, M.alu, 0, 0, 0, g);
  const s = 8, e = 0.6, L = len - 4;
  if (axis === 'x') {
    box(L, s, e, M.slot, 0, 0, P / 2, g); box(L, s, e, M.slot, 0, 0, -P / 2, g);
    box(L, e, s, M.slot, 0, P / 2, 0, g); box(L, e, s, M.slot, 0, -P / 2, 0, g);
  } else if (axis === 'y') {
    box(s, L, e, M.slot, 0, 0, P / 2, g); box(s, L, e, M.slot, 0, 0, -P / 2, g);
    box(e, L, s, M.slot, P / 2, 0, 0, g); box(e, L, s, M.slot, -P / 2, 0, 0, g);
  } else {
    box(s, e, L, M.slot, 0, P / 2, 0, g); box(s, e, L, M.slot, 0, -P / 2, 0, g);
    box(e, s, L, M.slot, P / 2, 0, 0, g); box(e, s, L, M.slot, -P / 2, 0, 0, g);
  }
  return g;
}
const anchors = {};
function anchor(name, x, y, z, parent) {
  const o = new THREE.Object3D();
  o.position.set(x, y, z);
  parent.add(o);
  anchors[name] = o;
}

// ---------------------------------------------------------------------
// 모터 유닛: 3030 브리지 120mm + L브래킷 + NEMA17 (축은 상판과 평행, 브리지와 직각)
// 브리지는 상판 안쪽에서 올린 M6 볼트 2개로 고정 (상판 안쪽에 3 mm 브리지 받침판)
// (cx, cd) = 상판 위 위치 (가로, 앞에서부터 깊이), top = 상판 윗면 높이
// ---------------------------------------------------------------------
function motorUnit(parent, cx, cd, top, tag) {
  const z = -cd;
  const BL = 120;
  profile(BL, 'x', cx, top + P / 2, z, parent);   // 상판 아래에서 M6 볼트 2개(±50 mm)로 고정
  const baseTop = top + P + 4;
  // NEMA17 L브래킷
  box(50, 4, 44, M.bracket, cx, top + P + 2, z, parent);
  box(50, 52, 4, M.bracket, cx, baseTop + 26, z + 24, parent);
  // 모터 몸체 (42 x 42 x 40)
  const my = baseTop + 25;
  rbox(42, 42, 26, 3, M.motor, cx, my, z, parent);
  rbox(42, 42, 7, 3, M.cap, cx, my, z + 16.5, parent);
  rbox(42, 42, 7, 3, M.cap, cx, my, z - 16.5, parent);
  cyl(11, 2, M.cap, cx, my, z + 27, parent, 'z');
  cyl(2.5, 24, M.shaft, cx, my, z + 38, parent, 'z', 16);
  box(16, 7, 9, M.conn, cx, my + 24, z - 14, parent);
  anchor(`${tag}`, cx, my + 21, z, parent);
}

// ---------------------------------------------------------------------
// 울림통: 3030 프레임(476 x 336) + 12 mm 합판 벽판·바닥판을 프레임 바깥에 볼트 고정
//         + 상판(프레임 위에 볼트 고정). 로컬 원점 = 바닥판 아래 앞-왼쪽 모서리, 깊이는 -z
// ---------------------------------------------------------------------
function cabinet(spec) {
  const { Hf, topT, holeD, hole, motors, key } = spec;
  const W = CAB_W, D = CAB_D;
  const H = T + Hf;            // 상판 아랫면 높이
  const g = new THREE.Group();

  // 프레임 (위·아래 링 + 기둥)
  for (const y of [T + P / 2, T + Hf - P / 2]) {
    profile(FW, 'x', W / 2, y, -T - P / 2, g);
    profile(FW, 'x', W / 2, y, -D + T + P / 2, g);
    profile(FD - 2 * P, 'z', T + P / 2, y, -D / 2, g);
    profile(FD - 2 * P, 'z', W - T - P / 2, y, -D / 2, g);
  }
  if (Hf > 2 * P) {
    for (const [x, z] of [[T + P / 2, -T - P / 2], [W - T - P / 2, -T - P / 2], [T + P / 2, -D + T + P / 2], [W - T - P / 2, -D + T + P / 2]])
      profile(Hf - 2 * P, 'y', x, T + Hf / 2, z, g);
  }

  // 바닥판 + 벽판 (앞·뒤판이 옆판 끝을 덮음)
  box(W, T, D, M.side, W / 2, T / 2, -D / 2, g);
  box(W, Hf, T, M.side, W / 2, T + Hf / 2, -T / 2, g);
  box(W, Hf, T, M.side, W / 2, T + Hf / 2, -D + T / 2, g);
  box(T, Hf, FD, M.side, T / 2, T + Hf / 2, -D / 2, g);
  box(T, Hf, FD, M.side, W - T / 2, T + Hf / 2, -D / 2, g);
  // 벽판 볼트 머리 (앞판)
  for (let i = 0; i < 7; i++) {
    const x = 27 + (i * 446) / 6;
    for (const y of Hf > 2 * P ? [T + 15, T + Hf - 15] : [T + 15, T + 45]) cyl(3.6, 2, M.bolt, x, y, 1, g, 'z', 16);
  }

  // 고무발 Ø20 x 15 (M6 볼트형, 바닥판 관통) — 거치대 가로대 위에 놓임
  for (const x of [60, W - 60]) for (const d of [50, 320]) cyl(10, PAD, M.rubber, x, -PAD / 2, -d, g);
  // 걸림 브래킷: L앵글 40 x 40 x 20, 세운 면이 앞 가로대 뒷면에 걸림 (앞면 d = 59, 고무 테이프 2 mm)
  for (const x of [110, W - 110]) {
    box(20, 3, 40, M.angle, x, -1.5, -59 - 20, g);
    box(20, 40, 3, M.angle, x, -20, -59 - 1.5, g);
  }
  anchor(`${key}-pad`, 110, -20, -59, g);

  // 상판 + 사운드홀
  const shape = new THREE.Shape();
  shape.moveTo(0, 0); shape.lineTo(W, 0); shape.lineTo(W, D); shape.lineTo(0, D); shape.lineTo(0, 0);
  const h = new THREE.Path();
  h.absarc(hole[0], hole[1], holeD / 2, 0, Math.PI * 2, true);
  shape.holes.push(h);
  const topGeo = new THREE.ExtrudeGeometry(shape, { depth: topT, bevelEnabled: false, curveSegments: 64 });
  topGeo.rotateX(-Math.PI / 2);
  const topMat = new THREE.MeshStandardMaterial({ color: spec.topColor, roughness: 0.62 });
  mesh(topGeo, topMat, 0, H, 0, g);
  // 사운드홀 안쪽 어둠 + 테두리 장식
  const inner = new THREE.Mesh(new THREE.CircleGeometry(holeD / 2 + 8, 48), M.dark);
  inner.rotation.x = -Math.PI / 2;
  inner.position.set(hole[0], H - Math.min(25, Hf - 5), -hole[1]);
  g.add(inner);
  const ring = new THREE.Mesh(new THREE.RingGeometry(holeD / 2 + 2, holeD / 2 + 9, 64),
    new THREE.MeshStandardMaterial({ color: 0x5a3b22, roughness: 0.5 }));
  ring.rotation.x = -Math.PI / 2;
  ring.position.set(hole[0], H + topT + 0.3, -hole[1]);
  g.add(ring);

  // 상판 고정 볼트 (프레임 윗면 홈 = 바깥 끝에서 27 mm, 64 mm 간격 24개)
  const top = H + topT;
  const nx = 8, nz = 6;
  for (let i = 0; i < nx; i++) {
    const x = 27 + (i * (W - 54)) / (nx - 1);
    cyl(3.6, 2.5, M.bolt, x, top + 1.25, -27, g, 'y', 16);
    cyl(3.6, 2.5, M.bolt, x, top + 1.25, -D + 27, g, 'y', 16);
  }
  for (let i = 1; i < nz - 1; i++) {
    const z = -27 - (i * (D - 54)) / (nz - 1);
    cyl(3.6, 2.5, M.bolt, 27, top + 1.25, z, g, 'y', 16);
    cyl(3.6, 2.5, M.bolt, W - 27, top + 1.25, z, g, 'y', 16);
  }

  motors.forEach(([cx, cd], i) => motorUnit(g, cx, cd, top, `${key}-m${i}`));

  anchor(`${key}-hole`, hole[0] + holeD / 2 * 0.7, top, -hole[1] + holeD / 2 * 0.7, g);
  anchor(`${key}-top`, W * 0.5, top, -D * 0.55, g);
  anchor(`${key}-front`, W * 0.5, H * 0.5, 0, g);
  anchor(`${key}-frame`, W, T + Hf * 0.5, -40, g);
  anchor(`${key}-side`, W, H * 0.5, -D * 0.5, g);

  g.position.set(spec.x0, Y0, 0);
  g.rotation.x = TILT;
  scene.add(g);
  return g;
}

// ---------------------------------------------------------------------
// 거치대 (3030)
// ---------------------------------------------------------------------
const stand = new THREE.Group();
scene.add(stand);
const XL = -45, XM = CAB_W + GAP / 2, XR = 2 * CAB_W + GAP + 45;   // 기둥 x
const XMIN = XL - P / 2, XMAX = XR + P / 2;
const ZF = -45, ZR = -290;                                       // 앞/뒤 가로대 z
const bottomAt = (z) => Y0 - z * Math.tan(TILT);                  // 울림통 바닥 높이
const PAD = 15;               // 울림통 바닥 고무발 높이 (가로대 모서리와 간격 확보)
const yFront = bottomAt(ZF) - PAD - P / 2;
const yRear = bottomAt(ZR) - PAD - P / 2;
const floorY = FEET + P / 2;

for (const x of [XL, XM, XR]) {
  profile(340, 'z', x, floorY, -150, stand);                       // 바닥 레일 (뒤 가로대에 맞닿음)
  const fLen = yFront - P / 2 - (floorY + P / 2);
  profile(fLen, 'y', x, floorY + P / 2 + fLen / 2, ZF, stand);     // 앞 기둥
  const rLen = yRear - P / 2 - (floorY + P / 2);
  profile(rLen, 'y', x, floorY + P / 2 + rLen / 2, ZR, stand);     // 뒤 기둥
  for (const z of [5, -335]) cyl(10, FEET, M.rubber, x, FEET / 2, z, stand);
}
profile(XMAX - XMIN, 'x', (XMIN + XMAX) / 2, yFront, ZF, stand);  // 앞 가로대
profile(XMAX - XMIN, 'x', (XMIN + XMAX) / 2, yRear, ZR, stand);   // 뒤 가로대
profile(XMAX - XMIN, 'x', (XMIN + XMAX) / 2, floorY, -335, stand); // 바닥 뒤 가로대

anchor('stand', XL, yFront, ZF + P / 2, stand);

// ---------------------------------------------------------------------
// 전자부 선반 (울림통 아래, 바닥 레일 위)
// ---------------------------------------------------------------------
const shelfY = floorY + P / 2;
box(XMAX - XMIN - 40, 12, 180, M.shelf, (XMIN + XMAX) / 2, shelfY + 6, -168, stand);   // 12 mm 합판 1140 x 180
const sTop = shelfY + 12;
// 24V 5A 전원
box(215, 50, 115, M.psu, 800, sTop + 25, -168, stand);
for (let i = 0; i < 9; i++) box(150, 0.8, 4, M.header, 790, sTop + 50.5, -205 + i * 9, stand);
box(30, 12, 115, M.header, 905, sTop + 8, -168, stand);
anchor('psu', 800, sTop + 50, -150, stand);
// Arduino Mega
box(101, 2, 53, M.mega, 95, sTop + 9, -168, stand);
box(90, 8, 3, M.header, 95, sTop + 14, -145, stand);
box(90, 8, 3, M.header, 95, sTop + 14, -191, stand);
box(16, 11, 12, M.psu, 47, sTop + 15, -150, stand);
anchor('mega', 95, sTop + 18, -168, stand);
// 드라이버 보드 (8개)
box(240, 2, 95, M.pcb, 320, sTop + 9, -168, stand);
for (let i = 0; i < 8; i++) {
  const x = 230 + (i % 4) * 58, z = i < 4 ? -145 : -191;
  box(15, 2, 20, M.drv, x, sTop + 14, z, stand);
  for (let f = 0; f < 4; f++) box(1.6, 9, 13, M.sink, x - 5 + f * 3.4, sTop + 19.5, z, stand);
}
anchor('drivers', 320, sTop + 24, -168, stand);
// 냉각 팬
rbox(60, 60, 15, 3, M.header, 470, sTop + 30, -168, stand).rotation.y = Math.PI / 2;
cyl(26, 16, M.shelf, 470, sTop + 30, -168, stand, 'x');

// 울림통
CABINETS.forEach(cabinet);

scene.updateMatrixWorld(true);

// ---------------------------------------------------------------------
// 라벨
// ---------------------------------------------------------------------
const LABELS = [
  { a: 'bass-top', t: '베이스 울림통', s: '모터 4개 · 공명 ≈ 80 Hz · 상판 4 mm', v: { front: [-40, -230], top: [-60, -200] } },
  { a: 'melody-top', t: '멜로디 울림통', s: '모터 4개 · 공명 ≈ 170 Hz · 상판 3 mm', v: { front: [-60, -270], top: [60, -200] } },
  { a: 'bass-hole', t: '사운드홀 Ø65', s: '', v: { front: [60, -170], top: [150, -250] } },
  { a: 'melody-hole', t: '사운드홀 Ø80', s: '', v: { front: [-40, 200], top: [-80, 200] } },
  { a: 'bass-m0', t: 'NEMA17 + 3030 브리지 120 mm', s: '축은 상판과 평행 · 상판 안쪽에서 볼트 2개', v: { front: [-200, 60], detail: [-240, -110], top: [-40, 180] } },
  { a: 'bass-frame', t: '3030 프레임 + 12 mm 합판', s: '판은 프레임 바깥에 볼트 고정', v: { front: [90, 190] } },
  { a: 'stand', t: '3030 거치대 · 25° 경사', s: '', v: { front: [-110, 150], rear: [140, 90], side: [-120, 260] } },
  { a: 'bass-pad', t: '고무발 + 걸림 브래킷', s: '울림통이 미끄러지지 않게', v: { front: [-150, 60], side: [230, 150] } },
  { a: 'mega', t: 'Arduino Mega', s: '', v: { rear: [120, 90] } },
  { a: 'drivers', t: '드라이버 ×8 + 냉각팬', s: 'A4988 / DRV8825, 풀스텝', v: { rear: [-40, 120] } },
  { a: 'psu', t: '24 V 5 A 전원', s: '', v: { rear: [-150, -40] } },
];
const svg = document.getElementById('labels');
const NS = 'http://www.w3.org/2000/svg';
const labelEls = LABELS.map((L) => {
  const gEl = document.createElementNS(NS, 'g');
  const line = document.createElementNS(NS, 'line');
  const dot = document.createElementNS(NS, 'circle');
  dot.setAttribute('r', 4);
  const fo = document.createElement('div');
  fo.className = 'label';
  fo.innerHTML = `<b>${L.t}</b>${L.s ? `<span>${L.s}</span>` : ''}`;
  gEl.append(line, dot);
  svg.appendChild(gEl);
  document.getElementById('labelText').appendChild(fo);
  return { L, gEl, line, dot, fo };
});

// ---------------------------------------------------------------------
// 시점
// ---------------------------------------------------------------------
const VIEWS = {
  front: { pos: [-640, 640, 1500], target: [560, 200, -170], fov: 30 },
  rear: { pos: [1750, 700, -1450], target: [520, 90, -170], fov: 24 },
  detail: { pos: [-60, 560, 300], target: [150, 300, -100], fov: 30 },
  top: { pos: [560, 1840, 560], target: [560, 300, -150], fov: 34 },
  side: { pos: [-2600, 250, -150], target: [0, 250, -150], fov: 13 },
};
let currentView = params.get('view') || 'front';
function setView(name) {
  currentView = name;
  const v = VIEWS[name];
  camera.position.set(...v.pos);
  camera.fov = v.fov;
  controls.target.set(...v.target);
  camera.updateProjectionMatrix();
  controls.update();
  document.querySelectorAll('[data-view]').forEach((b) => b.classList.toggle('on', b.dataset.view === name));
}
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => setView(b.dataset.view)));
controls.addEventListener('start', () => { currentView = 'free'; document.querySelectorAll('[data-view]').forEach((b) => b.classList.remove('on')); });
const toggle = document.getElementById('toggleLabels');
let showLabels = true;
if (toggle) toggle.addEventListener('click', () => { showLabels = !showLabels; toggle.classList.toggle('on', showLabels); });

function resize() {
  const w = app.clientWidth, h = app.clientHeight;
  renderer.setSize(w, h);
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

const tmp = new THREE.Vector3();
function updateLabels() {
  const w = app.clientWidth, h = app.clientHeight;
  for (const e of labelEls) {
    const off = e.L.v[currentView];
    const visible = showLabels && !!off;
    e.gEl.style.display = visible ? '' : 'none';
    e.fo.style.display = visible ? '' : 'none';
    if (!visible) continue;
    anchors[e.L.a].getWorldPosition(tmp).project(camera);
    const x = (tmp.x * 0.5 + 0.5) * w, y = (-tmp.y * 0.5 + 0.5) * h;
    const lx = x + off[0], ly = y + off[1];
    e.dot.setAttribute('cx', x); e.dot.setAttribute('cy', y);
    e.line.setAttribute('x1', x); e.line.setAttribute('y1', y);
    e.line.setAttribute('x2', lx); e.line.setAttribute('y2', ly);
    const right = off[0] < 0;
    e.fo.style.left = `${lx}px`;
    e.fo.style.top = `${ly}px`;
    e.fo.style.transform = `translate(${right ? '-100%' : '0'}, -50%) translateX(${right ? -6 : 6}px)`;
    e.fo.style.textAlign = right ? 'right' : 'left';
  }
}

resize();
setView(VIEWS[currentView] ? currentView : 'front');
function frame() {
  controls.update();
  renderer.render(scene, camera);
  updateLabels();
  requestAnimationFrame(frame);
}
frame();
window.__ready = true;

// 전체 크기 (바닥 제외) — 확인용
const bb = new THREE.Box3();
scene.children.forEach((c) => { if (c !== ground && !c.isLight) bb.expandByObject(c); });
window.__bbox = { x: Math.round(bb.max.x - bb.min.x), y: Math.round(bb.max.y - bb.min.y), z: Math.round(bb.max.z - bb.min.z) };
