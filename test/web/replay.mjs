// test/host/replay.cpp 와 같은 명령을 자바스크립트 할당기에 넣고 같은 형식으로 출력
//   node replay.mjs mega|uno < ops.txt
import fs from 'fs';
import { Allocator, PRESETS } from '../../docs/app/js/allocator.js';

const a = new Allocator(PRESETS[process.argv[2] || 'mega']);
const tok = fs.readFileSync(0, 'utf8').split(/\s+/).filter(Boolean);
const out = [];
for (let i = 0; i < tok.length; ) {
  const cmd = tok[i++];
  const num = () => Number(tok[i++]);
  if (cmd === 'on') a.message(0x90 | num(), num(), num());
  else if (cmd === 'off') a.message(0x80 | num(), num(), 0);
  else if (cmd === 'bend') a.pitchBend(num(), num());
  else if (cmd === 'cc') a.message(0xb0 | num(), num(), 0);
  else if (cmd === 'all') a.allNotesOff();
  out.push(a.state().map((s) => (s ? `${s.note}:${s.ch}:${s.slot}` : '-')).join(' '));
}
process.stdout.write(out.join('\n') + '\n');
