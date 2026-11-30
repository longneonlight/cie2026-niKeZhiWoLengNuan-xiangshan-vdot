#!/usr/bin/env bash
# run_c.sh -- C 组: 等 trace 构建落地, 在 vdot 内核真正执行的拍窗里抓波形
#   用法: B=.. E=.. run_c.sh      (默认窗口见下)
set -u
OUT="$HOME/vdot-reuse/out/new-rtl"
EMU=/tmp/xs-vdotonly/build/emu
TRACELOG=/tmp/xs-vdotonly-trace.log
STUB="$HOME/cie2026-vdot-repo/tests/flash/stub.bin"
PROG="$OUT/b-progs/wm-vdot-800.bin"
CYC=${CYC:-9400}
B=${B:-9000}
E=${E:-9200}
DEADLINE=$(( $(date +%s) + ${WAIT:-5400} ))

echo "[$(date -Iseconds)] 等 trace 构建: 需要 $TRACELOG 出现 'make 结束' 且 $EMU 可执行"
while :; do
  if grep -q "make 结束" "$TRACELOG" 2>/dev/null && [ -x "$EMU" ]; then
    echo "[$(date -Iseconds)] 构建结束: $(grep 'make 结束' "$TRACELOG" | tail -1)"; break
  fi
  if [ "$(date +%s)" -ge "$DEADLINE" ]; then
    echo "[$(date -Iseconds)] TIMEOUT 等待 trace 构建"; tail -2 "$TRACELOG"; exit 2
  fi
  sleep 30
done

ls -l "$EMU"
echo "--- dump-wave 选项自检 ---"
if "$EMU" --help 2>&1 | grep -q -- "--dump-wave"; then echo "OK: --dump-wave 存在"; else echo "FAIL: 无 --dump-wave"; exit 3; fi

LOG="$OUT/wave-vdot-800.log"
VCD="$OUT/wave-vdot-800.vcd"
rm -f "$VCD"
{
  echo "# C-group waveform capture -- delivery RTL (vdot-only, trace build)"
  echo "# emu        : $EMU"
  echo "# emu sha256 : $(sha256sum "$EMU" | cut -d' ' -f1)"
  echo "# prog       : $PROG"
  echo "# vdot kernel: 0x80000078..0x80000cf4 (800 条 vdot.vv 直线块)"
  echo "# cmd        : $EMU -i $PROG -F $STUB --no-diff -C $CYC -b $B -e $E --dump-wave --wave-path=$VCD"
  echo "# date       : $(date -Iseconds)"
  echo "#---------------------------------------------------------"
} > "$LOG"
timeout 3600 nice -n 5 "$EMU" -i "$PROG" -F "$STUB" --no-diff -C "$CYC" -b "$B" -e "$E" \
  --dump-wave --wave-path="$VCD" >> "$LOG" 2>&1
echo "# exit=$?" >> "$LOG"

echo "--- 结果 ---"
if [ -s "$VCD" ]; then
  echo "VCD OK: $(stat -c%s "$VCD") B  ($(du -h "$VCD" | cut -f1))"
  echo "VCD 头 12 行:"; head -12 "$VCD"
  echo "--- 含 vdot/VIMacU 相关 scope 的行 ---"
  grep -nE "VIMacU|vdot" "$VCD" | head -15
  echo "--- 信号总量 ---"
  echo "var 声明数: $(grep -c '^\$var' "$VCD")"
  gzip -9 -c "$VCD" > "$VCD.gz" && echo "gz: $(stat -c%s "$VCD.gz") B"
else
  echo "FAIL: 没有产出 VCD (该构建仍未编 --trace)"
fi
echo "[$(date -Iseconds)] C done"
