// 무대 그림: 울림통을 위에서 본 모습 그대로 모터를 배치하고 연주 상태를 표시
import { noteName } from './midifile.js';

// 시제품 3D 모델(docs/prototype/scene.js)과 같은 위치 (상판 위 mm, [가로, 앞에서부터 깊이])
const BOX_W = 500, BOX_D = 360;
const LAYOUTS = {
  bass: { title: '베이스 울림통', sub: '공명 ≈ 80 Hz', motors: [[150, 110], [320, 110], [180, 250], [350, 250]], hole: [390, 180], holeD: 70, wood: ['#e7c896', '#d7b27a'] },
  melody: { title: '멜로디 울림통', sub: '공명 ≈ 170 Hz', motors: [[350, 110], [180, 110], [320, 250], [150, 250]], hole: [110, 180], holeD: 80, wood: ['#f3e2bb', '#e5cf9f'] },
  single: { title: '울림통', sub: '공명 ≈ 100 Hz', motors: [[150, 110], [320, 110], [180, 250], [350, 250]], hole: [390, 180], holeD: 80, wood: ['#e7c896', '#d7b27a'] },
};

export function noteColor(note, alpha = 1, light = 58) {
  const hue = (note % 12) * 30 + 10;
  return `hsla(${hue}, 85%, ${light}%, ${alpha})`;
}

