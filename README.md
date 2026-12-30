# 香山昆明湖 V2 自定义 `vdot` 指令设计与微架构优化

> **2026 CIE 全国 RISC-V 高水平创新及应用大赛（第二届）· 香山社区赛道总决赛**  
> **团队**：你可知我冷暖（陈炯、周振杨 · 武汉大学）

本项目在国产开源乱序处理器**香山昆明湖 V2**（完整 `DefaultConfig`，含 4 切片 L3 缓存）上，复用 `VIMacU` 既有的两颗 `VIMac64b` 乘法阵列，在不新增乘法器、不新增触发器、逻辑深度保持 58 级不变的前提下，实现赛题标准指令 `vdot.vv`（`0xFA20A1D7`），并通过编译期独立开关扩展出面向边缘 AI 推理（W8A8 / INT16）的五指令家族。

### 赛题三阶段交付物核验总表

| 赛题阶段与考核项 | 技术报告（在线 / PDF） | 对应补丁与源码 | 实测证据 |
|---|---|---|---|
| **阶段一**：环境部署、`hello xiangshan`、`vadd.vv` 波形（1.1–1.3） | [在线阅读](docs/01-阶段一-向量加法执行过程.md) · [PDF](docs/01-阶段一-向量加法执行过程.pdf) | [`stage1_vadd_demo.c`](code/tests/stage1_vadd_demo.c) | [`stage1_vadd_verify.txt`](evidence/stage1_vadd_verify.txt) |
| **阶段二**：`vdot.vv` 设计、RTL 实现、正/负/边界测试（2.1–2.3） | [在线阅读](docs/02-阶段二-设计与实现.md) · [PDF](docs/02-阶段二-设计与实现.pdf) | [`patches/`](patches/README.md) · [`code/tests/`](code/tests/) · [`code/verif/`](code/verif/) | [`difftest_family_370`](evidence/difftest_family_370.summary.txt) · [`traps_16`](evidence/traps_illegal_16.summary.txt) · [`formal_z3`](evidence/formal_z3_equiv.log) |
| **阶段三**：NEMU 协同仿真、基线实现、加速与 PPA 分析（3.1–3.3） | [在线阅读](docs/03-阶段三-协同仿真与性能.md) · [PDF](docs/03-阶段三-协同仿真与性能.pdf) | [`nemu-vdot.diff`](patches/nemu-vdot.diff) · [`code/bench/`](code/bench/) · [`code/synth/`](code/synth/) | [`evidence/README.md`](evidence/README.md)（全量索引） |
| **总决赛答辩 PPT（23 页）** | [`总决赛答辩.pdf`](deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf) · [`.pptx`](deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pptx) | [`build_finals_deck.py`](deck/build_finals_deck.py) · [`gen_charts.py`](deck/gen_charts.py) | [`charts/`](charts/) |

### 核心结果一览（区分赛题底线与满载扩展）

| 维度 | 实测结果 | 证据 |
|---|---|---|
| 赛题底线 `vdot.vv`（`hasVdotExt=false`） | 45nm 单 `VIMacU` 面积 **+1.46%**（0 新乘法器 / 0 新 DFF / 58 级），L1 相对 4 指令参考环 **4.00×**（2 拍延迟、1 条/拍） | [PPA](evidence/ppa_vlen128_contest_min.txt) · [L1](evidence/bench_l1_peak.summary.txt) |
| 满载扩展家族（`hasVdotExt=true`） | 单 `VIMacU` 面积 **+4.62%**（恒 58 级）；`vdot16.acc` 对标 4 路强优化 RVV：L2 **1.60×**，GEMV 4KB **2.12×** / 128KB **2.66×**，`stories260K` **1.77×**（4 行）/ **2.02×**（8 行） | [PPA](evidence/ppa_vlen128_final.txt) · [模型](evidence/bench_stories260k_llm.summary.txt) |
| 关键路径时序（OpenSTA S2） | `vdFull` 旁路将延迟从 3.034 ns 降至 **2.286 ns**（-24.7%，较原版 2.157 ns 增 0.129 ns），同步减少面积 1,282 µm² | [四点 STA](evidence/opensta_vlen128_4pt.txt) |
| 四层验证与 `VLEN` 双向缩放 | 全核锁步 88,143 指令 0 错，非法陷阱 16/16 通过，Z3 12/12 UNSAT，`VLEN=64/128/256` 各 10⁶ 级随机 0 错 | [证明](evidence/formal_z3_equiv.log) · [索引](evidence/README.md) |

