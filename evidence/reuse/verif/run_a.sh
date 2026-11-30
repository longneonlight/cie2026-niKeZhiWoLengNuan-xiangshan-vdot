#!/usr/bin/env bash
# run_a.sh -- A 组：交付版(vdot-only) RTL 上的功能证据，全部带 --diff
#
# 注意：脚本里的 tests/hello/vdot_basic.bin / vdot_illegal.bin / vdot_vstart.bin **不入库**，
#       它们由 tests/vdot/*.c 编译而来，跑之前先生成：
#         CC=riscv64-linux-gnu-gcc; OC=riscv64-linux-gnu-objcopy
#         for t in vdot_basic_tests vdot_illegal_tests vdot_vstart_test; do
#           $CC -march=rv64gcv -mabi=lp64d -nostdlib -nostartfiles -ffreestanding -O2 \
#               -fno-pic -fno-pie -mcmodel=medany -T tests/hello/link.ld \
#               tests/vdot/$t.c -o /tmp/$t.elf && $OC -O binary /tmp/$t.elf /tmp/$t.bin
#         done
#       再把三个 .bin 放到 tests/hello/ 下（或改 run() 里的路径）。
set -u
OUT="$HOME/vdot-reuse/out/new-rtl"
EMU=${EMU:-/tmp/vdotonly-emu-notrace}
STUB="$HOME/cie2026-vdot-repo/tests/flash/stub.bin"
REF="$HOME/xs-env/NEMU/build/riscv64-nemu-interpreter-so"
CYC=${CYC:-300000}
EMU_SHA=$(sha256sum "$EMU" | cut -d' ' -f1)

run() {
  name=$1; prog=$2
  log="$OUT/$name-diff.log"
  {
    echo "# A-group functional evidence (difftest) -- delivery RTL, vdot-only build"
    echo "# test       : $name"
    echo "# emu        : $EMU"
    echo "# emu sha256 : $EMU_SHA"
    echo "# emu note   : bit-identical (same BuildID) to /tmp/xs-vdotonly/build/emu @ 2026-11-30 18:12"
    echo "# prog       : $prog"
    echo "# prog sha256: $(sha256sum "$prog" | cut -d' ' -f1)"
    echo "# ref        : $REF"
    echo "# stub       : $STUB"
    echo "# cmd        : $EMU -i $prog -F $STUB --diff $REF -C $CYC"
    echo "# date       : $(date -Iseconds)"
    echo "# host       : $(hostname)"
    echo "#---------------------------------------------------------"
  } > "$log"
  timeout 7200 nice -n 15 "$EMU" -i "$prog" -F "$STUB" --diff "$REF" -C "$CYC" >> "$log" 2>&1
  rc=$?
  echo "# exit=$rc" >> "$log"
  echo "[done] $name rc=$rc $(date -Iseconds)"
}

run vdot-basic   "$HOME/cie2026-vdot-repo/tests/hello/vdot_basic.bin" &
run vdot-illegal "$HOME/cie2026-vdot-repo/tests/hello/vdot_illegal.bin" &
run vdot-vstart  "$HOME/cie2026-vdot-repo/tests/hello/vdot_vstart.bin" &
run vdot-random  "$OUT/progs/vdot_random.bin" &
run_rc=0
wait || run_rc=$?
echo "ALL_A_DONE $(date -Iseconds)"
