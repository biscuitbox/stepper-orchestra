import { Allocator, PRESETS, noteHz, foldNote } from './allocator.js';
import { parseMidi, demoSong, noteName } from './midifile.js';
import { Stage, Roll, noteColor } from './stage.js';
import { Device } from './device.js';
import { Player } from './player.js';
import { Preview } from './audio.js';

const $ = (id) => document.getElementById(id);
const USER_CH = 15;            // 화면 건반·MIDI 키보드는 16번 채널 (곡과 겹치지 않게)

let cfg = PRESETS.mega;
let sim = new Allocator(cfg);
const device = new Device();
const stage = new Stage($('stage'));
const roll = new Roll($('roll'));
const preview = new Preview();

// ---------------------------------------------------------------------
// MIDI 보내기: 장치(연결돼 있으면) + 시뮬레이터
// ---------------------------------------------------------------------
function send(bytes) {
  device.write(bytes);
  const s = bytes[0];
  if (s === 0xfc) sim.allNotesOff();
  else if (s < 0xf0) sim.message(s, bytes[1] || 0, bytes[2] || 0);
}
const player = new Player(send);

function applyConfig(c) {
  cfg = c;
  sim = new Allocator(c);
  stage.setConfig(c);
  roll.setConfig(c);
  buildKeyboard();
  updateVelLabel();
  if (player.song) showSongInfo(player.song);
}

// ---------------------------------------------------------------------
// 화면에 표시할 상태: 장치가 알려 주면 그것, 아니면 시뮬레이션
// ---------------------------------------------------------------------
function displayState() {
  const useDevice = device.live && device.state.length === cfg.numMotors;
  const raw = useDevice ? device.state : sim.state();
  return raw.map((s) => s && { ...s, hz: noteHz(s.note, sim.bend[s.ch] || 0, cfg) });
}

function updateBadge() {
  const b = $('modeBadge');
  if (device.live) { b.className = 'badge live'; b.textContent = '● 실제 장치 상태'; }
  else if (device.connected) { b.className = 'badge wait'; b.textContent = '장치 연결됨 · 상태 대기'; }
  else { b.className = 'badge sim'; b.textContent = '시뮬레이션'; }
}

let statsSig = '';
function updateStats(st) {
  const busy = st.filter(Boolean).length;
  const slots = new Map();
  st.forEach((s) => { if (s) slots.set(s.slot, (slots.get(s.slot) || 0) + 1); });
  const doubled = [...slots.values()].filter((n) => n > 1).length;
  const sig = `${busy}|${slots.size}|${doubled}|${cfg.numMotors}`;
  if (sig === statsSig) return;
  statsSig = sig;
  $('stats').innerHTML =
    `<span class="stat">연주 중인 모터<b>${busy} / ${cfg.numMotors}</b></span>` +
    `<span class="stat">울리는 음<b>${slots.size}</b></span>` +
    `<span class="stat">겹쳐서 크게<b>${doubled}</b></span>`;
}

// ---------------------------------------------------------------------
// 장치 연결
// ---------------------------------------------------------------------
function updateDeviceUI() {
  $('devStatus').textContent = device.status || (device.connected ? '연결됨' : '연결 안 됨');
  $('btnConnect').hidden = device.connected;
  $('btnDisconnect').hidden = !device.connected;
  $('btnDeviceDemo').hidden = !device.connected;
  $('cfgField').hidden = !!device.config;
  if (device.config) {
    const c = device.config;
    if (c.numMotors !== cfg.numMotors || c.groups.join() !== cfg.groups.join() || c.splitNote !== cfg.splitNote) applyConfig(c);
  } else if (!device.connected) {
    const want = PRESETS[$('cfgSelect').value];
    if (want.numMotors !== cfg.numMotors || want.groups.join() !== cfg.groups.join()) applyConfig(want);
  }
  updateBadge();
}
device.onchange = updateDeviceUI;

if (!device.supported) {
  $('btnConnect').disabled = true;
  $('serialNote').textContent = window.isSecureContext
    ? '이 브라우저는 USB 연결(Web Serial)을 지원하지 않습니다. PC의 크롬이나 엣지에서 열어 주세요. 아래 시뮬레이션은 그대로 쓸 수 있습니다.'
    : 'USB 연결은 https 주소에서만 됩니다. 아래 시뮬레이션은 그대로 쓸 수 있습니다.';
} else {
  $('serialNote').textContent = '버튼을 누르고 아두이노 포트(예: USB Serial, Arduino Mega)를 고르세요.';
}

