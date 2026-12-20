// MIDI 곡 재생기: 시간에 맞춰 MIDI 바이트를 send() 로 내보냄
// 백그라운드 탭에서도 박자가 밀리지 않도록 Web Worker 타이머 사용

export class Player {
  constructor(send) {
    this.send = send;
    this.song = null;
    this.playing = false;
    this.pos = 0;
    this.idx = 0;
    this.speed = 1;
    this.transpose = 0;
    this.muted = new Set();
    this.skipDrums = true;
    this.sounding = new Map();   // (채널*128 + 원래 음) → 실제로 보낸 음
    this.onchange = () => {};
    const src = 'let id=null;onmessage=e=>{clearInterval(id);id=null;if(e.data>0)id=setInterval(()=>postMessage(0),e.data)}';
    this.worker = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
    this.worker.onmessage = () => this.tick();
  }

  get position() {
    if (!this.playing) return this.pos;
    return this.startPos + ((performance.now() - this.startWall) / 1000) * this.speed;
  }
  get duration() { return this.song ? this.song.duration : 0; }

  load(song) {
    this.stop();
    this.song = song;
    this.muted.clear();
    this.onchange();
  }

  play() {
    if (!this.song || this.playing) return;
    if (this.pos >= this.song.duration) { this.pos = 0; this.idx = 0; }
    this.startWall = performance.now();
    this.startPos = this.pos;
    this.playing = true;
    this.worker.postMessage(4);
    this.onchange();
  }

  pause() {
    if (!this.playing) return;
    this.pos = this.position;
    this.playing = false;
    this.worker.postMessage(0);
    this.releaseAll();
    this.onchange();
  }

  stop() {
    this.pause();
    this.pos = 0;
    this.idx = 0;
    this.releaseAll();
    this.onchange();
  }

  seek(sec) {
    if (!this.song) return;
    const was = this.playing;
    if (was) { this.playing = false; this.worker.postMessage(0); }
    this.releaseAll();
    this.pos = Math.max(0, Math.min(sec, this.song.duration));
    const ev = this.song.events;
    let lo = 0, hi = ev.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (ev[mid].t < this.pos) lo = mid + 1; else hi = mid; }
    this.idx = lo;
    if (was) this.play(); else this.onchange();
  }

  setSpeed(s) {
    if (this.playing) { this.startPos = this.position; this.startWall = performance.now(); }
    this.speed = s;
  }

  setTranspose(t) {
    this.transpose = t;   // 이미 울리는 음은 원래 보낸 음으로 끔
  }

  setMuted(ch, muted) {
    if (muted) {
      this.muted.add(ch);
      for (const [key, n] of [...this.sounding]) {
        if (key >> 7 === ch) { this.send([0x80 | ch, n, 0]); this.sounding.delete(key); }
      }
    } else {
      this.muted.delete(ch);
    }
  }

  allowed(ch) {
    if (this.skipDrums && ch === 9) return false;
    return !this.muted.has(ch);
  }

  tick() {
    if (!this.playing) return;
    const now = this.position;
    const ev = this.song.events;
    while (this.idx < ev.length && ev[this.idx].t <= now) this.emit(ev[this.idx++]);
    if (this.idx >= ev.length) {
      this.playing = false;
      this.worker.postMessage(0);
      this.pos = this.song.duration;
      this.releaseAll();
      this.onchange();
    }
  }

  emit(e) {
    const type = e.status & 0xf0, ch = e.status & 0x0f, key = ch * 128 + e.d0;
    if (type === 0x90 && e.d1 > 0) {
      if (!this.allowed(ch)) return;
      const n = e.d0 + this.transpose;
      if (n < 0 || n > 127) return;
      this.sounding.set(key, n);
      this.send([0x90 | ch, n, e.d1]);
    } else if (type === 0x80 || type === 0x90) {
      if (!this.sounding.has(key)) return;
      this.send([0x80 | ch, this.sounding.get(key), 0]);
      this.sounding.delete(key);
    } else if (type === 0xe0) {
      if (this.allowed(ch)) this.send([e.status, e.d0, e.d1]);
    } else if (type === 0xb0 && (e.d0 === 120 || e.d0 === 121 || e.d0 === 123)) {
      this.send([e.status, e.d0, e.d1]);
      if (e.d0 !== 121) for (const k of [...this.sounding.keys()]) if (k >> 7 === ch) this.sounding.delete(k);
    }
  }

  releaseAll() {
    for (const [key, n] of this.sounding) this.send([0x80 | (key >> 7), n, 0]);
    this.sounding.clear();
  }
}
