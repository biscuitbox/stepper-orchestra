// 표준 MIDI 파일(.mid) 파서 — 외부 라이브러리 없음
// 결과: { events: [{t, status, d0, d1}], duration, info }
//   t 는 초 단위(템포 변화 반영), 트랙을 모두 합쳐 시간순 정렬

export const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
export const noteName = (n) => `${NOTE_NAMES[n % 12]}${Math.floor(n / 12) - 1}`;

export function parseMidi(arrayBuffer) {
  const v = new DataView(arrayBuffer);
  let p = 0;
  const u8 = () => v.getUint8(p++);
  const u16 = () => { const x = v.getUint16(p); p += 2; return x; };
  const u32 = () => { const x = v.getUint32(p); p += 4; return x; };
  const str4 = () => String.fromCharCode(u8(), u8(), u8(), u8());
  const varLen = () => {
    let x = 0;
    for (let i = 0; i < 4; i++) {
      const b = u8();
      x = (x << 7) | (b & 0x7f);
      if (!(b & 0x80)) break;
    }
    return x;
  };

  if (str4() !== 'MThd') throw new Error('MIDI 파일이 아닙니다 (MThd 없음)');
  const hlen = u32();
  const format = u16();
  const ntrks = u16();
  const division = u16();
  p = 8 + hlen;
  if (division & 0x8000) throw new Error('SMPTE 시간 형식 MIDI는 지원하지 않습니다');
  const ppq = division;

  const raw = [];        // {tick, seq, status, d0, d1}
  const tempos = [{ tick: 0, uspq: 500000 }];
  const trackNames = [];
  const channelTrack = new Map();
  let seq = 0;

  for (let t = 0; t < ntrks && p + 8 <= v.byteLength; t++) {
    const id = str4();
    const len = u32();
    const end = Math.min(p + len, v.byteLength);
    if (id !== 'MTrk') { p = end; t--; continue; }
    let tick = 0;
    let running = 0;
    while (p < end) {
      tick += varLen();
      let status = v.getUint8(p);
      if (status < 0x80) {
        if (!running) { p++; continue; }
        status = running;
      } else {
        p++;
      }
      if (status === 0xff) {
        const type = u8();
        const l = varLen();
        if (type === 0x51 && l === 3) {
          tempos.push({ tick, uspq: (v.getUint8(p) << 16) | (v.getUint8(p + 1) << 8) | v.getUint8(p + 2) });
        } else if (type === 0x03 && !trackNames[t]) {
          trackNames[t] = new TextDecoder().decode(new Uint8Array(arrayBuffer, p, l)).trim();
        }
        p += l;
      } else if (status === 0xf0 || status === 0xf7) {
        p += varLen();
      } else {
        running = status;
        const type = status & 0xf0;
        const d0 = u8();
        const d1 = type === 0xc0 || type === 0xd0 ? 0 : u8();
        raw.push({ tick, seq: seq++, status, d0, d1 });
        const ch = status & 0x0f;
        if (type === 0x90 && !channelTrack.has(ch)) channelTrack.set(ch, t);
      }
    }
    p = end;
  }

  // 같은 시각이면 note-off 를 note-on 보다 먼저 (같은 음 재타건이 끊기지 않게)
  const isOff = (e) => (e.status & 0xf0) === 0x80 || ((e.status & 0xf0) === 0x90 && e.d1 === 0);
  raw.sort((a, b) => a.tick - b.tick || (isOff(b) ? 1 : 0) - (isOff(a) ? 1 : 0) || a.seq - b.seq);
  tempos.sort((a, b) => a.tick - b.tick);

  // tick → 초
  let ti = 0, baseTick = 0, baseSec = 0, uspq = tempos[0].uspq;
  const toSec = (tick) => {
    while (ti + 1 < tempos.length && tempos[ti + 1].tick <= tick) {
      ti++;
      baseSec += ((tempos[ti].tick - baseTick) * uspq) / ppq / 1e6;
      baseTick = tempos[ti].tick;
      uspq = tempos[ti].uspq;
    }
    return baseSec + ((tick - baseTick) * uspq) / ppq / 1e6;
  };
  const events = raw.map((e) => ({ t: toSec(e.tick), status: e.status, d0: e.d0, d1: e.d1 }));
  const duration = events.length ? events[events.length - 1].t : 0;

  const channelName = {};
  for (const [ch, t] of channelTrack) channelName[ch] = trackNames[t] || '';
  return { events, duration, info: analyze(events, channelName), format };
}

