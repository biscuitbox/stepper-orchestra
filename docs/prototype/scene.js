// Stepper Orchestra 시제품 3D 모델 (three.js)
// 단위: mm. 좌표: x = 오른쪽, y = 위, z = 앞쪽(관객 방향)
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

// ---------------------------------------------------------------------
// 설계 치수
// ---------------------------------------------------------------------
const TILT = Math.atan2(130 - 20, 300); // 쐐기 경사 ≈ 20.1° (앞 20, 뒤 130, 길이 300)
const FEET = 15;              // 고무발 높이 (Ø20 x 15, 나사형)
const CAB_W = 500, CAB_D = 360; // 울림통 바깥 크기 (상판·바닥판 크기)
const GAP = 60;               // 두 울림통 사이
const T = 12;                 // 벽판·바닥판 합판 두께
const LIN = 20;               // 상판 받침 테두리 각재 20 x 20
const RUB = 3;                // 고무 테이프
const U0 = 9;                 // 멜로디 통 앞 모서리 ↔ 앞 턱 뒷면
const Y_EDGE = 20 + U0 * Math.tan(TILT) + RUB / Math.cos(TILT);  // 멜로디 통 앞 아래 모서리 높이
const INS_X = Array.from({ length: 8 }, (_, i) => Math.round(22 + (i * 456) / 7));  // 상판 볼트 (끝에서 22)
const INS_D = Array.from({ length: 6 }, (_, i) => Math.round(22 + (i * 316) / 5));
const FOOT_XD = [[40, 40], [460, 40], [40, 320], [460, 320]];

// Hw = 벽 높이, hole/motors = 상판 좌표 (왼쪽 끝에서 가로, 앞 끝에서 깊이) — docs/build 도면과 같은 값
const CABINETS = [
  {
    key: 'bass', x0: 0, Hw: 180, topT: 4, holeD: 70, hole: [390, 180],
    topColor: 0xe2c08e,
    motors: [[150, 110], [320, 110], [180, 250], [350, 250]],
  },
  {
    key: 'melody', x0: CAB_W + GAP, Hw: 50, topT: 3, holeD: 80, hole: [110, 180],
    topColor: 0xf1dcae,
    motors: [[350, 110], [180, 110], [320, 250], [150, 250]],
  },
];
// 전자부 판 360 x 240 (울림통 뒤, 책상 위)
const ELEC = { x: 350, z: -420, w: 360, d: 240 };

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
sun.target.position.set(530, 0, -330);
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
  ply: new THREE.MeshStandardMaterial({ color: 0xc9a172, roughness: 0.72 }),
  ply18: new THREE.MeshStandardMaterial({ color: 0xb98d5c, roughness: 0.72 }),
  stick: new THREE.MeshStandardMaterial({ color: 0xd8b98a, roughness: 0.75 }),
  bridge: new THREE.MeshStandardMaterial({ color: 0x8a5a33, roughness: 0.55 }),
  fan: new THREE.MeshStandardMaterial({ color: 0x2f3237, roughness: 0.7 }),
  motor: new THREE.MeshStandardMaterial({ color: 0x24262a, metalness: 0.35, roughness: 0.45 }),
  cap: new THREE.MeshStandardMaterial({ color: 0xa3a8ae, metalness: 0.7, roughness: 0.3 }),
  shaft: new THREE.MeshStandardMaterial({ color: 0xe0e3e6, metalness: 0.9, roughness: 0.2 }),
  bracket: new THREE.MeshStandardMaterial({ color: 0x3b4047, metalness: 0.5, roughness: 0.4 }),
  rubber: new THREE.MeshStandardMaterial({ color: 0x151515, roughness: 0.9 }),
  bolt: new THREE.MeshStandardMaterial({ color: 0x55595f, metalness: 0.7, roughness: 0.3 }),
  dark: new THREE.MeshBasicMaterial({ color: 0x140e09 }),
  conn: new THREE.MeshStandardMaterial({ color: 0xf2f2ee, roughness: 0.6 }),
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
const anchors = {};
function anchor(name, x, y, z, parent) {
  const o = new THREE.Object3D();
  o.position.set(x, y, z);
  parent.add(o);
  anchors[name] = o;
}

// ---------------------------------------------------------------------
// 모터 유닛: 나무 브리지 30 x 30 x 120 + L브래킷 + NEMA17 (축은 상판과 평행, 브리지와 직각)
// 브리지는 상판 안쪽에서 올린 나무나사 4 x 30 두 개로 고정 (상판 안쪽에 3 mm 받침판)
// (cx, cd) = 상판 위 위치 (가로, 앞에서부터 깊이), top = 상판 윗면 높이
// ---------------------------------------------------------------------
const BS = 30;
function motorUnit(parent, cx, cd, top, tag) {
  const z = -cd;
  box(120, BS, BS, M.bridge, cx, top + BS / 2, z, parent);
  const baseTop = top + BS + 4;
  // NEMA17 L브래킷
  box(50, 4, 44, M.bracket, cx, top + BS + 2, z, parent);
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
  anchor(`${tag}-plug`, cx, my + 27.5, z - 14, parent);
}

