#!/usr/bin/env bash
# run_b.sh -- B 组：wave_min.c 最小单块, N=0/100/200/400/800
# baseline = 出货版 emu.shipped ; vdot = 交付版 notrace emu
# D= 是 guest mcycle 差值 => 与主机负载无关, 可与其他任务共存
set -u
OUT="$HOME/vdot-reuse/out/new-rtl"
STUB="$HOME/cie2026-vdot-repo/tests/flash/stub.bin"
EMU_BASE="$HOME/xs-env/XiangShan/build/emu.shipped"
EMU_VDOT="${EMU_VDOT:-/tmp/vdotonly-emu-notrace}"
CAP="${CAP:-25000}"
RES="$OUT/minsweep.raw.txt"

one() {
  side=$1; N=$2; tag=$3
  if [ "$side" = vdot ]; then E="$EMU_VDOT"; else E="$EMU_BASE"; fi
  bin="$OUT/b-progs/wm-$side-$N.bin"
  log="$OUT/minsweep-logs/$side-$N$tag.log"
  {
    echo "# B-group min-sweep (minimal single block, wave_min.c)"
    echo "# side     : $side"
    echo "# N (NBLK) : $N"
    echo "# emu      : $E"
    echo "# emu sha256: $(sha256sum "$E" | cut -d' ' -f1)"
    echo "# bin      : $bin  sha256=$(sha256sum "$bin" | cut -d' ' -f1)"
    echo "# stub     : $STUB"
    echo "# cmd      : $E -i $bin -F $STUB --no-diff -C $CAP"
    echo "# date     : $(date -Iseconds)"
    echo "# host     : $(hostname)"
    echo "# loadavg  : $(cat /proc/loadavg)"
    echo "#---------------------------------------------------------"
  } > "$log"
  timeout 5400 nice -n 15 "$E" -i "$bin" -F "$STUB" --no-diff -C "$CAP" >> "$log" 2>&1
  rc=$?
  echo "# exit=$rc" >> "$log"
  d=$(grep -oE 'D=[0-9]+' "$log" | tail -1 | cut -d= -f2)
  echo "side=$side N=$N tag=$tag rc=$rc D=${d:-MISSING} $(date -Iseconds)" | tee -a "$RES"
}

: > "$RES"

echo "### wave1 $(date -Iseconds)"
one base 0   "" & one vdot 0   "" &
one base 100 "" & one vdot 100 "" &
wait
echo "### wave2 $(date -Iseconds)"
one base 200 "" & one vdot 200 "" &
one base 400 "" & one vdot 400 "" &
wait
echo "### wave3 $(date -Iseconds)"
one base 800 "" & one vdot 800 "" &
one base 800 ".rerun" & one vdot 800 ".rerun" &
wait
echo "B_ALL_DONE $(date -Iseconds)"
