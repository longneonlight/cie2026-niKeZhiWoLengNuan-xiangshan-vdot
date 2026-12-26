# 面向边缘 AI 大语言模型推理的 RISC-V 自定义 `vdot` 指令设计与微架构优化（香山昆明湖 V2）

**2026 CIE 全国 RISC-V 高水平创新及应用大赛 · CIE-香山社区-RISC-V 应用创新赛道 · 总决赛定稿（`finals_v7`）**  
**参赛团队**：你可知我冷暖（陈炯、周振杨，武汉大学）

在国产开源高性能处理器“香山”昆明湖 V2（`DefaultConfig`）上，**不新增一颗硬件乘法器、0 新增触发器**，复用既有 `VIMacU` 双 64×64 Booth 乘法阵列，结合 **共享主 32 位 3:2 CSA 树 + Baugh-Wooley 19 位无符号偏置高半区 CSA + 操作数隔离**，在 **关键路径逻辑深度 +0（严格 58 级）**、单 `VIMacU` 面积仅增 **`+6.19%`** 的前提下，100% 合规实现赛题标准 **`vdot.vv`**（`0xFA20A1D7`），并按 **方案 A（`hasVdotExt` 编译期独立开关）** 扩展面向边缘 LLM 推理的 5 指令家族与 **`SEW=8/16` 双精度满载多态**，完成从 GNU `binutils 2.42` 原生汇编/反汇编、480 项 NEMU difftest、Verilator 操作数隔离翻转率量化、45nm Nangate45 PPA（含 `VLEN=128` 四点演化与 `VLEN=256` 真实综合验证）到真实边缘 LLM W8A8 Linear GEMV、Self-Attention `Q·K^T` 与 **端到端 W8A8 Transformer Decoder Layer 整层推理** 的全栈闭环。

---

## 一、怎么读本仓库（推荐阅读顺序）

本仓库同时完整保留了 **总决赛最终定稿（`finals/`，推荐优先阅读）** 与 **选拔赛三阶段原始归档（根目录 `docs/`、`rtl/`、`nemu/`、`tests/`、`evidence/`）**。

### 1. 评委 3 分钟速览（推荐入口）
1. **14 页总决赛答辩 PPT（含 5 张 300-DPI 图表与逐页备注）**：  
   [`finals/deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf`](finals/deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf)（源文件同目录 `.pptx`）
2. **总决赛核心技术升级报告（微架构、45nm PPA、验证与边缘 LLM 实测）**：  
   [`finals/docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf`](finals/docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf)（同目录 `.md`）
3. **单一数值来源表（全仓所有指标以此为准）**：  
   [`finals/docs/数值表-总决赛版.md`](finals/docs/数值表-总决赛版.md)

### 2. 对照官方 100 分评审表逐阶段审阅
| 评审阶段 | 推荐文档 | 核心内容 |
|---|---|---|
| **阶段一**（15 分） | [`docs/01-阶段一-向量加法执行过程.md`](docs/01-阶段一-向量加法执行过程.md)（含 `.pdf`） | 香山环境部署、`vadd.vv` 端到端流水线拆解、lane 隔离实验与逐拍波形 |
| **阶段二**（20 分） | [`finals/docs/02-阶段二-设计与实现.md`](finals/docs/02-阶段二-设计与实现.md) | 赛题 `vdot.vv` 语义、471 条译码互斥证明、零乘法器复用微架构与基础测试 |
| **阶段三**（25 分） | [`finals/docs/03-阶段三-协同仿真与性能.pdf`](finals/docs/03-阶段三-协同仿真与性能.pdf)（同目录 `.md`） | NEMU 扩展、`difftest_load_flash_v2`、乱序 `mcycle` 校准、L1 4.00× 峰值与 800 连发波形 |
| **总决赛深化**（可行/探索/创新 40 分） | [`finals/docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf`](finals/docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf) | `finals_v7` 极简面积微架构（Baugh-Wooley 19b 偏置、58 级 +0、0 新增 DFF）、Verilator 操作数隔离翻转率实测、GNU `binutils 2.42` 原生工具链、45nm PPA（`VLEN=128/256`）、对称强 RVV 与端到端 W8A8 Transformer 解码层闭环 |
| **答辩辅助** | [`finals/docs/答辩讲稿-总决赛版.md`](finals/docs/答辩讲稿-总决赛版.md) / [`评委高频追问QA备忘录.md`](finals/docs/评委高频追问QA备忘录.md) | 8 分 35 秒逐页讲稿与 8 道高频技术追问定量答复 |