// ---------------------------------------------------------------------
// 울림통: 12 mm 합판 상자 (본드 + 나사). 바닥판 위에 벽, 앞·뒤판이 옆판 끝을 덮음.
//         위쪽 안둘레에 테두리 각재 20 x 20, 그 위에 상판을 M5 볼트(나사 인서트)로 고정.
//         로컬 원점 = 바닥판 아래 앞-왼쪽 모서리, 깊이는 -z
// ---------------------------------------------------------------------
function cabinet(spec) {
  const { Hw, topT, holeD, hole, motors, key } = spec;
  const W = CAB_W, D = CAB_D;
  const H = T + Hw;            // 상판 아랫면 높이
  const g = new THREE.Group();

  // 바닥판 + 벽판
  box(W, T, D, M.ply, W / 2, T / 2, -D / 2, g);
  box(W, Hw, T, M.ply, W / 2, T + Hw / 2, -T / 2, g);
  box(W, Hw, T, M.ply, W / 2, T + Hw / 2, -D + T / 2, g);
  box(T, Hw, D - 2 * T, M.ply, T / 2, T + Hw / 2, -D / 2, g);
  box(T, Hw, D - 2 * T, M.ply, W - T / 2, T + Hw / 2, -D / 2, g);
  // 테두리 각재 + 모서리 블록 (안쪽)
  const yl = H - LIN / 2;
  box(W - 2 * T, LIN, LIN, M.stick, W / 2, yl, -T - LIN / 2, g);
  box(W - 2 * T, LIN, LIN, M.stick, W / 2, yl, -D + T + LIN / 2, g);
  box(LIN, LIN, D - 2 * T - 2 * LIN, M.stick, T + LIN / 2, yl, -D / 2, g);
  box(LIN, LIN, D - 2 * T - 2 * LIN, M.stick, W - T - LIN / 2, yl, -D / 2, g);
  for (const [x, z] of [[T + LIN / 2, -T - LIN / 2], [W - T - LIN / 2, -T - LIN / 2], [T + LIN / 2, -D + T + LIN / 2], [W - T - LIN / 2, -D + T + LIN / 2]])
    if (Hw > LIN) box(LIN, Hw - LIN, LIN, M.stick, x, T + (Hw - LIN) / 2, z, g);
  // 앞판 나사 머리 (옆판 끝면으로, 약 100 mm 간격) + 바닥 나사
  for (const x of [T / 2, W - T / 2]) {
    const n = Math.max(2, Math.round(Hw / 70) + 1);
    for (let i = 0; i < n; i++) cyl(3.5, 1.2, M.bolt, x, T + 15 + (i * (Hw - 30)) / (n - 1), 0.6, g, 'z', 12);
  }

  // 고무발 Ø20 x 15
  for (const [x, d] of FOOT_XD) cyl(10, FEET, M.rubber, x, -FEET / 2, -d, g);
  anchor(`${key}-foot`, 40, -FEET / 2, -40, g);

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
  // 사운드홀 안쪽 어둠
  const inner = new THREE.Mesh(new THREE.CircleGeometry(holeD / 2 + 8, 48), M.dark);
  inner.rotation.x = -Math.PI / 2;
  inner.position.set(hole[0], H - Math.min(25, Hw - 5), -hole[1]);
  g.add(inner);

  // 상판 고정 볼트 M5 + 와셔 (테두리 각재 중심선 = 끝에서 22, 24개)
  const top = H + topT;
  const holes = [];
  for (const x of INS_X) holes.push([x, INS_D[0]], [x, INS_D[INS_D.length - 1]]);
  for (const d of INS_D.slice(1, -1)) holes.push([INS_X[0], d], [INS_X[INS_X.length - 1], d]);
  for (const [x, d] of holes) {
    cyl(6, 1, M.cap, x, top + 0.5, -d, g, 'y', 20);
    cyl(4, 3, M.bolt, x, top + 2, -d, g, 'y', 6);
  }

  motors.forEach(([cx, cd], i) => motorUnit(g, cx, cd, top, `${key}-m${i}`));

  anchor(`${key}-hole`, hole[0] + holeD / 2 * 0.7, top, -hole[1] + holeD / 2 * 0.7, g);
  anchor(`${key}-top`, W * 0.5, top, -D * 0.55, g);
  anchor(`${key}-front`, W * 0.75, H * 0.5, 0, g);
  anchor(`${key}-side`, W, H * 0.5, -D * 0.5, g);
  anchor(`${key}-rear`, W * 0.5, top, -D, g);

  scene.add(g);
  return g;
}