export class Stage {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.angles = [];
    this.setConfig({ numMotors: 8, groups: [0, 0, 0, 0, 1, 1, 1, 1] });
  }

  setConfig(cfg) {
    this.cfg = cfg;
    const bass = [], melody = [];
    cfg.groups.forEach((g, i) => (g === 1 ? bass : melody).push(i));
    this.boxes = bass.length
      ? [{ layout: LAYOUTS.bass, motors: bass }, { layout: LAYOUTS.melody, motors: melody }]
      : [{ layout: LAYOUTS.single, motors: melody }];
    this.angles = new Array(cfg.numMotors).fill(0);
    this.resize();
  }

  resize() {
    const dpr = window.devicePixelRatio || 1;
    const w = this.canvas.clientWidth;
    const n = this.boxes.length;
    const gap = 28, pad = 18, head = 34;
    const boxW = Math.min(560, (w - pad * 2 - gap * (n - 1)) / n);
    const boxH = (boxW * BOX_D) / BOX_W;
    const h = Math.round(boxH + head + pad * 2 + 6);
    this.canvas.style.height = `${h}px`;
    this.canvas.width = Math.round(w * dpr);
    this.canvas.height = Math.round(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const total = boxW * n + gap * (n - 1);
    const x0 = (w - total) / 2;
    this.geom = { boxW, boxH, head, pad, k: boxW / BOX_W, x0, gap, w, h };
  }

  // motors: [{note, ch, slot, hz}|null], dt: 초
  draw(motors, dt, time) {
    const { ctx } = this;
    const g = this.geom;
    ctx.clearRect(0, 0, g.w, g.h);

    const pos = [];
    this.boxes.forEach((box, bi) => {
      const bx = g.x0 + bi * (g.boxW + g.gap);
      const by = g.pad + g.head;
      this.drawBox(box, bx, by, motors);
      box.motors.forEach((m, j) => {
        const [mx, md] = box.layout.motors[j] || [250, 180];
        pos[m] = { x: bx + mx * g.k, y: by + (BOX_D - md) * g.k };
      });
    });

    // 회전 각도 (실제 회전 속도: 1.8° 모터 풀스텝 → 200스텝/회전)
    motors.forEach((s, m) => {
      if (s) this.angles[m] = (this.angles[m] + (2 * Math.PI * s.hz * dt) / 200) % (2 * Math.PI);
    });

    // 같은 음을 함께 내는 모터끼리 연결선
    const bySlot = new Map();
    motors.forEach((s, m) => {
      if (!s) return;
      if (!bySlot.has(s.slot)) bySlot.set(s.slot, []);
      bySlot.get(s.slot).push(m);
    });
    for (const list of bySlot.values()) {
      if (list.length < 2) continue;
      const note = motors[list[0]].note;
      for (let i = 1; i < list.length; i++) this.drawLink(pos[list[0]], pos[list[i]], note, list.length, time);
    }

    motors.forEach((s, m) => { if (pos[m]) this.drawMotor(m, pos[m], s, time); });
  }

  drawBox(box, x, y, motors) {
    const { ctx } = this;
    const g = this.geom;
    const L = box.layout;
    const used = box.motors.filter((m) => motors[m]).length;

    ctx.fillStyle = '#e8e4dc';
    ctx.font = '700 15px "Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign = 'left';
    ctx.fillText(L.title, x, y - 12);
    const tw = ctx.measureText(L.title).width;
    ctx.font = '400 12px "Noto Sans KR", sans-serif';
    ctx.fillStyle = '#9aa1a9';
    ctx.fillText(`${L.sub} · 모터 ${box.motors[0]}–${box.motors[box.motors.length - 1]}`, x + tw + 10, y - 12);
    ctx.textAlign = 'right';
    ctx.fillStyle = used ? '#ffd27a' : '#7d848c';
    ctx.font = '600 12px "Noto Sans KR", sans-serif';
    ctx.fillText(`${used} / ${box.motors.length} 연주 중`, x + g.boxW, y - 12);

    // 프레임 + 상판
    ctx.fillStyle = '#8f969e';
    roundRect(ctx, x - 6, y - 6, g.boxW + 12, g.boxH + 12, 6);
    ctx.fill();
    const grad = ctx.createLinearGradient(x, y, x + g.boxW, y + g.boxH);
    grad.addColorStop(0, L.wood[0]);
    grad.addColorStop(1, L.wood[1]);
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, g.boxW, g.boxH);
    // 나뭇결
    ctx.strokeStyle = 'rgba(120, 80, 30, 0.07)';
    ctx.lineWidth = 1;
    for (let i = 1; i < 14; i++) {
      ctx.beginPath();
      const yy = y + (g.boxH * i) / 14;
      ctx.moveTo(x, yy);
      ctx.bezierCurveTo(x + g.boxW * 0.3, yy - 4, x + g.boxW * 0.6, yy + 4, x + g.boxW, yy);
      ctx.stroke();
    }
    // 볼트
    ctx.fillStyle = 'rgba(70, 70, 70, 0.55)';
    for (let i = 0; i < 8; i++) {
      const bx = x + (15 + (i * 470) / 7) * g.k;
      dot(ctx, bx, y + 15 * g.k, 2.2);
      dot(ctx, bx, y + g.boxH - 15 * g.k, 2.2);
    }
    for (let i = 1; i < 5; i++) {
      const by = y + (15 + (i * 330) / 5) * g.k;
      dot(ctx, x + 15 * g.k, by, 2.2);
      dot(ctx, x + g.boxW - 15 * g.k, by, 2.2);
    }
    // 사운드홀
    const hx = x + L.hole[0] * g.k, hy = y + (BOX_D - L.hole[1]) * g.k, hr = (L.holeD / 2) * g.k;
    ctx.fillStyle = '#5a3b22';
    dot(ctx, hx, hy, hr + 5);
    ctx.fillStyle = '#140e09';
    dot(ctx, hx, hy, hr);
    // 앞쪽 표시
    ctx.fillStyle = 'rgba(60, 40, 20, 0.45)';
    ctx.font = '500 10px "Noto Sans KR", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('▼ 청중 쪽', x + g.boxW / 2, y + g.boxH - 4);
  }

  drawLink(a, b, note, count, time) {
    if (!a || !b) return;
    const { ctx } = this;
    ctx.save();
    ctx.strokeStyle = noteColor(note, 0.9, 62);
    ctx.lineWidth = 3;
    ctx.setLineDash([7, 6]);
    ctx.lineDashOffset = -time * 30;
    ctx.beginPath();
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2 - 26;
    ctx.moveTo(a.x, a.y);
    ctx.quadraticCurveTo(mx, my, b.x, b.y);
    ctx.stroke();
    ctx.setLineDash([]);
    const px = (a.x + 2 * mx + b.x) / 4, py = (a.y + 2 * my + b.y) / 4;
    ctx.fillStyle = noteColor(note, 1, 45);
    roundRect(ctx, px - 17, py - 10, 34, 20, 10);
    ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.font = '700 12px "Noto Sans KR", sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`×${count}`, px, py + 0.5);
    ctx.restore();
  }

  drawMotor(m, p, s, time) {
    const { ctx } = this;
    const k = this.geom.k;
    const bw = 120 * k, bh = 30 * k, ms = 42 * k;

    // 나무 브리지 30 x 30 x 120
    ctx.fillStyle = '#9a6538';
    roundRect(ctx, p.x - bw / 2, p.y - bh / 2, bw, bh, 2);
    ctx.fill();
    ctx.fillStyle = '#7d4f2b';
    ctx.fillRect(p.x - bw / 2 + 3, p.y - 1, bw - 6, 2);

    // 진동 링
    let jx = 0, jy = 0;
    if (s) {
      const pulse = 0.5 + 0.5 * Math.sin(time * Math.min(60, 8 + s.hz / 15));
      const r = ms * 0.75 + 6 + pulse * 7;
      const glow = ctx.createRadialGradient(p.x, p.y, ms * 0.4, p.x, p.y, r + 10);
      glow.addColorStop(0, noteColor(s.note, 0.55));
      glow.addColorStop(1, noteColor(s.note, 0));
      ctx.fillStyle = glow;
      dot(ctx, p.x, p.y, r + 10);
      ctx.strokeStyle = noteColor(s.note, 0.9);
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
      ctx.stroke();
      const amp = 0.9;
      jx = Math.sin(time * 97 + m) * amp;
      jy = Math.cos(time * 83 + m * 2) * amp;
    }

    // 모터 몸체
    const x = p.x + jx, y = p.y + jy;
    ctx.fillStyle = s ? '#2b2f35' : '#33373d';
    roundRect(ctx, x - ms / 2, y - ms / 2, ms, ms, 4);
    ctx.fill();
    ctx.strokeStyle = s ? noteColor(s.note, 1, 65) : '#55595f';
    ctx.lineWidth = 1.5;
    ctx.stroke();
    // 회전 표시
    const rr = ms * 0.32;
    ctx.fillStyle = '#4a4f56';
    dot(ctx, x, y, rr);
    ctx.strokeStyle = s ? '#fff' : '#8a9097';
    ctx.lineWidth = 2;
    const a = this.angles[m];
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
    ctx.stroke();
    ctx.fillStyle = s ? '#fff' : '#8a9097';
    dot(ctx, x, y, 2);

    // 모터 번호
    ctx.font = '600 10px "Noto Sans KR", sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    ctx.fillStyle = 'rgba(40, 30, 20, 0.75)';
    ctx.fillText(`M${m}`, p.x, p.y + bh / 2 + 3);

    // 음 이름 말풍선
    if (s) {
      const label = noteName(s.note);
      const sub = `${Math.round(s.hz)} Hz · CH${s.ch + 1}`;
      ctx.font = '800 16px "Noto Sans KR", sans-serif';
      const w1 = ctx.measureText(label).width;
      ctx.font = '500 10.5px "Noto Sans KR", sans-serif';
      const w2 = ctx.measureText(sub).width;
      const bwid = Math.max(w1, w2) + 16, bhgt = 38;
      const bx = p.x - bwid / 2, by = p.y - ms / 2 - bhgt - 12;
      ctx.fillStyle = noteColor(s.note, 0.96, 40);
      roundRect(ctx, bx, by, bwid, bhgt, 7);
      ctx.fill();
      ctx.beginPath();
      ctx.moveTo(p.x - 6, by + bhgt);
      ctx.lineTo(p.x + 6, by + bhgt);
      ctx.lineTo(p.x, by + bhgt + 6);
      ctx.fill();
      ctx.fillStyle = '#fff';
      ctx.textBaseline = 'alphabetic';
      ctx.font = '800 16px "Noto Sans KR", sans-serif';
      ctx.fillText(label, p.x, by + 18);
      ctx.font = '500 10.5px "Noto Sans KR", sans-serif';
      ctx.fillStyle = 'rgba(255,255,255,0.9)';
      ctx.fillText(sub, p.x, by + 32);
    }
  }
}

