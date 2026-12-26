#!/usr/bin/env bash
set -euo pipefail
TAG=$1
TOP_SV=$2
RTL=${3:-$HOME/xs-env/XiangShan/build/rtl}
LIB_PDK="$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib"
FLATTEN="$HOME/cie2026-vdot-repo/evidence/synth/flatten_mgu.py"
WORK="/tmp/sta45_${TAG}"
OUT="$HOME/vdot-finals/out"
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

# 1. Generic synth + ltp -noff + write BLIF (with native .latch for ABC STA!)
yosys -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; synth -top VIMacU -flatten; stat; ltp -noff; write_blif $WORK/comb.blif" \
  > "$OUT/ppa5_generic_${TAG}.log" 2>&1
GEN_CELLS=$(grep -E "Number of cells:" "$OUT/ppa5_generic_${TAG}.log" | tail -1 | awk '{print $NF}')
GEN_LTP=$(grep -E "Longest topological" "$OUT/ppa5_generic_${TAG}.log" | tail -1 | sed 's/.*length=\([0-9]*\).*/\1/')

# 2. Full Nangate45 standard-cell area (comb + seq DFFs)
yosys -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; synth -top VIMacU -flatten; dfflibmap -liberty $LIB_PDK; abc -liberty $LIB_PDK; clean; stat -liberty $LIB_PDK" \
  > "$OUT/ppa5_n45_${TAG}.log" 2>&1
N45_CELLS=$(grep -E "Number of cells:" "$OUT/ppa5_n45_${TAG}.log" | tail -1 | awk '{print $NF}')
N45_AREA=$(grep -E "Chip area for module" "$OUT/ppa5_n45_${TAG}.log" | tail -1 | awk '{print $NF}')

# 3. Real ABC Static Timing Analysis (reg-to-reg Delay in ps -> ns & Fmax MHz!)
yosys-abc -c "read_lib $LIB_PDK; read_blif $WORK/comb.blif; strash; map; stime" \
  > "$OUT/ppa5_sta_${TAG}.log" 2>&1 || true
STA_LINE=$(grep -iE "Delay =" "$OUT/ppa5_sta_${TAG}.log" | tail -1 || true)

{
  echo "TAG=$TAG"
  echo "GENERIC_CELLS=$GEN_CELLS"
  echo "GENERIC_LTP_NOFF=$GEN_LTP"
  echo "NANGATE45_CELLS=$N45_CELLS"
  echo "NANGATE45_AREA_UM2=$N45_AREA"
  echo "NANGATE45_STA=$STA_LINE"
} | tee "$OUT/ppa5_summary_${TAG}.txt"