---

## 一、指令家族与译码互斥

通过 `Parameters.scala` 中两个独立编译期开关 `hasVdot`（赛题底线）与 `hasVdotExt`（扩展家族）隔离功能。五条指令均编码于 `OP-V = 0x57`、`OPMVV (funct3=010)`、`vm = 1`：

| 指令 | `funct6` | 示例机器码 (`v3,v2,v1`) | 支持 `SEW` | 单拍语义（`VLEN=128`） | `vdRen` |
|---|---:|---:|---|---|---:|
| **`vdot.vv`**（赛题底线） | `0x3E` | `0xFA20A1D7` | 仅 `e8` | 8×int8 点积写入 `vd[31:0]`，高 96 位清零 | `F` |
| `vdot.acc.vv` | `0x39` | `0xE620A1D7` | `e8` | 8×int8 点积累加至 `vd[31:0]`，高 96 位清零 | `T` |
| `vdot16.vv` | `0x2E` | `0xBA20A1D7` | `e8 / e16` | 16×int8 或 8×int16 点积写入 `vd[31:0]` | `F` |
| `vdot16.acc.vv` | `0x16` | `0x5A20A1D7` | `e8 / e16` | 16×int8 或 8×int16 点积累加至 `vd[31:0]` | `T` |
| `vdot2.vv` | `0x15` | `0x5620A1D7` | `e8` | 双路独立 8×int8 写入 `vd[31:0]` 与 `vd[63:32]` | `F` |

静态译码检查脚本 [`check-decode-disjoint.py`](scripts/check-decode-disjoint.py) 对香山 `VecDecoder` 全表 **471 条指令（110,685 对）** 逐位验证 0 重叠，且在 `OP-V (funct6, funct3)` 槽位与社区 `Zvdot4a8i` 草案无冲突（见 [`decode_disjoint.txt`](evidence/decode_disjoint.txt)）。软件侧配套提供 GNU Binutils 2.42 汇编/反汇编补丁 [`binutils-2.42-vdot.diff`](patches/binutils-2.42-vdot.diff)（实测反汇编见 [`objdump_vdot_demo.txt`](evidence/objdump_vdot_demo.txt)）与 C 内联宏 [`vdot_intrinsics.h`](code/include/vdot_intrinsics.h)。

---

## 二、微架构数据流与三处核心优化

### 2.1 逐条指令硬件位宽数据流

五条指令全部复用 `VIMacU` 既有的两颗 `VIMac64b`（每颗内置 64 位宽 Booth-Radix4 + Wallace 乘法阵列及两级流水寄存器），维持原版 **2 拍执行延迟、1 条/拍吞吐**。

#### 1. 赛题底线 `vdot.vv` 与累加扩展 `vdot.acc.vv`（8×int8）

![vdot 与 vdot.acc 数据流](charts/fig01_dataflow_base.png)

#### 2. 满载扩展 `vdot16 / vdot16.acc`（16×int8 / 8×int16）与双路 `vdot2.vv`

![vdot16 数据流](charts/fig02_dataflow_vdot16.png)

![vdot2 数据流](charts/fig03_dataflow_vdot2.png)

#### 3. 硬件复用边界

![复用边界图](charts/fig04_reuse_boundary.png)

---

### 2.2 时序优化：`vdFull` 寄存器直出旁路

- **瓶颈**：早期从标准端口 `VIMac64b.io.vd` 取低半区乘积时，信号串行经过定点指令（如 `vsmul`）使用的舍入、饱和与条件判断电路，OpenSTA S2 路径从原版 2.157 ns 增至 3.034 ns（+40.7%）。
- **改动**：在 `YunSuan/VIMac64b.scala` 增加 4 行只读连线 `io.vdFull := walOut`，从 S2 寄存器 Q 端直接旁路送入归约树，常规 RVV 路径保持不变。
- **效果**：OpenSTA S2 延迟降至 **2.286 ns**（-24.7%，仅较原版增 0.129 ns）；因时序压力缓解、综合器减少大驱动单元替换，单单元面积同步减少 **1,282 µm²**。

![vdFull 寄存器直出旁路时序优化](charts/fig05_vdfull_bypass.png)

---

### 2.3 面积优化：高半区 19 位 Baugh-Wooley 偏置树

