#!/usr/bin/env bash
# 펌웨어(C)와 웹 앱(자바스크립트)의 보이스 할당 결과가 완전히 같은지 무작위 명령으로 비교
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
python3 - "$tmp/ops.txt" <<'PY'
import random, sys
random.seed(7)
ops = []
for _ in range(30000):
    r = random.random(); ch = random.randrange(4); note = random.randrange(30, 100)
    if r < 0.5: ops.append(f"on {ch} {note} {random.randrange(1,128)}")
    elif r < 0.9: ops.append(f"off {ch} {note}")
    elif r < 0.95: ops.append(f"cc {ch} {random.choice([120,121,123])}")
    elif r < 0.99: ops.append(f"bend {ch} {random.randrange(-8192,8192)}")
    else: ops.append("all")
open(sys.argv[1], "w").write("\n".join(ops) + "\n")
PY
for cfg in uno mega; do
  def=""; [ "$cfg" = mega ] && def="-D__AVR_ATmega2560__"
  g++ -O2 -std=c++17 -I host/stubs $def host/replay.cpp -o "$tmp/replay_$cfg"
  "$tmp/replay_$cfg" < "$tmp/ops.txt" > "$tmp/c_$cfg.txt"
  node web/replay.mjs "$cfg" < "$tmp/ops.txt" > "$tmp/js_$cfg.txt"
  if cmp -s "$tmp/c_$cfg.txt" "$tmp/js_$cfg.txt"; then
    echo "$cfg: 같음 ($(wc -l < "$tmp/c_$cfg.txt") 단계)"
  else
    echo "$cfg: 다름!"; diff "$tmp/c_$cfg.txt" "$tmp/js_$cfg.txt" | head -5; exit 1
  fi
done
rm -rf "$tmp"
