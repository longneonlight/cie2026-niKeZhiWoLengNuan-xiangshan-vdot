# 面向边缘 AI 大语言模型推理的 RISC-V 自定义 `vdot` 指令设计与微架构优化（香山昆明湖 V2）

**2026 CIE 全国 RISC-V 高水平创新及应用大赛 · CIE-香山社区-RISC-V 应用创新赛道 · 总决赛定稿（`finals_v7`）**  
**参赛团队**：你可知我冷暖（陈炯、周振杨，武汉大学）

在国产开源高性能处理器“香山”昆明湖 V2（`DefaultConfig`）上，**不新增一颗硬件乘法器、0 新增触发器（`perfVec` 裁剪综合口径下 `1,836` `DFF_X1` + `4` `DFFR` 保持不变）**，复用既有 `VIMacU` 双 64×64 Booth 乘法阵列，结合 **共享主 32 位 3:2 CSA 树 + 偏置式（Baugh-Wooley 风格）19 位无符号高半区 CSA + 操作数隔离**，在 **通用逻辑深度保持 58 级（+0 级；45nm 综合后 ABC `stime` 映射延迟 `1.517 → 1.689 ns`，估算 Fmax `-10.2%`，非后端 sign-off）**、单 `VIMacU` 面积仅增 **`+6.19%`** 的前提下，100% 合规实现赛题标准 **`vdot.vv`**（`0xFA20A1D7`），并按 **方案 A（`hasVdotExt` 编译期独立开关）** 扩展面向边缘 LLM 推理的 5 指令家族与 **`SEW=8/16` 双精度满载多态**，完成从 GNU `binutils 2.42` 原生汇编/反汇编、2 套核内程序 lock-step NEMU difftest（`88,204` 指令 0 失配，含 `480` 项自检断言）+ **105 万次 Verilator RTL 单元随机等价性验证（0 失配）**、Verilator 操作数隔离内部翻转率实测、45nm Nangate45 PPA（含 `VLEN=128` 消融与 `VLEN=256` 实验性综合）到 L1 热 Cache 下的 W8A8 Linear GEMV、Self-Attention `Q·K^T` 与 **W8A8 整数代理微层（`llama2.c` micro-layer）** 的全栈闭环。

---

## 一、怎么读本仓库（推荐阅读顺序）

本仓库为 **总决赛最终定稿（`finals_v7`）** 的精简完整交付仓，顶层目录直达全部答辩材料、技术文档、硬件补丁、基准代码与实测证据。

### 1. 评委 3 分钟速览（推荐入口）
1. **14 页总决赛答辩 PPT（设计思路与全栈成果，含 5 张 300-DPI 图表）**：  
   [`deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf`](deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf)（源文件同目录 `.pptx`）
2. **总决赛核心技术报告（微架构、45nm PPA、验证与边缘 LLM 实测）**：  
   [`docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf`](docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf)（同目录 `.md`）

### 2. 对照官方 100 分评审表逐阶段审阅
| 评审阶段 | 推荐文档 | 核心内容 |
|---|---|---|
| **阶段一**（15 分） | [`docs/01-阶段一-向量加法执行过程.pdf`](docs/01-阶段一-向量加法执行过程.pdf)（同目录 `.md`） | 香山环境部署、`vadd.vv` 端到端流水线拆解、lane 隔离实验与逐拍波形 |
| **阶段二**（20 分） | [`docs/02-阶段二-设计与实现.pdf`](docs/02-阶段二-设计与实现.pdf)（同目录 `.md`） | 赛题 `vdot.vv` 语义、471 条译码互斥证明、零乘法器复用微架构与基础测试 |
| **阶段三**（25 分） | [`docs/03-阶段三-协同仿真与性能.pdf`](docs/03-阶段三-协同仿真与性能.pdf)（同目录 `.md`） | NEMU 扩展、`difftest_load_flash_v2`、乱序 `mcycle` 校准、L1 4.00× 峰值与 800 连发波形 |
| **总决赛深化**（可行/探索/创新 40 分） | [`docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf`](docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf) | `finals_v7` 极简面积微架构（偏置式 19b 高半区、58 级 +0、0 新增 DFF）、Verilator 操作数隔离内部翻转率实测、GNU `binutils 2.42` 原生工具链、45nm PPA（`VLEN=128` 三点 + `VLEN=256` 实验性综合）、对称强 RVV 与 W8A8 整数代理微层闭环 |