// 모터별 연주 기록 (피아노 롤)
export class Roll {
  constructor(canvas, seconds = 8) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.seconds = seconds;
    this.setConfig({ numMotors: 8, groups: [0, 0, 0, 0, 1, 1, 1, 1] });
  }
  setConfig(cfg) {
    this.cfg = cfg;
    this.segs = Array.from({ length: cfg.numMotors }, () => []);
    this.last = new Array(cfg.numMotors).fill(null);
    this.resize();
  }
  resize() {
    const dpr = window.devicePixelRatio || 1;
    const w = this.canvas.clientWidth;
    const lane = 22;
    const h = this.cfg.numMotors * lane + 26;
    this.canvas.style.height = `${h}px`;
    this.canvas.width = Math.round(w * dpr);
    this.canvas.height = Math.round(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.g = { w, h, lane, left: 92 };
  }
  record(motors, now) {
    motors.forEach((s, m) => {
      const prev = this.last[m];
      const same = prev && s && prev.note === s.note && prev.slot === s.slot && prev.ch === s.ch;
      if (same) return;
      const segs = this.segs[m];
      if (segs.length && segs[segs.length - 1].end == null) segs[segs.length - 1].end = now;
      if (s) segs.push({ note: s.note, start: now, end: null });
      this.last[m] = s ? { ...s } : null;
      while (segs.length && segs[0].end != null && segs[0].end < now - this.seconds - 1) segs.shift();
    });
  }
  draw(now) {
    const { ctx } = this;
    const { w, h, lane, left } = this.g;
    ctx.clearRect(0, 0, w, h);
    const plotW = w - left - 12;
    const tx = (t) => left + plotW - ((now - t) / this.seconds) * plotW;
    for (let m = 0; m < this.cfg.numMotors; m++) {
      const y = 4 + m * lane;
      ctx.fillStyle = m % 2 ? '#24282d' : '#202428';
      ctx.fillRect(left, y, plotW, lane);
      ctx.fillStyle = '#c9ced4';
      ctx.font = '600 11px "Noto Sans KR", sans-serif';
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      const grp = this.cfg.groups.some((x) => x !== this.cfg.groups[0]) ? (this.cfg.groups[m] ? '베이스' : '멜로디') : '';
      ctx.fillText(`M${m}`, 8, y + lane / 2);
      ctx.fillStyle = '#7d848c';
      ctx.font = '400 10.5px "Noto Sans KR", sans-serif';
      ctx.fillText(grp, 34, y + lane / 2);
      for (const sg of this.segs[m]) {
        const x1 = Math.max(left, tx(sg.start));
        const x2 = tx(sg.end == null ? now : sg.end);
        if (x2 < left) continue;
        ctx.fillStyle = noteColor(sg.note, 0.95);
        roundRect(ctx, x1, y + 3, Math.max(2, x2 - x1 - 1), lane - 6, 3);
        ctx.fill();
        if (x2 - x1 > 30) {
          ctx.fillStyle = 'rgba(0,0,0,0.75)';
          ctx.font = '700 10.5px "Noto Sans KR", sans-serif';
          ctx.fillText(noteName(sg.note), x1 + 4, y + lane / 2 + 0.5);
        }
      }
    }
    // 시간 눈금
    ctx.fillStyle = '#7d848c';
    ctx.font = '400 10px "Noto Sans KR", sans-serif';
    ctx.textAlign = 'center';
    for (let s = 0; s <= this.seconds; s += 2) {
      const x = left + plotW - (s / this.seconds) * plotW;
      ctx.fillText(s ? `-${s}초` : '지금', x, h - 10);
    }
    ctx.strokeStyle = '#ffd27a';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(left + plotW, 2);
    ctx.lineTo(left + plotW, h - 20);
    ctx.stroke();
  }
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
function dot(ctx, x, y, r) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fill();
}
