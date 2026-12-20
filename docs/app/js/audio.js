// 소리 미리듣기: 모터마다 사각파 하나 (스테퍼모터의 "지잉" 소리와 비슷)
// 장치 없이 시뮬레이션할 때 들어 보는 용도

export class Preview {
  constructor() {
    this.ctx = null;
    this.voices = [];
    this.enabled = false;
  }

  setEnabled(on, numMotors) {
    this.enabled = on;
    if (on && !this.ctx) {
      this.ctx = new (window.AudioContext || window.webkitAudioContext)();
      this.master = this.ctx.createGain();
      this.master.gain.value = 0.22;
      const lp = this.ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.value = 2600;
      this.master.connect(lp).connect(this.ctx.destination);
    }
    if (on) {
      this.ctx.resume();
      this.ensure(numMotors);
    } else {
      this.silence();
    }
  }

  ensure(n) {
    while (this.voices.length < n) {
      const osc = this.ctx.createOscillator();
      osc.type = 'square';
      osc.frequency.value = 110;
      const g = this.ctx.createGain();
      g.gain.value = 0;
      osc.connect(g).connect(this.master);
      osc.start();
      this.voices.push({ osc, g, on: false });
    }
  }

  // hz: 모터마다 주파수 (0 = 쉼)
  update(hz) {
    if (!this.enabled || !this.ctx) return;
    this.ensure(hz.length);
    const t = this.ctx.currentTime;
    this.voices.forEach((v, i) => {
      const f = hz[i] || 0;
      if (f > 0) {
        v.osc.frequency.setTargetAtTime(f, t, 0.003);
        if (!v.on) v.g.gain.setTargetAtTime(0.09, t, 0.004);
        v.on = true;
      } else if (v.on) {
        v.g.gain.setTargetAtTime(0, t, 0.01);
        v.on = false;
      }
    });
  }

  silence() {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    for (const v of this.voices) { v.g.gain.setTargetAtTime(0, t, 0.01); v.on = false; }
  }
}