### 3. 按关注点直达代码与实测证据
- **看 RTL / NEMU / Binutils 硬件与工具链改动**：[`patches/xiangshan-vdot-finals-v7.diff`](patches/xiangshan-vdot-finals-v7.diff)、[`patches/VdotOpcode.scala`](patches/VdotOpcode.scala)、[`patches/yunsuan-vdfull.diff`](patches/yunsuan-vdfull.diff)（仅 +4 行引出 `walOut`）、[`patches/nemu-vdot-finals-v6.diff`](patches/nemu-vdot-finals-v6.diff)、[`patches/binutils-2.42-vdot.diff`](patches/binutils-2.42-vdot.diff)
- **看通用内联宏、测试、翻转率测试台与边缘 LLM 基准源码**：[`code/include/vdot_intrinsics.h`](code/include/vdot_intrinsics.h)、[`code/tests/`](code/tests/)、[`code/bench/`](code/bench/)
- **看原始验证、45nm PPA、翻转率与反汇编证据**：[`evidence/`](evidence/)（含 `ppa5_3pt.json`、`ppa5_final_*.txt`、`v7_toggle_rate.log`、`objdump_vdot_demo.txt` 及全部 `v7_*.summary.txt`）与 5 张 300-DPI 图表 [`charts/`](charts/)

---

## 二、核心实测结论一览（`finals_v7`）