// ---------------------------------------------------------------------
// 울림통 놓기: 베이스는 책상 위에 평평하게, 멜로디는 쐐기 받침 위에 ≈ 20°
// ---------------------------------------------------------------------
const [bassSpec, melSpec] = CABINETS;
const bass = cabinet(bassSpec);
bass.position.set(bassSpec.x0, FEET, 0);
const mel = cabinet(melSpec);
mel.position.set(melSpec.x0, Y_EDGE, -U0);
mel.rotation.x = TILT;

// ---------------------------------------------------------------------
// 쐐기 받침 (18 mm 합판): 쐐기 2개 + 앞 턱 + 뒤 연결대, 경사면에 고무 테이프
// ---------------------------------------------------------------------
const cradle = new THREE.Group();
cradle.position.set(melSpec.x0, 0, 0);
scene.add(cradle);
const wShape = new THREE.Shape();
wShape.moveTo(0, 0); wShape.lineTo(300, 0); wShape.lineTo(300, 130); wShape.lineTo(0, 20); wShape.lineTo(0, 0);
for (const xc of [100, 400]) {
  const geo = new THREE.ExtrudeGeometry(wShape, { depth: 18, bevelEnabled: false });
  geo.rotateY(Math.PI / 2);                       // 모양 x(깊이) → -z, 두께 → +x
  mesh(geo, M.ply18, xc - 9, 0, 0, cradle);
  const tape = box(18, RUB, 300 / Math.cos(TILT), M.rubber, xc, 75 + RUB / 2 / Math.cos(TILT), -150, cradle);
  tape.rotation.x = TILT;
}
box(318, 40, 18, M.ply18, 250, 20, 9, cradle);      // 앞 턱 (쐐기 앞면에 붙임)
box(318, 40, 18, M.ply18, 250, 20, -309, cradle);   // 뒤 연결대
box(318, 12, RUB, M.rubber, 250, 32, -RUB / 2, cradle);  // 앞 턱 뒷면 고무
anchor('cradle', 400, 60, -120, cradle);
anchor('lip', 250, 40, 18, cradle);

// ---------------------------------------------------------------------
// 전자부 판 (12 mm 합판 360 x 240, 고무발 4개) — 울림통 뒤에 따로 둠
// ---------------------------------------------------------------------
const elec = new THREE.Group();
elec.position.set(ELEC.x, FEET, ELEC.z);           // 로컬: x 오른쪽, 깊이 -z, 판 아랫면 y = 0
scene.add(elec);
box(ELEC.w, 12, ELEC.d, M.ply, ELEC.w / 2, 6, -ELEC.d / 2, elec);
for (const [x, d] of [[30, 30], [330, 30], [30, 210], [330, 210]]) cyl(10, FEET, M.rubber, x, -FEET / 2, -d, elec);
const eTop = 12;
const at = (bx, bd, w, d) => [bx + w / 2, -(bd + d / 2)];
// 24 V 5 A 전원 (판 앞쪽)
{
  const [x, z] = at(10, 10, 215, 115);
  box(215, 50, 115, M.psu, x, eTop + 25, z, elec);
  for (let i = 0; i < 9; i++) box(150, 0.8, 4, M.header, x - 10, eTop + 50.5, z - 36 + i * 9, elec);
  box(30, 12, 115, M.header, x + 92, eTop + 8, z, elec);
  anchor('psu', x, eTop + 50, z, elec);
}
// Arduino Mega (M3 서포트 위)
{
  const [x, z] = at(240, 10, 101, 53);
  box(101, 2, 53, M.mega, x, eTop + 9, z, elec);
  box(90, 8, 3, M.header, x, eTop + 14, z + 23, elec);
  box(90, 8, 3, M.header, x, eTop + 14, z - 23, elec);
  box(16, 11, 12, M.psu, x - 48, eTop + 15, z + 10, elec);
  anchor('mega', x, eTop + 18, z, elec);
}
// 드라이버 보드 (8개) + 냉각 팬
{
  const [x, z] = at(10, 135, 240, 95);
  box(240, 2, 95, M.pcb, x, eTop + 9, z, elec);
  for (let i = 0; i < 8; i++) {
    const dx = x - 90 + (i % 4) * 58, dz = i < 4 ? z + 23 : z - 23;
    box(15, 2, 20, M.drv, dx, eTop + 14, dz, elec);
    for (let f = 0; f < 4; f++) box(1.6, 9, 13, M.sink, dx - 5 + f * 3.4, eTop + 19.5, dz, elec);
  }
  anchor('drivers', x, eTop + 24, z, elec);
  const [fx, fz] = at(265, 145, 60, 60);
  rbox(60, 60, 15, 3, M.header, fx, eTop + 30, fz, elec).rotation.y = Math.PI / 2;
  cyl(26, 16, M.fan, fx, eTop + 30, fz, elec, 'x');
}

