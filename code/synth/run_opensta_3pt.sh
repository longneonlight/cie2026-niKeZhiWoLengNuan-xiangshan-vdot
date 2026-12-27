#!/usr/bin/env bash
set -euo pipefail
TAG=$1
TOP_SV=$2
RTL="${3:-${NOOP_HOME:-$HOME/xs-env/XiangShan}/build/rtl}"
LIB_PDK="${NANGATE_LIB:-$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCR="$SCRIPT_DIR/abc_stime.scr"
FLATTEN="$SCRIPT_DIR/flatten_mgu.py"
OUT="${PPA_OUT:-$HOME/vdot-finals/out_sta}"
WORK="/tmp/sta_work_${TAG}"
mkdir -p "$OUT"
rm -rf "$WORK" && mkdir -p "$WORK/lib" "$WORK/top"

clean() { sed -E "s/[0-9]+'\(/\(/g" "$1" > "$2"; }
libs()  { ls "$WORK/lib"/*.sv 2>/dev/null | tr '\n' ' '; }

clean "$TOP_SV" "$WORK/top/VIMacU.sv"
clean "$RTL/Mgu.sv" "$WORK/lib/Mgu.sv"
python3 "$FLATTEN" "$WORK/lib/Mgu.sv" "$WORK/lib/Mgu_flat.sv"
rm -f "$WORK/lib/Mgu.sv"

for m in VIMac64b VecDataSplitModule VIMacSrcTypeModule; do
  [ -f "$RTL/$m.sv" ] && clean "$RTL/$m.sv" "$WORK/lib/$m.sv"
done

missing_mods() {
  yosys -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; hierarchy -check -top VIMacU" 2>&1 \
    | grep -oE "Module ..[A-Za-z0-9_]+" | sed -E "s/Module ..//" | sort -u || true
}
for i in $(seq 1 10); do
  missing=$(missing_mods)
  [ -z "$missing" ] && break
  for m in $missing; do
    [ -f "$RTL/$m.sv" ] && clean "$RTL/$m.sv" "$WORK/lib/$m.sv"
  done
done

NETLIST="$OUT/VIMacU_${TAG}_n45.v"
yosys -q -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; synth -top VIMacU -flatten; dfflibmap -liberty $LIB_PDK; abc -liberty $LIB_PDK -script $SCR; splitnets -ports; clean; write_verilog -noattr -noexpr -nohex $NETLIST; stat -liberty $LIB_PDK" \
  > "$OUT/yosys_sta_${TAG}.log" 2>&1

cat > "$WORK/run_sta.tcl" <<EOF
read_liberty $LIB_PDK
read_verilog $NETLIST
link_design VIMacU

# Standard Nangate45 SDC (2.0 ns ref clock, 0.15 ns IO delay, BUF_X4 drive, 10 fF load)
create_clock -name clk -period 2.0 [get_ports clock]
set clk_port [lindex [get_ports clock] 0]
set non_clk_in [lsearch -all -inline -not -exact [all_inputs] \$clk_port]
set_input_delay  0.15 -clock clk \$non_clk_in
set_output_delay 0.15 -clock clk [all_outputs]
set_driving_cell -lib_cell BUF_X4 \$non_clk_in
set_load 0.010 [all_outputs]

puts "=== ($TAG) WORST OVERALL (ANY) ==="
report_checks -path_delay max -format full_clock_expanded -digits 4 -group_count 3

puts "=== ($TAG) WORST REG-TO-REG (INTERNAL PIPELINE) ==="
report_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -digits 4 -group_count 2

puts "=== ($TAG) WORST REG-TO-OUT (S2 OUTPUT CONE) ==="
report_checks -path_delay max -from [all_registers -clock_pins] -to [all_outputs] -digits 4 -group_count 3

puts "=== ($TAG) WORST IN-TO-REG (S0 INPUT CONE) ==="
report_checks -path_delay max -from \$non_clk_in -to [all_registers -data_pins] -digits 4 -group_count 2

puts "=== ($TAG) WNS / TNS SUMMARY ==="
report_wns
report_tns
exit
EOF

sta -no_init -exit "$WORK/run_sta.tcl" > "$OUT/opensta_${TAG}.rpt" 2>&1
if grep -q "^Error:" "$OUT/opensta_${TAG}.rpt"; then
  echo "ERROR: OpenSTA reported errors in $OUT/opensta_${TAG}.rpt" >&2
  grep "^Error:" "$OUT/opensta_${TAG}.rpt" | head -n 20 >&2
  exit 1
fi
echo "=== DONE $TAG ==="
grep -E "Error:|===|Startpoint:|Endpoint:|data arrival time|slack|wns|tns" "$OUT/opensta_${TAG}.rpt" 