- **瓶颈**：高半区 8 个有符号 `int16` 乘积若直接符号扩展到 32 位压缩，高 13 位全加器均用于处理冗余符号位。
- **入口加偏置**：用 8 个反相器将每个乘积的符号位 `bit15` 取反（等价于每项加 `2¹⁵`，转为正无符号数）；8 项最大和为 393,216（小于 `2¹⁹`），不发生溢出，压缩树宽缩至 **19 位**。
- **出口零延迟抵消**：总偏置 `+2¹⁸` 按指令分两条路消除：`vdot16 / vdot16.acc` 通过并行 14 位减法器 `oldVd[31:18] - 1` 折叠进 `oldVd` 支路；`vdot2.vv` 高路则仅用 1 个反相器取反 `bit18` 还原符号位。

![19b 偏置树一加一减数据流](charts/fig06_19b_bias_flow.png)

---

### 2.4 动态功耗优化：两级操作数隔离门控

- **瓶颈**：两颗 `VIMac64b` 为常规 RVV 与 `vdot` 家族共用，未加隔离时常规向量指令每拍均会驱动后级归约树翻转（无效翻转率 41.07%）。
- **改动**：在 32b CSA 与高半区 19b CSA 入口分别增设按需置零门控（`enE8` 与 `highNeedE8`），非对应模式下整棵树输入锁零。
- **实测**（[`verilator_unit_vlen128.log`](evidence/verilator_unit_vlen128.log)）：纯常规 RVV 翻转率降至 **0.00%**（-100%），8 路 `vdot.acc` 高半区归零（总翻转 -24.38%），10% `vdot` 混合流量净降 **78.82%**，全部工况 `OUT_DIFF=0`。

![操作数隔离门控](charts/fig07_operand_isolation.png)

---

## 三、端到端性能、45nm PPA 与 `VLEN` 缩放

### 3.1 全栈性能实测（完整 `DefaultConfig`，含 4 切片 L3）

评测从 L1 稳态微基准覆盖至跨 64KB L1D 访存墙 GEMV 与真实 5 层预训练小模型 `stories260K`；L2 起均以手写 4 路展开强优化 RVV 为基线：

![L2 长内积 + GEMV 访存墙 + stories260K 实测](charts/fig09_l2_l3_speedup.png)

| 基准与规模 | 对比基线 | 基线周期 | `vdot16.acc`（同分块） | 加速比 | 证据 |
|---|---|---:|---:|---:|---|
| L1 峰值吞吐（R²=1.0） | 4 指令参考环 | 4.000 拍/轮 | 1.000 拍/轮 | **4.00×** | [日志](evidence/bench_l1_peak.summary.txt) |
| L2 长内积（K=1024） | 4 路强优化 RVV | 586 拍 | 366 拍 | **1.60×** | [日志](evidence/bench_l2_long_dot.summary.txt) |
| GEMV 4KB（热 L1D） | 4 行强优化 RVV | 1,993 拍 | 941 拍 | **2.12×** | [日志](evidence/bench_gemv_memwall.summary.txt) |
| GEMV 128KB（超 L1D） | 4 行强优化 RVV | 59,007 拍 | 22,186 拍 | **2.66×** | [日志](evidence/bench_gemv_memwall.summary.txt) |
| W8A8 代理微层（11,776 MACs） | 4 行强优化 RVV | 11,326 拍 | 6,084 拍 | **1.86×** | [日志](evidence/bench_l3_proxy_layer.summary.txt) |
| 真实 5 层 `stories260K` 整网 | 4 行强优化 RVV | 562,401 拍 | 317,060 拍 | **1.77×** | [日志](evidence/bench_stories260k_llm.summary.txt) |

关键观察与消融结果：