### 3. 按关注点直达代码与实测证据
- **看 RTL / NEMU / Binutils 硬件与工具链改动**：[`finals/patches/xiangshan-vdot-finals-v7.diff`](finals/patches/xiangshan-vdot-finals-v7.diff)、[`VdotOpcode.scala`](finals/patches/VdotOpcode.scala)、[`yunsuan-vdfull.diff`](finals/patches/yunsuan-vdfull.diff)（仅 +4 行引出 `walOut`）、[`nemu-vdot-finals-v6.diff`](finals/patches/nemu-vdot-finals-v6.diff)、[`binutils-2.42-vdot.diff`](finals/patches/binutils-2.42-vdot.diff)
- **看通用内联宏、测试、翻转率测试台与边缘 LLM 基准源码**：[`finals/code/include/vdot_intrinsics.h`](finals/code/include/vdot_intrinsics.h)、[`finals/code/tests/`](finals/code/tests/)、[`finals/code/bench/`](finals/code/bench/)
- **看原始验证、45nm PPA、翻转率与反汇编证据**：[`finals/evidence/`](finals/evidence/)（含 `ppa5_3pt.json`、`ppa5_final_*.txt`、`v7_toggle_rate.log`、`objdump_vdot_demo.txt` 及全部 `v7_*.log`）与 5 张 300-DPI 图表 [`finals/charts/`](finals/charts/)

---

## 二、核心实测结论一览（`finals_v7`）

| 维度 | 核心指标 | 实测结果（100% 实测自 `emu-finals-v7` + `nemu-finals-v5.so`） |
|---|---|---|
| **指令与编码** | 赛题标准 + 方案 A 4 条扩展 + GNU 工具链 | `vdot.vv` (`0xFA20A1D7`, 严格 `SEW=8`) + `vdot.acc` / `vdot16` (`SEW=8/16`) / `vdot16.acc` (`SEW=8/16`) / `vdot2` (`0x15`, 全避让 `Zvdot4a8i`)；**471 条译码表项（110,685 对）0 冲突**；已提供 GNU `binutils 2.42` 原生汇编/反汇编补丁 |
| **微架构与时序** | `VIMacU` 单元级逻辑深度 (`ltp -noff`) | Baseline **58 级** → Contest-Min **58 级 (+0)** → `finals_v7` **58 级 (+0)**；零新增乘法器、**0 新增 DFF**，共享主 32b CSA + Baugh-Wooley 19b 无符号偏置高半区 CSA + 操作数隔离 |
| **45nm 标准单元 PPA** | Nangate 45nm + ABC `stime`（`VIMacU` 单执行单元级） | `VLEN=128` Baseline：`81,328 µm²` / `1.517 ns` (`659 MHz`)；Contest-Min：`82,518 µm²` (**`+1.46%`**)<br>`VLEN=128` **`finals_v7`**：**`86,365 µm²`（`+6.19%` FU，0 新增 DFF；较 `v6` 纯组合增量降 32.9%）** / **`1.689 ns`**<br>`VLEN=256` 真实综合验证：Baseline `129,994 µm²` (`58` 级, `1.559 ns`) → **`finals_v7` `139,819 µm²`（`+7.56%` FU，0 新增 DFF，`60` 级 +2，`1.704 ns`）** |
| **操作数隔离翻转率** | Verilator RTL 82 线 1,917 bit 实测 | 非 `vdot` RVV 流量无效翻转 **100.00% 消除**（`44.38% → 0.00%`）；8 元素 `vdot.acc` 高半区 19b 树 **100.00% 消除**；10% `vdot16` + 90% RVV 混合流量翻转率净降 **81.60%** |
| **软硬件协同验证** | 香山 RTL + NEMU difftest | **370 项主家族 + 既有 `VIMacU` 交错回归**（含 CSA 进位对抗 `0x00014080`、Baugh-Wooley 借位边界、`vd==vs1==vs2`、`vsmul vxsat`，63,287 指令 0 失配）+ **110 项 `SEW=16` 多态 difftest**（24,917 指令 0 失配，合计 **480 项 / 88,204 指令 0 失配**）+ **16 项独立 RTL 异常自检**；另保留选拔赛 116 项历史归档 |
| **L1 峰值与 RAW** | `N=200/400/800` 拟合（`R²=1.000000`）+ 800 连发波形 | 赛题峰值 **4.00×**（`4.000` vs `1.000` 拍/轮，FU 延迟 2 拍）；`vdot16` 达 **16 MACs/拍**；背靠背 `vdot*.acc` RAW 环路精确 **7.000 拍**（4 路隐藏至 `1.750` 拍） |
| **L2 长内积** | `K=1024`（1,024 MACs，同程序热 Cache + 标量参考） | `vdot16.acc`（`366` 拍）相对 **对称 4 路最优 RVV（`vwmul+vwadd`，`586` 拍）1.60×**、相对 1 路强 RVV（`699` 拍）**1.91×**、相对 4 路 `e16,m2` RVV（`842` 拍）**2.30×**、相对 `vdot.vv`（`1,020` 拍）**2.79×**、相对标量（`2,085` 拍）**5.70×** |
| **L3 边缘 LLM GEMV** | W8A8 Linear `32×256`（同程序热 Cache + 标量参考 + 4/8 行消融） | `vdot16.acc` 同 4 行分块 **`1,623` 拍（5.05 MAC/拍，2.25× vs 4 行强 RVV / 9.83× vs 标量）**；**8 行分块消融 `1,407` 拍（5.82 MAC/拍）**，相对最优 4 行强 RVV（`3,654` 拍）**2.60×**、相对 `vdot.vv`（`7,053` 拍）**5.01×**、相对标量（`15,961` 拍）**11.34×**（指令压缩 **29.5×**） |
| **L3 Self-Attention** | `Q·K^T` `32×128`（同程序热 Cache + 标量参考 + 4/8 行消融） | `vdot16.acc` 同 4 行分块 **`964` 拍（4.25 MAC/拍，2.14× vs 4 行强 RVV / 8.69× vs 标量）**；**8 行分块消融 `838` 拍（4.89 MAC/拍）**，相对最优 4 行强 RVV（`2,065` 拍）**2.46×**、相对标量（`8,377` 拍）**10.00×** |
| **L3 端到端 Transformer 层** | 完整 W8A8 Decoder Layer（QKV+KV-Cache+Attn+SwiGLU+LMHead+Argmax） | `vdot16.acc` 8 行分块 **`6,027` 拍** vs 4 行强 RVV `11,287` 拍（**1.87×**）vs 标量 `23,178` 拍（**3.85×**），16 维词表 logits 与 Next-Token ID（`tok=11, top0=0x00007cb3`）**逐比特一致** |