$('btnConnect').onclick = async () => {
  try {
    await device.connect();
    sim.allNotesOff();
  } catch (err) {
    if (err && err.name !== 'NotFoundError') $('devStatus').textContent = `연결 실패: ${err.message}`;
  }
};
$('btnDisconnect').onclick = () => { panic(); device.disconnect(); };
$('btnDeviceDemo').onclick = () => { player.stop(); device.write([0xfa]); };
$('cfgSelect').onchange = () => updateDeviceUI();

function panic() {
  player.stop();
  releaseUserNotes();
  for (let ch = 0; ch < 16; ch++) send([0xb0 | ch, 123, 0]);
  send([0xfc]);
}
$('btnPanic').onclick = panic;

// ---------------------------------------------------------------------
// 소리 미리듣기
// ---------------------------------------------------------------------
$('chkAudio').onchange = (e) => preview.setEnabled(e.target.checked, cfg.numMotors);

// ---------------------------------------------------------------------
// 곡
// ---------------------------------------------------------------------
const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

function loadSong(song) {
  player.load(song);
  player.skipDrums = $('chkDrums').checked;
  $('btnPlay').disabled = false;
  $('btnStop').disabled = false;
  $('seek').disabled = false;
  showSongInfo(song);
}

function showSongInfo(song) {
  $('songTitle').textContent = song.title;
  const { lo, hi, maxPoly, channels } = song.info;
  const chips = [`<span class="chip">길이 ${fmt(song.duration)}</span>`];
  if (hi >= lo) chips.push(`<span class="chip">음역 ${noteName(lo)} ~ ${noteName(hi)}</span>`);
  chips.push(`<span class="chip${maxPoly > cfg.numMotors ? ' warn' : ''}">최대 동시 음 ${maxPoly}${maxPoly > cfg.numMotors ? ` (모터 ${cfg.numMotors}개보다 많음 → 오래된 음부터 끊김)` : ''}</span>`);
  if (hi >= lo && (lo < cfg.noteMin || hi > cfg.noteMax))
    chips.push(`<span class="chip warn">모터 음역(${noteName(cfg.noteMin)}~${noteName(cfg.noteMax)}) 밖의 음은 옥타브를 옮겨 연주</span>`);
  $('songInfo').innerHTML = chips.join('');

  const box = $('channels');
  box.innerHTML = '';
  Object.keys(channels).map(Number).sort((a, b) => a - b).forEach((ch) => {
    const c = channels[ch];
    const isDrum = ch === 9;
    const label = document.createElement('label');
    label.className = 'ch';
    const on = !player.muted.has(ch) && !(isDrum && player.skipDrums);
    label.classList.toggle('off', !on);
    label.innerHTML = `<input type="checkbox" ${on ? 'checked' : ''} ${isDrum ? 'disabled' : ''}>
      <span>CH${ch + 1}${c.name ? ` ${escapeHtml(c.name)}` : ''}${isDrum ? ' (드럼)' : ''}</span><small>${c.notes}음</small>`;
    label.querySelector('input').onchange = (e) => {
      player.setMuted(ch, !e.target.checked);
      label.classList.toggle('off', !e.target.checked);
    };
    box.appendChild(label);
  });
}

const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

async function openFile(file) {
  try {
    const song = parseMidi(await file.arrayBuffer());
    song.title = file.name.replace(/\.midi?$/i, '');
    if (!song.events.length) throw new Error('연주할 음이 없습니다');
    loadSong(song);
  } catch (err) {
    $('songTitle').textContent = `열 수 없음: ${err.message}`;
  }
}
$('fileInput').onchange = (e) => { if (e.target.files[0]) openFile(e.target.files[0]); e.target.value = ''; };
const drop = $('drop');
['dragenter', 'dragover'].forEach((t) => document.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add('over'); }));
['dragleave', 'drop'].forEach((t) => document.addEventListener(t, (e) => { e.preventDefault(); if (t === 'drop' || e.target === document.documentElement) drop.classList.remove('over'); }));
document.addEventListener('drop', (e) => { const f = e.dataTransfer.files[0]; if (f) openFile(f); });
$('btnDemoSong').onclick = () => loadSong(demoSong());

