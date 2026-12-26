#!/usr/bin/env bash
set -euo pipefail
TAG=$1
TOP_SV=$2
RTL="${3:-${NOOP_HOME:-$HOME/xs-env/XiangShan}/build/rtl}"
LIB_PDK="${NANGATE_LIB:-$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCR="$SCRIPT_DIR/abc_stime.scr"
FLATTEN="$SCRIPT_DIR/flatten_mgu.py"
WORK="/tmp/ppa5buf_${TAG}"
OUT="${PPA_OUT:-$HOME/vdot-finals/out}"
[ -f "$LIB_PDK" ] || { echo "ERROR: PDK lib not found: $LIB_PDK (export NANGATE_LIB=...)"; exit 1; }
[ -d "$RTL" ] || { echo "ERROR: RTL dir not found: $RTL (export NOOP_HOME=...)"; exit 1; }
[ -f "$TOP_SV" ] || { echo "ERROR: TOP_SV not found: $TOP_SV"; exit 1; }
mkdir -p "$OUT"
echo "TOP_SV_SHA256=$(sha256sum "$TOP_SV" | awk '{print $1}')"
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

# 1. Generic synth + ltp -noff
yosys -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; synth -top VIMacU -flatten; stat; ltp -noff" \
  > "$OUT/ppa5_gen_${TAG}.log" 2>&1
GEN_CELLS=$(grep -E "Number of cells:" "$OUT/ppa5_gen_${TAG}.log" | tail -1 | awk '{print $NF}')
GEN_LTP=$(grep -E "Longest topological" "$OUT/ppa5_gen_${TAG}.log" | tail -1 | sed 's/.*length=\([0-9]*\).*/\1/')

# 2. Nangate45 standard-cell map + buffered ABC static timing (buffer; upsize; dnsize; topo; stime)
yosys -p "read_verilog -sv $(libs) $WORK/top/VIMacU.sv; synth -top VIMacU -flatten; dfflibmap -liberty $LIB_PDK; abc -liberty $LIB_PDK -script $SCR; clean; stat -liberty $LIB_PDK" \
  > "$OUT/ppa5_buf_${TAG}.log" 2>&1
N45_CELLS=$(grep -E "Number of cells:" "$OUT/ppa5_buf_${TAG}.log" | tail -1 | awk '{print $NF}')
N45_AREA=$(grep -E "Chip area for module" "$OUT/ppa5_buf_${TAG}.log" | tail -1 | awk '{print $NF}')
STA_LINE=$(grep -iE "Delay =" "$OUT/ppa5_buf_${TAG}.log" | tail -1 || true)

{
  echo "TAG=$TAG"
  echo "GENERIC_CELLS=$GEN_CELLS"
  echo "GENERIC_LTP_NOFF=$GEN_LTP"
  echo "NANGATE45_CELLS=$N45_CELLS"
  echo "NANGATE45_AREA_UM2=$N45_AREA"
  echo "NANGATE45_STA=$STA_LINE"
} | tee "$OUT/ppa5_final_${TAG}.txt"
