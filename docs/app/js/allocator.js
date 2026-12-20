// 펌웨어(stepper_orchestra.ino)의 보이스 할당 로직을 그대로 옮긴 것.
// 장치 없이 시뮬레이션할 때, 그리고 장치가 상태를 보내지 않을 때 화면 표시에 사용.
// 펌웨어를 고치면 이 파일도 같이 고치고 test/crosscheck.sh 로 결과가 같은지 확인할 것.

export const GROUP_MELODY = 0;
export const GROUP_BASS = 1;

export const PRESETS = {
  mega: {
    numMotors: 8,
    groups: [0, 0, 0, 0, 1, 1, 1, 1],
    unisonMax: 2,
    splitNote: 55,
    noteMin: 36,
    noteMax: 84,
    velocityUnison: true,
  },
  uno: {
    numMotors: 4,
    groups: [0, 0, 0, 0],
    unisonMax: 2,
    splitNote: 0,
    noteMin: 36,
    noteMax: 84,
    velocityUnison: true,
  },
};

export function foldNote(n, min, max) {
  while (n < min) n += 12;
  while (n > max) n -= 12;
  return n;
}

export function noteHz(note, bend, cfg) {
  const semis = foldNote(note, cfg.noteMin, cfg.noteMax) - 69 + (bend / 8192) * 2;
  return 440 * Math.pow(2, semis / 12);
}

export class Allocator {
  constructor(cfg) {
    this.cfg = { bassChannelMask: 0, ...cfg };
    this.useSplit = this.cfg.splitNote > 0 && this.cfg.groups.some((g) => g !== this.cfg.groups[0]);
    const n = this.cfg.numMotors;
    this.motors = Array.from({ length: n }, () => ({ slot: -1, stamp: 0 }));
    this.slots = Array.from({ length: n }, () => ({ active: false, ch: 0, note: 0, want: 1, group: 0, stamp: 0 }));
    this.bend = new Array(16).fill(0);
    this.stamp = 0;
  }

  // ---- 내부 도우미 (펌웨어와 같은 순서·같은 비교) ----
  count(s) {
    let n = 0;
    for (const m of this.motors) n += m.slot === s ? 1 : 0;
    return n;
  }
  findFree(group, any) {
    let best = -1;
    this.motors.forEach((m, i) => {
      if (m.slot >= 0) return;
      if (!any && this.cfg.groups[i] !== group) return;
      if (best < 0 || m.stamp < this.motors[best].stamp) best = i;
    });
    return best;
  }
  attach(m, s) {
    this.motors[m].slot = s;
    this.motors[m].stamp = ++this.stamp;
  }
  detach(m) {
    this.motors[m].slot = -1;
    this.motors[m].stamp = ++this.stamp;
  }
  stealUnison(group, any) {
    let bestM = -1;
    let bestStamp = Infinity;
    this.motors.forEach((m, i) => {
      const s = m.slot;
      if (s < 0) return;
      if (!any && this.cfg.groups[i] !== group) return;
      if (this.count(s) < 2) return;
      if (this.slots[s].stamp < bestStamp) {
        bestStamp = this.slots[s].stamp;
        bestM = i;
      }
    });
    if (bestM >= 0) this.detach(bestM);
    return bestM;
  }
  releaseSlot(s) {
    this.motors.forEach((m, i) => {
      if (m.slot === s) this.detach(i);
    });
    this.slots[s].active = false;
  }
  oldestSlot(except) {
    let best = -1;
    this.slots.forEach((sl, s) => {
      if (!sl.active || s === except) return;
      if (best < 0 || sl.stamp < this.slots[best].stamp) best = s;
    });
    return best;
  }
  fill(s) {
    while (this.count(s) < this.slots[s].want) {
      let m = this.findFree(this.slots[s].group, false);
      if (m < 0) m = this.findFree(this.slots[s].group, true);
      if (m < 0) break;
      this.attach(m, s);
    }
  }
  trim(s) {
    while (this.count(s) > this.slots[s].want) {
      let newest = -1;
      this.motors.forEach((m, i) => {
        if (m.slot === s && (newest < 0 || m.stamp > this.motors[newest].stamp)) newest = i;
      });
      this.detach(newest);
    }
  }
  borrowedExtra(group, except) {
    for (let k = 0; k < this.motors.length; k++) {
      const t = this.motors[k].slot;
      if (t < 0 || t === except || this.cfg.groups[k] !== group) continue;
      if (this.slots[t].group !== group && this.count(t) >= 2) return k;
    }
    return -1;
  }
  rehome() {
    if (!this.useSplit) return;
    for (let m = 0; m < this.motors.length; m++) {
      const s = this.motors[m].slot;
      if (s < 0 || this.cfg.groups[m] === this.slots[s].group) continue;
      let to = this.findFree(this.slots[s].group, false);
      if (to < 0) {
        to = this.borrowedExtra(this.slots[s].group, s);
        if (to < 0) continue;
        this.detach(to);
      }
      this.attach(to, s);
      this.detach(m);
    }
  }
  redistribute() {
    this.rehome();
    const used = new Array(this.slots.length).fill(false);
    for (;;) {
      let pick = -1;
      this.slots.forEach((sl, s) => {
        if (!sl.active || used[s]) return;
        if (pick < 0 || sl.stamp > this.slots[pick].stamp) pick = s;
      });
      if (pick < 0) return;
      used[pick] = true;
      this.fill(pick);
    }
  }
  groupFor(ch, note) {
    if (!this.useSplit) return GROUP_MELODY;
    if (this.cfg.bassChannelMask & (1 << ch)) return GROUP_BASS;
    return note < this.cfg.splitNote ? GROUP_BASS : GROUP_MELODY;
  }
  wantFor(vel) {
    const u = this.cfg.unisonMax;
    if (!this.cfg.velocityUnison) return u;
    return Math.min(u, 1 + Math.floor((vel * u) / 128));
  }