$('btnPlay').onclick = () => (player.playing ? player.pause() : player.play());
$('btnStop').onclick = () => player.stop();
let seeking = false;
$('seek').oninput = () => { seeking = true; };
$('seek').onchange = (e) => { player.seek((e.target.value / 1000) * player.duration); seeking = false; };
$('speedSelect').onchange = (e) => player.setSpeed(Number(e.target.value));
$('transpose').onchange = (e) => player.setTranspose(Math.max(-36, Math.min(36, Number(e.target.value) || 0)));
$('chkDrums').onchange = (e) => { player.skipDrums = e.target.checked; if (player.song) showSongInfo(player.song); };

function updateTransport() {
  $('btnPlay').textContent = player.playing ? '❚❚ 일시정지' : '▶ 재생';
  const pos = player.position, dur = player.duration;
  $('timeLabel').textContent = `${fmt(Math.min(pos, dur))} / ${fmt(dur)}`;
  if (!seeking) $('seek').value = dur ? Math.round((pos / dur) * 1000) : 0;
}

// ---------------------------------------------------------------------
// 화면 건반 + PC 키보드
// ---------------------------------------------------------------------
const keyEls = new Map();
const userHeld = new Set();
const BLACK = new Set([1, 3, 6, 8, 10]);

function buildKeyboard() {
  const kb = $('keyboard');
  kb.innerHTML = '';
  keyEls.clear();
  const whites = [];
  for (let n = cfg.noteMin; n <= cfg.noteMax; n++) if (!BLACK.has(n % 12)) whites.push(n);
  const ww = 100 / whites.length;
  let wi = 0;
  for (let n = cfg.noteMin; n <= cfg.noteMax; n++) {
    const el = document.createElement('div');
    el.dataset.note = n;
    if (BLACK.has(n % 12)) {
      el.className = 'key black';
      el.style.left = `calc(${wi * ww}% - ${ww * 0.3}%)`;
      el.style.width = `${ww * 0.6}%`;
    } else {
      el.className = 'key white';
      el.style.left = `${wi * ww}%`;
      el.style.width = `${ww}%`;
      if (n % 12 === 0) el.innerHTML = `<span class="lbl">${noteName(n)}</span>`;
      wi++;
    }
    el.insertAdjacentHTML('beforeend', '<span class="cnt"></span>');
    kb.appendChild(el);
    keyEls.set(n, el);
  }
}

const velocity = () => Number($('velocity').value);
function updateVelLabel() {
  const v = velocity();
  $('velLabel').textContent = `${v} (모터 ${sim.wantFor(v)}개)`;
}
$('velocity').oninput = updateVelLabel;

function userOn(n) {
  if (n < 0 || n > 127 || userHeld.has(n)) return;
  userHeld.add(n);
  send([0x90 | USER_CH, n, velocity()]);
}
function userOff(n) {
  if (!userHeld.has(n)) return;
  userHeld.delete(n);
  send([0x80 | USER_CH, n, 0]);
}
function releaseUserNotes() { [...userHeld].forEach(userOff); }

let pointerNote = null;
const kb = $('keyboard');
const noteAt = (x, y) => { const el = document.elementFromPoint(x, y); return el && el.dataset && el.dataset.note ? Number(el.dataset.note) : null; };
kb.addEventListener('pointerdown', (e) => {
  kb.setPointerCapture(e.pointerId);
  pointerNote = noteAt(e.clientX, e.clientY);
  if (pointerNote != null) userOn(pointerNote);
});
kb.addEventListener('pointermove', (e) => {
  if (pointerNote == null) return;
  const n = noteAt(e.clientX, e.clientY);
  if (n != null && n !== pointerNote) { userOff(pointerNote); pointerNote = n; userOn(n); }
});
const endPointer = () => { if (pointerNote != null) userOff(pointerNote); pointerNote = null; };
kb.addEventListener('pointerup', endPointer);
kb.addEventListener('pointercancel', endPointer);

const KEYMAP = { a: 0, w: 1, s: 2, e: 3, d: 4, f: 5, t: 6, g: 7, y: 8, h: 9, u: 10, j: 11, k: 12, o: 13, l: 14, p: 15 };
let octaveBase = 60;
const pcHeld = new Map();
const typing = (e) => ['INPUT', 'SELECT', 'TEXTAREA'].includes(e.target.tagName) && e.target.type !== 'range' && e.target.type !== 'checkbox';
document.addEventListener('keydown', (e) => {
  if (typing(e) || e.metaKey || e.ctrlKey || e.altKey) return;
  const k = e.key.toLowerCase();
  if (k === ' ') { e.preventDefault(); if (player.song) $('btnPlay').click(); return; }
  if (e.repeat) return;
  if (k === 'z') { octaveBase = Math.max(24, octaveBase - 12); return; }
  if (k === 'x') { octaveBase = Math.min(96, octaveBase + 12); return; }
  if (k in KEYMAP) { const n = octaveBase + KEYMAP[k]; pcHeld.set(k, n); userOn(n); }
});
document.addEventListener('keyup', (e) => {
  const k = e.key.toLowerCase();
  if (pcHeld.has(k)) { userOff(pcHeld.get(k)); pcHeld.delete(k); }
});
window.addEventListener('blur', () => { pcHeld.clear(); releaseUserNotes(); });