- **L1 流水与 RAW 延迟**：800 条连续突发波形（[`wave_800_burst.txt`](evidence/wave_800_burst.txt)，时序图见 [`fig08`](charts/fig08_waveform_burst.png)）实测收发恒差 2 拍、稳态 1.000 拍/条。单路 `vdot16.acc` 写后读环路为 7.000 拍，4 路交错累加可摊至 1.750 拍。
- **L2 扩展必要性**：仅用赛题 8 路 `vdot.vv` 耗时 1,020 拍，慢于 4 路强优化 RVV（586 拍）。引入 `.acc` 原地累加与 16 路满载后降至 366 拍（相对强 RVV **1.60×**，相对标量 **5.70×**）。
- **GEMV 访存墙与发射带宽**：4KB 热 L1D 下 8 行分块更快（814 拍 / 2.45×），而权重跨过 64KB L1D 后 4 行反超 8 行（128KB 时 22,186 vs 22,805 拍，达 5.91 MAC/拍）。发射带宽诊断（[`bench_issue_bw.summary.txt`](evidence/bench_issue_bw.summary.txt)）测得独立 `vdot16.acc` 0.95 拍/条、独立 `vle8` 1.02 拍/条、交替配对 1.94–2.09 拍/对（上限约 8.00 MAC/拍），说明 GEMV 受限于单核向量发射端口带宽而非 `vdot` 执行延迟。针对 128KB 拐点的独立硬件 `[PERF]` 计数器消融（[`bench_gemv_perf_ablation.summary.txt`](evidence/bench_gemv_perf_ablation.summary.txt)）证实：两者主缺失数几乎相同（2,050 vs 2,052），但 8 行并发流使 L1 Stride 预取高置信跟踪下降 43.7%、次级缺失合并减半（0.53×），将 MissQueue 占位推高至 1.52×、L2 切片 A→D 排队延迟推高至 2.19×（单次主缺失 7.04 → 15.43 拍）、L1D 回填总延迟增加 78.7%，从而抵消了少执行 3,131 条指令的收益。
- **真实模型端到端**：5 层 `stories260K` 包含完整 FP32 RMSNorm、RoPE、Softmax 与 SwiGLU 算子。4 行同分块耗时 317,060 拍（**1.77×**，指令数 -10.5%），8 行分块耗时 278,279 拍（**2.02×**），2-token 生成 `" Once upon"` 且末步 512 维 logits 与强 RVV 逐比特一致。

---

### 3.2 Nangate 45nm PPA 与 OpenSTA 时序（`VLEN=128`）

以下四组配置均在同口径（`perfVec` 裁剪、单 `VIMacU`）下测得，触发器恒为 **1,840 个（0 新增 DFF）**，通用逻辑深度 `ltp` 恒为 **58 级（+0 级）**：

![45nm PPA 与 OpenSTA 四点演进](charts/fig10_ppa_45nm.png)

| 配置 | 面积 (µm²) | 相对基线 | ABC 延迟 / Fmax | OpenSTA S2 (2.0ns) | 证据 |
|---|---:|---:|---:|---:|---|
| Baseline（原版） | 81,328 | 基准 | 1.517 ns / 659.2 MHz | 2.157 ns (`res[63]`) | [PPA](evidence/ppa_vlen128_baseline.txt) |
| Contest-Min（选拔赛归档快照） | 82,518 | +1.46% | 1.644 ns / 608.4 MHz | 2.875 ns (`res[18]`) | [PPA](evidence/ppa_vlen128_contest_min.txt) |
| `pre_bypass`（绕开舍入链前） | 86,365 | +6.19% | 1.689 ns / 592.0 MHz | 3.034 ns (`res[31]`) | [PPA](evidence/ppa_vlen128_pre_bypass.txt) |
| **最终版（`vdFull` 直出）** | **85,083** | **+4.62%** | **1.569 ns / 637.3 MHz** | **2.286 ns (`res[63]`)** | [PPA](evidence/ppa_vlen128_final.txt) · [STA](evidence/opensta_vlen128_4pt.txt) |

---

### 3.3 `VLEN = 64 / 128 / 256` 双向参数化缩放

使用同一套最终版 RTL 代码生成三档真实网表，每档完成 1,050,000 次 Verilator 随机验证（合计 **3,150,000 向量 0 错**），通用逻辑深度恒为 **58 级**：

| `VLEN` | 阵列与定位 | 基线面积 (µm²) | 最终版面积 (µm²) | 面积增量 | 证据 |
|---:|---|---:|---:|---:|---|
| **64** | 1 颗 `VIMac64b`（`Zve64x` 超低功耗下界） | 48,039 | 49,963 | **+4.01%** | [基线](evidence/ppa_vlen64_baseline.txt) · [最终](evidence/ppa_vlen64_final.txt) · [STA](evidence/opensta_vlen64.txt) · [随机](evidence/verilator_unit_vlen64.log) |
| **128** | 2 颗 `VIMac64b`（昆明湖默认配置） | 81,328 | 85,083 | **+4.62%** | [基线](evidence/ppa_vlen128_baseline.txt) · [最终](evidence/ppa_vlen128_final.txt) · [STA](evidence/opensta_vlen128_4pt.txt) · [随机](evidence/verilator_unit_vlen128.log) |
| **256** | 4 颗 `VIMac64b`（高吞吐 32×int8/拍） | 170,333 | 177,399 | **+4.15%** | [基线](evidence/ppa_vlen256_baseline.txt) · [最终](evidence/ppa_vlen256_final.txt) · [STA](evidence/opensta_vlen256.txt) · [随机](evidence/verilator_unit_vlen256.log) |