// 음역, 최대 동시 발음 수, 채널별 노트 수
export function analyze(events, channelName = {}) {
  const active = new Map();
  let poly = 0, maxPoly = 0, lo = 127, hi = 0;
  const channels = {};
  for (const e of events) {
    const type = e.status & 0xf0, ch = e.status & 0x0f, key = ch * 128 + e.d0;
    if (type === 0x90 && e.d1 > 0) {
      active.set(key, (active.get(key) || 0) + 1);
      poly++;
      maxPoly = Math.max(maxPoly, poly);
      if (ch !== 9) { lo = Math.min(lo, e.d0); hi = Math.max(hi, e.d0); }
      channels[ch] = channels[ch] || { notes: 0, name: channelName[ch] || '' };
      channels[ch].notes++;
    } else if ((type === 0x80 || type === 0x90) && active.get(key)) {
      active.set(key, active.get(key) - 1);
      poly--;
    }
  }
  return { lo, hi, maxPoly, channels };
}

// 펌웨어 내장 데모곡(환희의 송가)과 같은 악보를 MIDI 이벤트로 만들어 줌
const HO = 255, RE = 0;
const DEMO = [
  [64, 55, 48], [HO, HO, HO], [64, HO, HO], [HO, HO, HO], [65, 60, HO], [HO, HO, HO], [67, HO, HO], [HO, HO, HO],
  [67, 59, 43], [HO, HO, HO], [65, HO, HO], [HO, HO, HO], [64, 55, HO], [HO, HO, HO], [62, HO, HO], [HO, HO, HO],
  [60, 55, 48], [HO, HO, HO], [60, HO, HO], [HO, HO, HO], [62, 55, HO], [HO, HO, HO], [64, HO, HO], [HO, HO, HO],
  [64, 55, 48], [HO, HO, HO], [HO, HO, HO], [62, HO, HO], [62, 59, 43], [HO, HO, HO], [HO, HO, HO], [HO, HO, HO],
  [64, 55, 48], [HO, HO, HO], [64, HO, HO], [HO, HO, HO], [65, 60, HO], [HO, HO, HO], [67, HO, HO], [HO, HO, HO],
  [67, 59, 43], [HO, HO, HO], [65, HO, HO], [HO, HO, HO], [64, 55, HO], [HO, HO, HO], [62, HO, HO], [HO, HO, HO],
  [60, 55, 48], [HO, HO, HO], [60, HO, HO], [HO, HO, HO], [62, 55, HO], [HO, HO, HO], [64, HO, HO], [HO, HO, HO],
  [62, 59, 43], [HO, HO, HO], [HO, HO, HO], [60, HO, HO], [60, 52, 48], [HO, HO, HO], [HO, HO, HO], [HO, HO, HO],
  [RE, RE, RE],
];
const DEMO_VEL = [127, 50, 127];

export function demoSong() {
  const ROW = 0.25, GAP = 0.03;
  const events = [];
  const cur = [0, 0, 0];
  DEMO.forEach((row, r) => {
    const t = r * ROW;
    row.forEach((cell, v) => {
      if (cell === HO) return;
      if (cur[v]) events.push({ t: t - GAP, status: 0x80 | v, d0: cur[v], d1: 0 });
      cur[v] = 0;
      if (cell !== RE) {
        events.push({ t, status: 0x90 | v, d0: cell, d1: DEMO_VEL[v] });
        cur[v] = cell;
      }
    });
  });
  events.sort((a, b) => a.t - b.t);
  const names = { 0: '멜로디', 1: '알토', 2: '베이스' };
  return { events, duration: events[events.length - 1].t, info: analyze(events, names), title: '환희의 송가 (내장 데모)' };
}