let keySig = '';
function updateKeys(st) {
  const counts = new Map();
  st.forEach((s) => { if (s) { const n = foldNote(s.note, cfg.noteMin, cfg.noteMax); counts.set(n, (counts.get(n) || 0) + 1); } });
  const sig = [...counts].sort((a, b) => a[0] - b[0]).join(';');
  if (sig === keySig) return;
  keySig = sig;
  for (const [n, el] of keyEls) {
    const c = counts.get(n) || 0;
    el.classList.toggle('on', c > 0);
    el.style.background = c ? noteColor(n, 1, BLACK.has(n % 12) ? 45 : 60) : '';
    el.querySelector('.cnt').textContent = c ? `×${c}` : '';
  }
}

// ---------------------------------------------------------------------
// MIDI 키보드 (Web MIDI)
// ---------------------------------------------------------------------
let midiAccess = null;
let midiInput = null;
const midiSel = $('midiInSelect');
if (!navigator.requestMIDIAccess) {
  midiSel.disabled = true;
  $('midiNote').textContent = '이 브라우저는 MIDI 키보드 연결(Web MIDI)을 지원하지 않습니다.';
} else {
  midiSel.insertAdjacentHTML('beforeend', '<option value="__scan">MIDI 키보드 찾기…</option>');
}
function fillMidiInputs() {
  const cur = midiSel.value;
  midiSel.innerHTML = '<option value="">사용 안 함</option>';
  for (const inp of midiAccess.inputs.values()) midiSel.insertAdjacentHTML('beforeend', `<option value="${inp.id}">${escapeHtml(inp.name || inp.id)}</option>`);
  midiSel.value = [...midiSel.options].some((o) => o.value === cur) ? cur : '';
  $('midiNote').textContent = midiAccess.inputs.size ? '' : '연결된 MIDI 키보드가 없습니다. 꽂은 뒤 다시 고르세요.';
}
midiSel.onchange = async () => {
  if (midiSel.value === '__scan') {
    try {
      midiAccess = await navigator.requestMIDIAccess();
      midiAccess.onstatechange = fillMidiInputs;
      fillMidiInputs();
      if (midiAccess.inputs.size === 1) { midiSel.selectedIndex = 1; midiSel.onchange(); }
    } catch (err) {
      midiSel.value = '';
      $('midiNote').textContent = `MIDI 사용 권한을 받지 못했습니다: ${err.message}`;
    }
    return;
  }
  if (midiInput) midiInput.onmidimessage = null;
  releaseUserNotes();
  midiInput = midiSel.value && midiAccess ? midiAccess.inputs.get(midiSel.value) : null;
  if (midiInput) {
    midiInput.onmidimessage = (m) => {
      const [s, d0 = 0, d1 = 0] = m.data;
      const type = s & 0xf0;
      if (type === 0x90 || type === 0x80) (type === 0x90 && d1 > 0) ? (userHeld.add(d0), send([0x90 | USER_CH, d0, d1])) : (userHeld.delete(d0), send([0x80 | USER_CH, d0, 0]));
      else if (type === 0xe0) send([0xe0 | USER_CH, d0, d1]);
    };
  }
};

// ---------------------------------------------------------------------
// 그리기 루프
// ---------------------------------------------------------------------
let lastT = performance.now();
function frame(t) {
  const dt = Math.min(0.1, (t - lastT) / 1000);
  lastT = t;
  const st = displayState();
  roll.record(st, t / 1000);
  stage.draw(st, dt, t / 1000);
  roll.draw(t / 1000);
  updateKeys(st);
  updateStats(st);
  preview.update(st.map((s) => (s ? s.hz : 0)));
  updateTransport();
  updateBadge();
  requestAnimationFrame(frame);
}

window.addEventListener('resize', () => { stage.resize(); roll.resize(); });
applyConfig(cfg);
updateDeviceUI();
loadSong(demoSong());
requestAnimationFrame(frame);

// 테스트·디버그용
window.__so = { sim: () => sim, player, device, send, loadSong, demoSong };