| 维度 | 核心指标 | 实测结果（`emu-finals-v7`；普通路径联调 `nemu-finals-v5.so`，陷阱与性能为 `--no-diff`） |
|---|---|---|
| **指令与编码** | 赛题标准 + 方案 A 4 条扩展 + GNU 工具链 | `vdot.vv` (`0xFA20A1D7`, 严格 `SEW=8`) + `vdot.acc` / `vdot16` (`SEW=8/16`) / `vdot16.acc` (`SEW=8/16`) / `vdot2` (`0x15`)；自定义归约语义（忽略 `vl`/`vta`/`vma`，高位清零）；**471 条译码表项（110,685 对）0 冲突且 `funct6+funct3` 与 `Zvdot4a8i` 草案 0 重叠**（`evidence/decode-disjoint-v7.txt`）；已提供 GNU `binutils 2.42` 原生汇编/反汇编补丁 |
| **微架构与时序** | `VIMacU` 单元级逻辑深度 (`ltp -noff`) 与映射延迟 | Baseline **58 级** (`1.517 ns`) → Contest-Min **58 级 (+0)** (`1.644 ns`) → `finals_v7` **58 级 (+0)**（`1.689 ns`, `+11.36%` 映射延迟 / Fmax `659 → 592 MHz`）；零新增乘法器、**0 新增 DFF（`1,836` `DFF_X1`）** |
| **45nm 标准单元 PPA** | Nangate 45nm 综合后 ABC `stime` 估算（`VIMacU` 单执行单元 `perfVec` 裁剪口径，无 SDC，非 sign-off） | `VLEN=128` Baseline：`81,328 µm²` / `1.517 ns`；Contest-Min：`82,518 µm²` (**`+1.46%`**)<br>`VLEN=128` **`finals_v7`**：**`86,365 µm²`（`+6.19%` FU，严格 0 新增 DFF；较 `v6` 纯组合增量 `-32.9%`）** / `1.689 ns` (`Fmax -10.2%`)<br>`VLEN=256` 实验性综合（`patches/vlen256-experimental.diff`，含 `perfVec`，**仅综合未仿真**）：Baseline `129,994 µm²` (`58` 级, `1.559 ns`) → **`finals_v7` `139,819 µm²`（`+7.56%` FU，0 新增 DFF，`60` 级 +2，`1.704 ns` 相对自身基线 `+9.34%` / Fmax `-8.5%`）** |
| **操作数隔离翻转率** | Verilator RTL `vdot` 内部 82 线（1,917 bit，全工作负载 `OUT_DIFF=0`） | 仅统计 `vdot` 归约树内部翻转（非整单元功耗；真实 `vmul/vmacc/vwmul` 激励 + 2 拍对齐）：100% 非 `vdot` RVV 下 **100.00% 消除**（`41.06% → 0.00%`）；8 元素 `vdot.acc` 高半区 19b 树 **100.00% 消除**（整体 `-24.38%`）；10% `vdot16.acc` + 90% RVV 混合流量净降 **78.65%** |
| **软硬件协同验证** | 核内 lock-step difftest + 105 万次 RTL 单元随机 | **2 套核内程序 lock-step NEMU difftest（`88,204` 条提交指令 0 失配，含 `480` 项自检断言：`370` 主家族含 `VIMacU` 交错回归 + `110` `SEW=16`）** + **16 项独立 RTL 异常自检** + **1,050,000 次 Verilator `VIMacU` 单元级随机向量验证（7 种 `(op,SEW)`×15 万，0 失配，`evidence/v7_rtl_1m_random.log`）** |
| **L1 峰值与 RAW** | `N=200/400/800` 拟合（`R²=1.000000`）+ 800 连发波形 | 相对自建 4 指令朴素参考环（`2×vsetvli+vwmul+vwredsum`，2.0 MAC/拍）峰值 **4.00×**（`4.000` vs `1.000` 拍/轮，FU 延迟 2 拍）；`vdot16` 达 **16 MACs/拍**；背靠背 `vdot*.acc` RAW 环路精确 **7.000 拍**（4 路隐藏至 `1.750` 拍） |
| **L2 长内积** | `K=1024`（1,024 MACs，L1 热 Cache + 标量参考） | `vdot16.acc`（`366` 拍）相对 **同 4 路最优 RVV（`vwmul+vwadd`，`586` 拍）1.60×**、相对 1 路强 RVV（`699` 拍）**1.91×**、相对 4 路 `e16,m2` RVV（`842` 拍）**2.30×**、相对 `vdot.vv`（`1,020` 拍）**2.79×**、相对标量（`2,085` 拍）**5.70×** |
| **L3 边缘 LLM GEMV** | W8A8 Linear `32×256`（L1 热 Cache 计算侧上限 + 4/8 行消融） | **同 4 行公平对比**：`vdot16.acc` **`1,623` 拍（5.05 MAC/拍，2.25× vs 4 行强 RVV `3,654` 拍 / 9.83× vs 标量 `15,961` 拍）**；**8 行分块消融（对比 4 行强 RVV）**：**`1,407` 拍（5.82 MAC/拍，2.60× vs 4 行强 RVV / 11.34× vs 标量，指令压缩 29.5×）** |
| **L3 Self-Attention** | `Q·K^T` `32×128`（L1 热 Cache 计算侧上限 + 4/8 行消融） | **同 4 行公平对比**：`vdot16.acc` **`964` 拍（4.25 MAC/拍，2.14× vs 4 行强 RVV `2,065` 拍 / 8.69× vs 标量 `8,377` 拍）**；**8 行分块消融（对比 4 行强 RVV）**：**`838` 拍（4.89 MAC/拍，2.46× vs 4 行强 RVV / 10.00× vs 标量）** |
| **L3 W8A8 整数代理微层** | `llama2.c` 风格 micro-layer（`D=32, H=2, FFN=64, V=16`，**11,776 MACs**，未含浮点 Softmax/RMSNorm/RoPE/因果 Mask） | `vdot16.acc` 8 行分块 **`6,027` 拍** vs 4 行强 RVV `11,287` 拍（**1.87×**，8 行 vs 4 行整层消融）vs 标量 `23,178` 拍（**3.85×**），16 维词表 logits 与 Next-Token ID（`tok=11, top0=0x00007cb3`）**逐比特一致**（L1 热 Cache 计算侧上限，未含片外 DRAM 带宽约束） |

