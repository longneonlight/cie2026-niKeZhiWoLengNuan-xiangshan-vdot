#!/usr/bin/env bash
set -euo pipefail
TAG=${1:-finals_v4}
RTL=${2:-$HOME/xs-env/XiangShan/build/rtl}
LIB_PDK="$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib"
FLATTEN="$HOME/cie2026-vdot-repo/evidence/synth/flatten_mgu.py"
WORK="/tmp/ppa45_${TAG}"
OUT_DIR="$HOME/vdot-finals/out"
mkdir -p "$OUT_DIR"
rm -rf "$WORK" && mkdir -p "$WORK/lib" "$WORK/top"

clean() { sed -E "s/[0-9]+'\(/\(/g" "$1" > "$2"; }
libs()  { ls "$WORK/lib"/*.sv 2>/dev/null | tr '\n' ' '; }

clean "$RTL/VIMacU.sv" "$WORK/top/VIMacU.sv"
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

echo "=== [$TAG] Generic Yosys synth -flatten ==="
yosys -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; synth -top VIMacU -flatten; stat; ltp -noff" \
  > "$OUT_DIR/ppa_generic_${TAG}.log" 2>&1
GEN_CELLS=$(grep -E "Number of cells:" "$OUT_DIR/ppa_generic_${TAG}.log" | tail -1 | awk '{print $NF}')
GEN_LTP=$(grep -E "Longest topological" "$OUT_DIR/ppa_generic_${TAG}.log" | tail -1 | sed 's/.*length=\([0-9]*\).*/\1/')

echo "=== [$TAG] Nangate45 Standard-Cell Mapping (dfflibmap + abc -liberty) ==="
yosys -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; synth -top VIMacU -flatten; dfflibmap -liberty $LIB_PDK; abc -liberty $LIB_PDK; clean; stat -liberty $LIB_PDK; ltp -noff" \
  > "$OUT_DIR/ppa_nangate45_${TAG}.log" 2>&1

N45_CELLS=$(grep -E "Number of cells:" "$OUT_DIR/ppa_nangate45_${TAG}.log" | tail -1 | awk '{print $NF}')
N45_AREA=$(grep -E "Chip area for module" "$OUT_DIR/ppa_nangate45_${TAG}.log" | tail -1 | awk '{print $NF}')
N45_LTP=$(grep -E "Longest topological" "$OUT_DIR/ppa_nangate45_${TAG}.log" | tail -1 | sed 's/.*length=\([0-9]*\).*/\1/')

{
  echo "TAG=$TAG"
  echo "GENERIC_CELLS=$GEN_CELLS"
  echo "GENERIC_LTP_NOFF=$GEN_LTP"
  echo "NANGATE45_CELLS=$N45_CELLS"
  echo "NANGATE45_AREA_UM2=$N45_AREA"
  echo "NANGATE45_LTP_NOFF=$N45_LTP"
} | tee "$OUT_DIR/ppa_summary_${TAG}.txt"
