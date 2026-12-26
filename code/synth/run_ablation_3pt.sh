#!/usr/bin/env bash
set -euo pipefail
XS="$HOME/xs-env/XiangShan"
PARAM="$XS/src/main/scala/xiangshan/Parameters.scala"
OUT="$HOME/vdot-finals/out"

restore() {
  sed -i 's/hasVdot: Boolean = false/hasVdot: Boolean = true/' "$PARAM"
  sed -i 's/hasVdotExt: Boolean = false/hasVdotExt: Boolean = true/' "$PARAM"
}
trap restore EXIT

# Point 3: finals_v4 (already generated in build/rtl)
bash "$HOME/vdot-finals/synth/run_ppa_45nm.sh" finals_v4 "$XS/build/rtl"

# Point 2: contest_min (hasVdot=true, hasVdotExt=false)
sed -i 's/hasVdotExt: Boolean = true/hasVdotExt: Boolean = false/' "$PARAM"
cd "$XS"
[ -f "$HOME/xs-env/env.sh" ] && source "$HOME/xs-env/env.sh"
export NOOP_HOME="$XS"
export NEMU_HOME="$HOME/xs-env/NEMU"
make verilog JVM_XMX=16G > /tmp/verilog-contest-min.log 2>&1
cp -f build/rtl/VIMacU.sv "$OUT/VIMacU-contest-min.sv"
bash "$HOME/vdot-finals/synth/run_ppa_45nm.sh" contest_min "$XS/build/rtl"

# Point 1: baseline (hasVdot=false, hasVdotExt=false)
sed -i 's/hasVdot: Boolean = true/hasVdot: Boolean = false/' "$PARAM"
make verilog JVM_XMX=16G > /tmp/verilog-baseline.log 2>&1
cp -f build/rtl/VIMacU.sv "$OUT/VIMacU-baseline.sv"
bash "$HOME/vdot-finals/synth/run_ppa_45nm.sh" baseline "$XS/build/rtl"

echo "=== 3-POINT 45nm PPA ABLATION SUMMARY ==="
cat "$OUT/ppa_summary_baseline.txt" "$OUT/ppa_summary_contest_min.txt" "$OUT/ppa_summary_finals_v4.txt"