---

## 三、仓库目录导航

```plain
deck/                   14 页总决赛答辩 PPT（.pptx + .pdf）与图表/PPT 生成脚本
docs/                   01/02/03 三阶段报告与 04 总决赛技术报告（.md + .pdf）
patches/                洁净补丁：xiangshan-vdot-finals-v7.diff、VdotOpcode.scala、yunsuan-vdfull.diff、nemu-vdot-finals-v6.diff、binutils-2.42-vdot.diff
code/                   通用内联宏 vdot_intrinsics.h、全部 v7 测试与 L1/L2/L3（含 W8A8 整数代理微层）基准、Verilator 翻转率与百万随机测试台、45nm PPA 脚本与归档顶层
scripts/                静态译码互斥穷举校验脚本 check-decode-disjoint.py（471 条 110,685 对 0 冲突）
charts/                 5 张 300-DPI 论文级配图（架构图、L2/L3 加速比、Roofline、流水线波形、45nm PPA）
evidence/               45nm 演化结果（VLEN=128/256）、翻转率量化日志、binutils objdump 实测、800 连发波形统计及全部 v7 实测日志摘要
```

---

## 四、复现方法

环境：Ubuntu 22.04，Verilator 5.x，JDK 17，Yosys 0.9（含 `yosys-abc`），RISC-V 交叉工具链（`riscv64-linux-gnu-gcc`）。

```bash
# 0. 先设置环境变量（非交互 shell 下必须显式导出）
export NOOP_HOME="$HOME/xs-env/XiangShan"
export NANGATE_LIB="$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib"  # 开源 Nangate45 / FreePDK45 典型角库
export PPA_OUT="/tmp/vdot_ppa_out"

# 1. 在 XiangShan (base 16ae9ddcd) 上应用 patches/xiangshan-vdot-finals-v7.diff、
#    patches/VdotOpcode.scala 与 patches/yunsuan-vdfull.diff；
#    在 NEMU 上应用 patches/nemu-vdot-finals-v6.diff；
#    在 GNU binutils 2.42 上应用 patches/binutils-2.42-vdot.diff

# 2. 静态译码互斥验证（471 条表项 110,685 对 0 冲突 + Zvdot4a8i 全 32-bit 交叉检查）
python3 scripts/check-decode-disjoint.py --xs "$NOOP_HOME"

# 3. Nangate 45nm PPA + ABC stime 综合（单 VIMacU 执行单元级，使用已归档的 perfVec 裁剪顶层）
#    以下 3 个归档 top 均为 1,836 DFF_X1 + 4 DFFR (1,840 seq)，可直接复现文中同口径 VLEN=128 三点 PPA 数值
#    （旧 finals_v6 含 perfVec 仅作历史对照，不在此三点复现范围）：
#    - Baseline   : code/synth/rtl_tops/VIMacU-baseline.sv    (sha256: a4b342d8..., 81,328.17 µm²)
#    - Contest-Min: code/synth/rtl_tops/VIMacU-contest-min.sv (sha256: de03ad98..., 82,517.99 µm²)
#    - finals_v7  : code/synth/rtl_tops/VIMacU-finals-v7.sv   (sha256: 81615dab..., 86,364.61 µm²)
#    注：完整带 perfVec 调试计数器的 $NOOP_HOME/build/rtl/VIMacU.sv 额外含 1,154 bit 调试寄存器 (2,990 DFF_X1)
bash code/synth/run_ppa5_buffered.sh baseline    code/synth/rtl_tops/VIMacU-baseline.sv    "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh contest_min code/synth/rtl_tops/VIMacU-contest-min.sv "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh finals_v7   code/synth/rtl_tops/VIMacU-finals-v7.sv   "$NOOP_HOME/build/rtl"

# 4. 编译全部测试与基准二进制 / 复跑 Verilator 单元随机 (105 万向量) 与翻转率测试
bash code/bench/build_all.sh /tmp/vdot_bins
bash code/bench/run_verilator_unit.sh "$NOOP_HOME/build/rtl"
```

