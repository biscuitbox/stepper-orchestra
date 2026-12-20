// Web Serial 로 아두이노와 연결 (크롬·엣지 데스크톱)
//  보내기: 표준 MIDI 바이트
//  받기  : 펌웨어 상태 알림 "#SO,..." (구성) / "@...." (모터 상태)

export class Device {
  constructor() {
    this.supported = 'serial' in navigator;
    this.port = null;
    this.writer = null;
    this.reader = null;
    this.config = null;       // 장치가 알려 준 구성
    this.state = null;        // 장치가 알려 준 모터 상태
    this.lastRx = 0;          // 마지막 상태 수신 시각
    this.onchange = () => {};
  }

  get connected() { return !!this.port; }
  // 0.5초마다 상태가 오므로 1.5초 안에 받은 적이 있으면 "실제 상태"로 표시
  get live() { return this.connected && this.state && performance.now() - this.lastRx < 1500; }

  async connect(baudRate = 115200) {
    if (!this.supported) throw new Error('이 브라우저는 Web Serial을 지원하지 않습니다 (PC의 크롬·엣지 사용)');
    const port = await navigator.serial.requestPort();
    await port.open({ baudRate });
    this.port = port;
    this.writer = port.writable.getWriter();
    this.config = null;
    this.state = null;
    this.status = '장치 준비 중… (아두이노가 재시작됩니다)';
    this.onchange();
    navigator.serial.addEventListener('disconnect', this._onDisconnect = (e) => {
      if (e.target === this.port) this.disconnect(true);
    });
    this._readLoop();
    // Uno/Mega 는 포트를 열면 리셋되므로 부트로더가 끝난 뒤 정보 요청
    setTimeout(() => this.write([0xf9]), 1800);
    setTimeout(() => {
      if (this.connected && !this.config) {
        this.status = '연결됨 (상태 알림 없음 — 이전 펌웨어이거나 다른 장치)';
        this.onchange();
      }
    }, 4000);
  }

  async _readLoop() {
    const decoder = new TextDecoder();
    let buf = '';
    try {
      this.reader = this.port.readable.getReader();
      for (;;) {
        const { value, done } = await this.reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        let nl;
        while ((nl = buf.indexOf('\n')) >= 0) {
          this._line(buf.slice(0, nl).trim());
          buf = buf.slice(nl + 1);
        }
        if (buf.length > 512) buf = '';
      }
    } catch (err) {
      if (this.connected) console.warn('serial read', err);
    } finally {
      try { this.reader && this.reader.releaseLock(); } catch {}
      this.reader = null;
    }
  }

  _line(line) {
    if (line.startsWith('#SO,')) {
      const f = line.split(',');
      const numMotors = Number(f[2]);
      const groups = [...(f[3] || '')].map(Number);
      if (!numMotors || groups.length !== numMotors) return;
      this.config = {
        numMotors,
        groups,
        unisonMax: Number(f[4]) || 1,
        splitNote: Number(f[5]) || 0,
        noteMin: Number(f[6]) || 36,
        noteMax: Number(f[7]) || 84,
        velocityUnison: f[8] !== '0',
      };
      this.status = `연결됨 · 모터 ${numMotors}개`;
      this.onchange();
    } else if (line.startsWith('@') && this.config) {
      const body = line.slice(1);
      if (body.length !== this.config.numMotors * 4) return;
      const st = [];
      for (let m = 0; m < this.config.numMotors; m++) {
        const c = body.slice(m * 4, m * 4 + 4);
        st.push(c === '----' ? null : { note: parseInt(c.slice(0, 2), 16), ch: parseInt(c[2], 16), slot: parseInt(c[3], 16) });
      }
      this.state = st;
      this.lastRx = performance.now();
    }
  }

  write(bytes) {
    if (!this.writer) return;
    this.writer.write(new Uint8Array(bytes)).catch((err) => console.warn('serial write', err));
  }

  async disconnect(lost = false) {
    const port = this.port;
    if (!port) return;
    this.port = null;
    if (this._onDisconnect) navigator.serial.removeEventListener('disconnect', this._onDisconnect);
    try { if (this.reader) await this.reader.cancel(); } catch {}
    try { if (this.writer) { this.writer.releaseLock(); } } catch {}
    this.writer = null;
    try { await port.close(); } catch {}
    this.config = null;
    this.state = null;
    this.status = lost ? '연결이 끊어졌습니다' : '연결 안 됨';
    this.onchange();
  }
}
