#!/usr/bin/env bash
# 交付版 VIMacU 整 FU 综合：vdot 复用平台已有的 VIMac64b，**没有 VDotUnit**
#
# 用法：NOOP_HOME=~/xs-env/XiangShan bash evidence/synth/run-synth.sh
# 依赖：yosys 0.9（Ubuntu 22.04 apt）、python3、XiangShan 已 make verilog
#       （$NOOP_HOME/build/rtl/VIMacU.sv 及其子模块存在）
#
# 注意：本仓库**不含 XiangShan 源码树**，只提供 RTL 补丁 `rtl/final-diff/xiangshan-vdot.diff`
#       （6 文件 +146 −8）。要跑本脚本，需要自行 clone XiangShan（base 16ae9ddcd）、
#       打上该补丁、`make verilog`，再用 NOOP_HOME 指过去。
#
# 为什么必须换脚本：第一版（新增专用单元）的脚本锚在那个单元的 .sv 上。交付版不再
# 例化它 → CIRCT 不再生成那个文件 → 旧脚本会走 "WARN ... 沿用已有" 的分支，**拿旧网表
# 算出看似有效的结果**。本脚本只量交付版，且见到顶层还有该单元引用就直接报错退出，
# 不再"沿用"任何陈旧文件。见 README.md §4。
#
# 两处 Yosys 0.9 的绕行（与 VM 上现成的做法一致）：
#   1) CIRCT 生成的多位宽转换 N'(...) → sed -E "s/[0-9]+'\(/\(/g" 去掉（位宽由左侧决定）；
#   2) Mgu.sv 的多维 net 声明 → 用同目录 flatten_mgu.py 拍平（只改声明与索引写法，语义不变）。
set -u
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
NOOP_HOME=${NOOP_HOME:-$HOME/xs-env/XiangShan}
RTL="$NOOP_HOME/build/rtl"
YOSYS=${YOSYS:-yosys}
PYTHON=${PYTHON:-python3}
WORK=${WORK:-/tmp/vimacu-synth-delivery}
LIB="$WORK/lib"
TOP="$WORK/top"
LOG="$WORK/vimacu.log"
OUT="$HERE/synth-vimacu-reuse.txt"
# 参考值（文档口径）：交付版 67,140 cells / 58 级；出货版 71,599 cells
EXPECT_CELLS=${EXPECT_CELLS:-67140}
EXPECT_LTP=${EXPECT_LTP:-58}

die() { echo "ERROR: $*" >&2; exit 1; }

[ -f "$RTL/VIMacU.sv" ] || die "找不到 $RTL/VIMacU.sv —— 先用 make verilog 生成，或用 NOOP_HOME 指到正确位置"
command -v "$YOSYS" >/dev/null 2>&1 || die "找不到 $YOSYS（apt install yosys）"
[ -f "$HERE/flatten_mgu.py" ] || die "缺少 $HERE/flatten_mgu.py（Mgu.sv 的多维 net 声明需要它拍平）"

rm -rf "$WORK"
mkdir -p "$LIB" "$TOP"