---

## 五、口径、版本映射与边界说明

1. **版本同源映射**：
   - `VLEN=128` 最终定稿 RTL：`patches/xiangshan-vdot-finals-v7.diff` + `patches/VdotOpcode.scala` + `patches/yunsuan-vdfull.diff`（`emu-finals-v7`、`ppa5_final_finals_v7_minarea.txt`、`v7_toggle_rate.log`、`v7_rtl_1m_random.log` 及全部 `v7_*.summary.txt` 均源于此版；diff 中仅随后整理注释风格与修复 `VdotOpcode.scala` `9.W`，零逻辑改动）。
   - NEMU 参考模型：`patches/nemu-vdot-finals-v6.diff`（对应仿真所用 `nemu-finals-v5.so`，`v5→v7` 期间 ISA 语义零变更，两者源码完全一致；当前仅实现 `VLEN=128` 语义）。
   - `VLEN=256` 实验性综合：`patches/vlen256-experimental.diff`（仅在 `finals_v7` 基础上泛化 `VIMacU.scala` 输入分组与 `ByteMaskTailGen.scala`，**仅完成 Chisel 生成与 Nangate 45nm 综合，未进行全核仿真**）。
2. **PPA 口径与 `perfVec` 裁剪 top 归档**：综合顶层为 `-top VIMacU -flatten`（开源 `NangateOpenCellLibrary_typical.lib`，`buffer; upsize; dnsize; topo; stime`，无 SDC、`WireLoad = "none"`，属综合后逻辑延迟估算而非后端 sign-off）。`VLEN=128` 三点（Baseline / Contest-Min / `finals_v7`）所用剔除 `perfVec` 调试计数器的顶层已全部归档在 `code/synth/rtl_tops/`（含 SHA256，均严格 `1,836` `DFF_X1` + `4` `DFFR` = `1,840` 时序单元，0 新增 DFF），按第 4 节命令可直接复现；完整带 `perfVec` 的 `build/rtl/VIMacU.sv` 额外包含 `1,154` bit 调试计数寄存器（`2,990` `DFF_X1`，`+5,218.4 µm²`，旧 `finals_v6` 与 `VLEN=256` 即含 `perfVec`）。逻辑深度 `ltp -noff` 保持 58 级，映射延迟因 S2 归约树 `XOR/FA` 较重增至 `1.689 ns`（`+11.36%`，Fmax `659 → 592 MHz`）。
3. **Trap 路径与验证口径**：香山 difftest 在异常陷入（trap）时与 NEMU 对 `mcause/mepc/mtval` 存在已知同步机制差异，因此 16 项非法/`vstart` 陷阱用例在纯净 RTL 环境下通过自检 `mcause=2` 验证；普通路径通过 **2 套核内程序逐指令 lock-step NEMU difftest（`88,204` 条提交指令 0 失配，含 `480` 项自检断言）** 与 **1,050,000 次 Verilator RTL 随机等价性验证（0 失配）** 双重闭环。
4. **性能基准边界**：L2/L3 与 W8A8 整数代理微层均为 L1 热 Cache 下的计算侧加速上限（未含片外 DRAM 权重带宽约束），在片上缓存驻留、Prefill 与小块 KV-Cache Attention 场景下最能直接兑现。
5. **编译期双开关隔离**：`Parameters.scala` 中 `hasVdot` 与 `hasVdotExt` 可独立关断；关闭时译码表自动过滤对应表项落回非法指令，硬件侧不例化任何归约逻辑。