---

## 三、仓库目录导航

```plain
finals/                 【总决赛定稿 finals_v7 — 推荐优先阅读】
  ├── deck/             14 页总决赛答辩 PPT（.pptx + .pdf）与生成脚本
  ├── docs/             总决赛技术升级报告（04）、修订版 02/03、数值表、答辩讲稿、Q&A 备忘录
  ├── patches/          洁净补丁：xiangshan-vdot-finals-v7.diff、VdotOpcode.scala、yunsuan-vdfull.diff、nemu-vdot-finals-v6.diff、binutils-2.42-vdot.diff
  ├── code/             通用内联宏 vdot_intrinsics.h、全部 v7 测试与公平 L1/L2/L3（含端到端 Transformer 层）基准、Verilator 翻转率测试台、45nm PPA 脚本
  ├── charts/           5 张 300-DPI 论文级配图（架构图、L2/L3 加速比、Roofline、流水线波形、45nm PPA）
  └── evidence/         45nm 演化结果（含 VLEN=128/256）、翻转率量化日志、binutils objdump 实测及全部 v7 实测日志摘要

docs/                   选拔赛三阶段原始归档文档（01/02/03 md + pdf）
rtl/                    选拔赛 RTL 补丁、波形分析脚本与译码互斥检查
nemu/                   选拔赛 NEMU 补丁（vdot.patch + difftest-flash-v2.patch）
tests/                  选拔赛测试与基准程序（定向、非法、随机、wave_min、flash 存根）
scripts/                选拔赛一键复现脚本（repro-stage1/2/3.sh、check-decode-disjoint.py、run-all.sh）
evidence/               选拔赛原始回归、波形窗口（vcd.gz）与综合证据
ref/                    点积独立 C 参考实现
```

---

## 四、复现方法

环境：Ubuntu 22.04，Verilator 5.x，JDK 17，Yosys 0.9（含 `yosys-abc`），RISC-V 交叉工具链（`riscv64-linux-gnu-gcc`）。

```bash
# 1. 选拔赛三阶段一键复现（默认读取 NOOP_HOME / NEMU_HOME）
bash scripts/repro-stage1.sh
bash scripts/repro-stage2.sh
bash scripts/repro-stage3.sh full

# 2. 总决赛 finals_v7 补丁与验证
#    在 XiangShan (base 16ae9ddcd) 上应用 finals/patches/xiangshan-vdot-finals-v7.diff、
#    VdotOpcode.scala 与 yunsuan-vdfull.diff，在 NEMU 上应用 nemu-vdot-finals-v6.diff，
#    在 GNU binutils 2.42 上应用 binutils-2.42-vdot.diff
python3 scripts/check-decode-disjoint.py --xs "$NOOP_HOME"
bash finals/code/synth/run_ppa5_buffered.sh finals_v7_minarea "$NOOP_HOME/build/rtl/VIMacU.sv"
```

---

## 五、口径与边界说明

1. **PPA 口径明确为 `VIMacU` 单执行单元级**：综合顶层为 `-top VIMacU -flatten`，45nm 映射采用开源 `NangateOpenCellLibrary_typical.lib`（`buffer; upsize; dnsize; topo; stime`，`WireLoad = "none"`，为综合后逻辑延迟估算，未含后端布线寄生）。
2. **Trap 路径验证口径**：香山 difftest 在异常陷入（trap）时与 NEMU 参考模型对 `mcause/mepc/mtval` 存在已知同步机制差异（`ecall` 对照同样失配，见 `evidence/final8/trap-diff-control.txt`），因此 16 项非法/`vstart` 陷阱用例在纯净 RTL 环境下通过自检 `mcause=2` 验证；全部 **480 项普通路径用例（`370` 主家族回归 + `110` `SEW=16`，`88,204` 条提交指令）**均通过逐指令 NEMU difftest 0 失配验证。
3. **编译期双开关隔离**：`Parameters.scala` 中 `hasVdot` 与 `hasVdotExt` 可独立关断；关闭时译码表自动过滤对应表项落回非法指令，硬件侧不例化任何归约逻辑。