---

## 四、四层验证闭环

| 验证层次 | 覆盖内容 | 结果 | 证据 |
|---|---|---|---|
| 全核锁步 DiffTest | 主家族 370 断言 + `SEW=16` 110 断言，共 88,143 提交指令（含三源别名、8 连 RAW、`2¹⁸` 借位与既有 `VIMacU` 回归） | **0 失配** | [主家族](evidence/difftest_family_370.summary.txt) · [SEW16](evidence/difftest_sew16_110.summary.txt) |
| 非法配置陷阱自检 | `vm=0`、越界 `SEW`、`LMUL≠m1`、`vstart=1/4/16` 共 16 项（纯净 RTL 断言 `mcause=2`） | **16/16 PASS** | [日志](evidence/traps_illegal_16.summary.txt) |
| Verilator 单元随机 | `VLEN=64/128/256` 各 7 种 `(op, SEW)` × 15 万次随机，叠加 4 组操作数隔离翻转率 | **3,150,000 0 错** | [V128](evidence/verilator_unit_vlen128.log) · [V64](evidence/verilator_unit_vlen64.log) · [V256](evidence/verilator_unit_vlen256.log) |
| Z3 形式化证明 | 算术归约数据通路模型（CSA 压缩、19b 零溢出、偏置抵消、`vdot2` 反相器还原及 7 种合法模式） | **12/12 UNSAT** | [日志](evidence/formal_z3_equiv.log) |

---

## 五、目录结构与复现步骤

### 5.1 目录结构

```plain
deck/         23 页总决赛答辩 PPT（.pptx / .pdf）、PPT 素材（assets/）、生成与定量绘图脚本
docs/         01–03 三阶段技术报告（.md / .pdf，内嵌数据流与实测图表）
patches/      香山 RTL、YunSuan、NEMU、VLEN 缩放与 Binutils 2.42 补丁及应用说明（README.md）
code/
  ├── include/  裸机启动脚手架（baremetal.h、link_finals.ld）与 C 内联宏（vdot_intrinsics.h）
  ├── tests/    阶段一（vadd）与阶段二/三全核 DiffTest、非法陷阱测试源码
  ├── bench/    L1–L3 性能基准源码、stories260K 量化导出与统一编译脚本（build_all.sh）
  ├── verif/    Verilator 单元级百万随机（VLEN=64/128/256）与操作数隔离翻转率验证
  ├── formal/   Z3 算术归约数据通路形式化证明模型与运行脚本
  └── synth/    Nangate 45nm ABC 综合与 OpenSTA 四点脚本及归档顶层（rtl_tops/）
scripts/      译码互斥校验（check-decode-disjoint.py）、离线证据核验（verify_evidence.py）与全核一键测试（run_all_emu_tests.sh）
charts/       fig01–fig10 全部数据流、优化与实测图（src/ 含 fig01–fig07 的 HTML/SVG 源文件）
evidence/     按实验归档的全部实测日志与 1:1 映射索引（README.md）
```

### 5.2 快速复现

依赖环境：Ubuntu 22.04，Verilator 5.x，JDK 17，Yosys 0.9（含 `yosys-abc`），OpenSTA 2.0.17，Z3 4.8+，`riscv64-linux-gnu-gcc`。Nangate45 标准单元库 `NangateOpenCellLibrary_typical.lib` 可从开源 [OpenROAD-flow-scripts (`nangate45`)](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/tree/master/flow/platforms/nangate45/lib) 获取。