// ---------------------------------------------------------------------
// 모터 선: 상판 위를 지나 뒤쪽으로 내려와 전자부 판으로 (펠트 케이블 클립으로 고정)
// ---------------------------------------------------------------------
scene.updateMatrixWorld(true);
const wp = (name) => anchors[name].getWorldPosition(new THREE.Vector3());
for (const [spec, grp] of [[bassSpec, bass], [melSpec, mel]]) {
  spec.motors.forEach(([cx, cd], i) => {
    const top = T + spec.Hw + spec.topT;
    const L = (x, y, d) => grp.localToWorld(new THREE.Vector3(x, y, -d));
    const pts = [wp(`${spec.key}-m${i}-plug`), L(cx, top + 55, cd + 40), L(cx, top + 6, cd + 75)];
    if (cd + 75 < CAB_D - 50) pts.push(L(cx, top + 4, (cd + 75 + CAB_D) / 2));
    pts.push(L(cx, top + 4, CAB_D - 8), L(cx, top - 25, CAB_D + 18));
    const last = pts[pts.length - 1];
    const drop = new THREE.Vector3(last.x, 6, last.z - 30);
    const end = new THREE.Vector3(ELEC.x + 60 + ((spec.x0 + cx - 160) * 0.22), FEET + 20, ELEC.z - 2);
    pts.push(drop, new THREE.Vector3((drop.x + end.x) / 2, 4, (drop.z + end.z) / 2), end);
    mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 120, 2, 8, false), M.wire, 0, 0, 0, scene);
  });
}

scene.updateMatrixWorld(true);

// ---------------------------------------------------------------------
// 라벨
// ---------------------------------------------------------------------
const LABELS = [
  { a: 'bass-top', t: '베이스 울림통', s: '모터 4개 · 벽 180 · ≈ 28 L · 공명 ≈ 80 Hz', v: { front: [-60, -230], top: [-60, -200] } },
  { a: 'melody-top', t: '멜로디 울림통', s: '모터 4개 · 벽 50 · ≈ 7 L · 공명 ≈ 170 Hz', v: { front: [-150, -190], top: [60, -200] } },
  { a: 'bass-hole', t: '사운드홀 Ø70', s: '', v: { top: [150, -250] } },
  { a: 'melody-hole', t: '사운드홀 Ø80', s: '', v: { front: [-80, -150], top: [-80, 200] } },
  { a: 'bass-m0', t: 'NEMA17 + 나무 브리지 30 × 30 × 120', s: '축은 상판과 평행 · 상판 안쪽에서 나사 2개', v: { front: [-220, 40], detail: [-240, -110], top: [-40, 180] } },
  { a: 'bass-front', t: '12 mm 합판 상자', s: '본드 + 나사 · 상판은 M5 볼트로 떼었다 붙임', v: { front: [60, 170] } },
  { a: 'cradle', t: '쐐기 받침 (18 mm 합판) · 20°', s: '울림통은 얹기만 함 · 경사면에 고무 테이프', v: { front: [160, 150], side: [160, 150], rear: [200, -250] } },
  { a: 'bass-foot', t: '고무발 Ø20 × 15', s: '', v: { front: [-120, 70] } },
  { a: 'lip', t: 'K2 앞 턱', s: '울림통이 미끄러지면 여기에 기댐', v: { side: [-40, 120] } },
  { a: 'mega', t: 'Arduino Mega', s: '', v: { rear: [-120, 90] } },
  { a: 'drivers', t: '드라이버 ×8 + 냉각팬', s: 'A4988 / DRV8825, 풀스텝', v: { rear: [180, 70] } },
  { a: 'psu', t: '24 V 5 A 전원', s: '전자부 판은 울림통과 따로', v: { rear: [230, -80], side: [60, -160] } },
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
  front: { pos: [-520, 1150, 1450], target: [540, 80, -260], fov: 30 },
  rear: { pos: [1700, 900, -1700], target: [530, 60, -330], fov: 26 },
  detail: { pos: [-60, 520, 320], target: [150, 270, -100], fov: 30 },
  top: { pos: [540, 2100, 300], target: [540, 100, -300], fov: 34 },
  side: { pos: [3600, 260, -330], target: [560, 140, -330], fov: 14 },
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
