#!/usr/bin/env bash
# run_a_nodiff.sh -- 诊断用: illegal / vstart 两例去掉 difftest, 看 DUT 自检是否 PASS
# 目的: 区分 "RTL 行为错" 与 "NEMU 参考模型未建模 vdot 的 trap/vstart 语义"
set -u
OUT="$HOME/vdot-reuse/out/new-rtl"
EMU=${EMU:-/tmp/vdotonly-emu-notrace}
STUB="$HOME/cie2026-vdot-repo/tests/flash/stub.bin"
CYC=${CYC:-60000}
run() {
  name=$1; prog=$2
  log="$OUT/$name-nodiff.log"
  {
    echo "# A-group DIAGNOSTIC (no difftest) -- DUT self-check only"
    echo "# test       : $name"
    echo "# emu        : $EMU"
    echo "# emu sha256 : $(sha256sum "$EMU" | cut -d' ' -f1)"
    echo "# prog       : $prog"
    echo "# cmd        : $EMU -i $prog -F $STUB --no-diff -C $CYC"
    echo "# date       : $(date -Iseconds)"
    echo "#---------------------------------------------------------"
  } > "$log"
  timeout 5400 nice -n 19 "$EMU" -i "$prog" -F "$STUB" --no-diff -C "$CYC" >> "$log" 2>&1
  echo "# exit=$?" >> "$log"
  echo "[done] $name $(date -Iseconds)"
}
run vdot-illegal "$HOME/cie2026-vdot-repo/tests/hello/vdot_illegal.bin" &
run vdot-vstart  "$HOME/cie2026-vdot-repo/tests/hello/vdot_vstart.bin" &
wait
echo "DIAG_DONE $(date -Iseconds)"