```bash
# 0. 零依赖离线一键核验（0.2 秒重算全部加速比、PPA 增量、验证总数与仓库 0 断链）
python3 scripts/verify_evidence.py

# 1. 设置环境路径
export NOOP_HOME="$HOME/xs-env/XiangShan"
export NEMU_HOME="$HOME/xs-env/NEMU"
export NANGATE_LIB="/path/to/NangateOpenCellLibrary_typical.lib"
export PPA_OUT="/tmp/vdot_ppa_out"

# 1. 应用补丁（XiangShan base 16ae9ddcd；NEMU base a48a11f；详情见 patches/README.md）
git -C "$NOOP_HOME" apply "$PWD/patches/xiangshan-vdot.diff"
git -C "$NOOP_HOME/yunsuan" apply "$PWD/patches/yunsuan-vdfull.diff"
git -C "$NEMU_HOME" apply "$PWD/patches/nemu-vdot.diff"

# 2. 生成 RTL 并构建全核仿真器与 NEMU 参考库
make -C "$NOOP_HOME" verilog -j"$(nproc)" JVM_XMX=16G
make -C "$NEMU_HOME" riscv64-xs-ref_defconfig && make -C "$NEMU_HOME" -j"$(nproc)"
make -C "$NOOP_HOME" emu -j"$(nproc)" JVM_XMX=16G

# 3. 译码互斥检查（471 表项 / 110,685 对 / Zvdot4a8i 槽位校验）
python3 scripts/check-decode-disjoint.py --xs "$NOOP_HOME"

# 4. 编译并运行阶段一、全核锁步 DiffTest 与 16 项纯净 RTL 陷阱自检
bash code/bench/build_all.sh /tmp/vdot_bins
bash scripts/run_all_emu_tests.sh /tmp/vdot_bins

# 5. 运行性能基准（含 L1/L2/GEMV/发射带宽/代理微层及 bench_gemv_perf_ablation_m{0,1,2}.bin）
"$NOOP_HOME/build/emu" -i /tmp/vdot_bins/bench_l1_peak.bin --no-diff
"$NOOP_HOME/build/emu" -i /tmp/vdot_bins/bench_l2_long_dot.bin --no-diff

# 6. 45nm PPA 与 OpenSTA 四点核验（使用 code/synth/rtl_tops/ 下同口径 perfVec 裁剪归档顶层）
for pair in "baseline:VIMacU-baseline.sv" "contest_min:VIMacU-contest-min.sv" \
            "pre_bypass:VIMacU-pre-bypass.sv" "final:VIMacU-final.sv"; do
  tag="${pair%%:*}"; sv="${pair##*:}"
  bash code/synth/run_ppa_nangate45.sh "$tag" "code/synth/rtl_tops/$sv" "$NOOP_HOME/build/rtl"
  bash code/synth/run_opensta_4pt.sh   "$tag" "code/synth/rtl_tops/$sv" "$NOOP_HOME/build/rtl"
done

# 7. Z3 形式化证明 + Verilator 百万随机与操作数隔离翻转率
bash code/formal/run_formal_vdot.sh
bash code/verif/run_verilator_unit.sh "$NOOP_HOME/build/rtl"
```

<details>
<summary>可选：从上游重新生成 <code>stories260K</code> W8A8 权重头文件并运行</summary>

上游权重来源：[karpathy/tinyllamas/stories260K](https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K)
- `stories260K.bin` SHA-256：`b0a507e7ad0f626624f17112325e66691f9076d622e1d3274d103d00299f2696`
- `tok512.bin` SHA-256：`037cb335abb25d1fa9e8ecae30ed2a3a8ace9302862ebcdc05d51a6bbb10c312`

```bash
python3 code/bench/gen_stories260k_q8.py --bin stories260K.bin --tok tok512.bin --out /tmp/stories260k_q8.h
bash code/bench/build_all.sh /tmp/vdot_bins
"$NOOP_HOME/build/emu" -i /tmp/vdot_bins/bench_stories260k_llm.bin --no-diff
```

</details>

---

## 六、口径与边界说明

- **PPA 与时序口径**：Nangate 45nm 单 `VIMacU` 综合后估算，不替代后端签核。`code/synth/rtl_tops/` 归档了移除仅用于仿真性能计数器的 `io_perf_*` 端口后的同口径顶层网表。OpenSTA 四点均无 Tcl/netlist 报错，但在 2.0 ns 参考约束下存在负 slack（最终版 WNS -0.46 ns / TNS -539.41 ns），用于同口径相对演进评估。
- **验证与模型边界**：Z3 证明针对新增算术归约数据通路模型对 ISA 规格的等价性，全核接口与异常由 DiffTest 与 10⁶ 级 Verilator 随机覆盖。`stories260K` 为真实预训练 5 层算法验证小模型，末步 logits 与同代码 RVV 逐比特一致。
- **工具链、位宽与许可证边界**：Binutils 与 NEMU 补丁为赛题本地定制件。全核协同仿真基于 `VLEN=128`，`VLEN=64 / 256` 完成了真实 RTL 生成、10⁶ 级单元随机与 45nm 综合/OpenSTA 评估。许可证划分见 [`LICENSE`](LICENSE)（本仓原创内容与香山/NEMU 补丁遵循 Mulan PSL v2，`patches/binutils-2.42-vdot.diff` 遵循 GPL-3.0-or-later）。