  // ---- MIDI 동작 ----
  noteOn(ch, note, vel) {
    for (let s = 0; s < this.slots.length; s++) {
      const sl = this.slots[s];
      if (sl.active && sl.ch === ch && sl.note === note) {
        sl.want = this.wantFor(vel);
        sl.stamp = ++this.stamp;
        this.trim(s);
        this.redistribute();
        return;
      }
    }
    let s = this.slots.findIndex((sl) => !sl.active);
    if (s < 0) {
      s = this.oldestSlot(-1);
      this.releaseSlot(s);
    }
    const g = this.groupFor(ch, note);
    Object.assign(this.slots[s], { active: true, ch, note, want: this.wantFor(vel), group: g, stamp: ++this.stamp });

    let m = this.findFree(g, false);
    if (m < 0) m = this.stealUnison(g, false);
    if (m < 0) m = this.findFree(g, true);
    if (m < 0) m = this.stealUnison(g, true);
    if (m < 0) {
      const o = this.oldestSlot(s);
      if (o >= 0) {
        this.releaseSlot(o);
        m = this.findFree(g, false);
        if (m < 0) m = this.findFree(g, true);
      }
    }
    if (m < 0) {
      this.slots[s].active = false;
      return;
    }
    this.attach(m, s);
    this.redistribute();
  }
  noteOff(ch, note) {
    let changed = false;
    this.slots.forEach((sl, s) => {
      if (sl.active && sl.ch === ch && sl.note === note) {
        this.releaseSlot(s);
        changed = true;
      }
    });
    if (changed) this.redistribute();
  }
  channelNotesOff(ch) {
    this.slots.forEach((sl, s) => {
      if (sl.active && sl.ch === ch) this.releaseSlot(s);
    });
    this.redistribute();
  }
  allNotesOff() {
    this.slots.forEach((sl, s) => {
      if (sl.active) this.releaseSlot(s);
    });
  }
  pitchBend(ch, value) {
    this.bend[ch] = value;
  }
  // 표준 MIDI 바이트 처리 (펌웨어 handleMessage 와 같음)
  message(status, d0 = 0, d1 = 0) {
    const type = status & 0xf0;
    const ch = status & 0x0f;
    if (type === 0x90) d1 === 0 ? this.noteOff(ch, d0) : this.noteOn(ch, d0, d1);
    else if (type === 0x80) this.noteOff(ch, d0);
    else if (type === 0xb0) {
      if (d0 === 120 || d0 === 123) this.channelNotesOff(ch);
      else if (d0 === 121) this.pitchBend(ch, 0);
    } else if (type === 0xe0) this.pitchBend(ch, ((d1 << 7) | d0) - 8192);
  }

  // 화면용 상태: 모터마다 {note, ch, slot} 또는 null
  state() {
    return this.motors.map((m) => (m.slot < 0 ? null : { note: this.slots[m.slot].note, ch: this.slots[m.slot].ch, slot: m.slot }));
  }
}