# N'(...) → (...) ；其余不动
clean() { sed -E "s/[0-9]+'\(/\(/g" "$1" > "$2" || die "sed 处理失败：$1"; }
libs()  { ls "$LIB"/*.sv 2>/dev/null | tr '\n' ' '; }

clean "$RTL/VIMacU.sv" "$TOP/VIMacU.sv"

# 判据：交付版顶层只复用 VIMac64b，不得再有第一版的专用单元
if grep -q "VDotUnit" "$TOP/VIMacU.sv"; then
  die "$RTL/VIMacU.sv 里仍有 VDotUnit 引用 —— 那是出货版口径，本脚本只量交付版"
fi

# Mgu 的多维 net 声明：拍平后再进 lib（原名留着会与 Mgu_flat.sv 重定义）
if [ -f "$RTL/Mgu.sv" ]; then
  clean "$RTL/Mgu.sv" "$LIB/Mgu.sv"
  "$PYTHON" "$HERE/flatten_mgu.py" "$LIB/Mgu.sv" "$LIB/Mgu_flat.sv" || die "flatten_mgu.py 执行失败"
  rm -f "$LIB/Mgu.sv"
else
  die "找不到 $RTL/Mgu.sv"
fi

# 起手先放最可能的子模块，其余交给下面的 hierarchy 循环
for m in VIMac64b VecDataSplitModule VIMacSrcTypeModule; do
  [ -f "$RTL/$m.sv" ] && clean "$RTL/$m.sv" "$LIB/$m.sv"
done

# 缺子模块：抓 Yosys 的 "Module `\xxx'" 报错，从 $RTL/xxx.sv 补进 lib，最多 8 轮
missing_mods() {
  "$YOSYS" -p "read_verilog -sv $(libs) $TOP/VIMacU.sv; hierarchy -check -top VIMacU" 2>&1 \
    | grep -oE "Module ..[A-Za-z0-9_]+" | sed -E "s/Module ..//" | sort -u || true
}

for i in $(seq 1 8); do
  missing=$(missing_mods)
  [ -z "$missing" ] && break
  added=0
  for m in $missing; do
    # 顶层若也被报"找不到"，是 read_verilog 没读进来（语法错），不是缺子模块
    [ "$m" = "VIMacU" ] && die "顶层 VIMacU 没读进来，先看 read_verilog 的报错"
    [ -f "$RTL/$m.sv" ] || die "缺少子模块 $m：$RTL/$m.sv 不存在"
    clean "$RTL/$m.sv" "$LIB/$m.sv"
    added=1
    echo "  补入子模块: $m"
  done
  [ "$added" = 0 ] && break
done
left=$(missing_mods)
[ -z "$left" ] || die "8 轮后子模块仍缺失：$(echo $left)"

echo "=== 综合交付版 VIMacU（synth -flatten，ltp -noff）==="
"$YOSYS" -p "read_verilog -sv $(libs) $TOP/VIMacU.sv; synth -top VIMacU -flatten; stat; ltp -noff" \
    > "$LOG" 2>&1
grep -E "ERROR" "$LOG" | head -3

CELLS=$(grep -E "Number of cells" "$LOG" | tail -1 | awk '{print $NF}')
LTP=$(grep -E "Longest topological" "$LOG" | tail -1 | sed 's/.*length=\([0-9]*\).*/\1/')
[ -n "${CELLS:-}" ] || die "综合失败（没拿到 Number of cells），完整日志：$LOG"
[ -n "${LTP:-}" ]   || die "ltp -noff 无输出，完整日志：$LOG"

{
  echo "=== 交付版 VIMacU 整 FU 综合（$(date -Iseconds)）==="
  echo "工具：$("$YOSYS" -V 2>&1 | head -1)"
  echo "NOOP_HOME=$NOOP_HOME"
  echo "RTL=$RTL"
  echo "命令：yosys -p \"read_verilog -sv <libs> $TOP/VIMacU.sv; synth -top VIMacU -flatten; stat; ltp -noff\""
  echo "口径：synth 的 generic gate 计数，不是工艺面积；ltp -noff 排除 FF，是组合逻辑级数、不是 ns。"
  echo "预处理：sed 去掉 N'(...) 宽转换；Mgu.sv 用 flatten_mgu.py 拍平多维 net 声明。"
  echo "子模块：$(ls "$LIB" | tr '\n' ' ')"
  echo
  echo "Number of cells: $CELLS"
  echo "Longest topological path (ltp -noff): $LTP"
  echo
  echo "参考：交付版（复用 VIMac64b，无 VDotUnit）= 67,140 cells / 58 级；出货版（含 VDotUnit）= 71,599 cells"
  if [ "$CELLS" = "$EXPECT_CELLS" ] && [ "$LTP" = "$EXPECT_LTP" ]; then
    echo "对照：与交付版参考值一致（$EXPECT_CELLS / $EXPECT_LTP）"
  else
    echo "对照：与参考值差 cells=$((CELLS - EXPECT_CELLS))、ltp=$((LTP - EXPECT_LTP)) —— RTL 或 yosys 版本变了？"
  fi
  echo "完整日志：$LOG"
} | tee "$OUT"

echo
echo "已写入：$OUT"
