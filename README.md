# 香山昆明湖 V2 自定义 `vdot` 指令设计与微架构优化

> **2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 香山社区赛道总决赛**  
> **团队**：你可知我冷暖（陈炯、周振杨，武汉大学） · **版本**：`finals-v9.0-final`

基于国产开源处理器 **香山昆明湖 V2**（完整 `DefaultConfig`，含 4 切片 L3），在 **0 新增乘法器、0 新增触发器、0 新增流水级** 的约束下，复用 `VIMacU` 既有双 `64×64` Booth 阵列，实现赛题标准 `vdot.vv`（`0xFA20A1D7`）及面向边缘 LLM 推理的 `SEW=8/16` 五指令家族。

- **极简复用与时序优化**：共享主 32b CSA + Baugh-Wooley 19b 无符号高半区 + `vdFull(63,0)` 寄存器直出旁路，单 `VIMacU` 45nm 面积仅 `+4.62%`（`ltp=58` 级不变，ABC 延迟 `+3.44%`，OpenSTA S2 较旧版直降 `24.7%`）。
- **全维验证闭环**：完整 `DefaultConfig` 锁步 NEMU DiffTest（`88,199` 指令 0 失配，`480` 断言）+ `16` 项陷阱自检 + `105 万` 次 Verilator 单元随机 + Z3 算术模型 `12/12 UNSAT` + `471` 条译码 0 冲突。
- **真实模型与跨级访存实测**：W8A8 GEMV 跨 64KB L1D（4KB→128KB）同 4 行加速 **`2.12× → 2.66×`**；真实 5 层 `stories260K`（真 FP32 RMSNorm/RoPE/Softmax/SwiGLU）生成 `" Once upon"` 同 4 行 **`1.77×`**、8 行 **`2.02×`**。
- **工具链与开关隔离**：提供 GNU `binutils 2.42` 汇编/反汇编补丁、通用内联宏 `vdot_intrinsics.h` 及 `hasVdot` / `hasVdotExt` 编译期双开关。

---

## 快速导航

**评委速览（推荐先看这两份）**
- 20 页总决赛解题思路与答辩 PPT：[`deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf`](deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf)（同目录含 `.pptx`）
- 3 页总决赛核心技术报告：[`docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf`](docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf)（同目录含 `.md`）

**三阶段技术文档**
- 阶段一 · 向量加法流水线分析：[`docs/01-阶段一-向量加法执行过程.pdf`](docs/01-阶段一-向量加法执行过程.pdf)
- 阶段二 · 指令设计与硬件实现：[`docs/02-阶段二-设计与实现.pdf`](docs/02-阶段二-设计与实现.pdf)
- 阶段三 · 协同仿真与基础性能：[`docs/03-阶段三-协同仿真与性能.pdf`](docs/03-阶段三-协同仿真与性能.pdf)

---

## 核心实测结果

### 1. 指令家族与编码（`OP-V = 0x57`, `OPMVV`, `vm = 1`）

| 指令 | `funct6` | 示例机器码 (`v3,v2,v1`) | 支持 `SEW` | 核心语义 |
|---|---:|---:|---|---|
| **`vdot.vv`**（赛题标准） | `0x3E` | `0xFA20A1D7` | 严格 `SEW=8` | 8×int8 点积 → `vd[31:0]`，高位清零，`vdRen=F` |
| `vdot.acc.vv` | `0x39` | `0xE620A1D7` | `SEW=8` | 8×int8 累加至 `vd[31:0]`，`vdRen=T` |
| `vdot16.vv` | `0x2E` | `0xBA20A1D7` | `SEW=8 / 16` | 16×int8 或 8×int16 满载点积，`vdRen=F` |
| `vdot16.acc.vv` | `0x16` | `0x5A20A1D7` | `SEW=8 / 16` | 16×int8 或 8×int16 满载累加，`vdRen=T` |
| `vdot2.vv` | `0x15` | `0x5620A1D7` | `SEW=8` | 双路独立 8×int8 → `vd[63:0]`，`vdRen=F` |

> 全家族 `471` 条 `VecDecoder` 表项（`110,685` 对）0 重叠，与 `Zvdot4a` v0.7 草案在 `OP-V=0x57 (funct6, funct3)` 槽位 0 重叠（与厂商扩展 `xtheadvector` 互斥）。见 [`evidence/decode-disjoint-v8.txt`](evidence/decode-disjoint-v8.txt)。

### 2. Nangate 45nm PPA 与时序（单 `VIMacU`，综合后估算）

| 配置（`perfVec` 裁剪，`1,840` seq） | 面积 (`µm²`) | 相对基线 | 逻辑级数 `ltp` | ABC 延迟 / Fmax | OpenSTA S2 (2.0ns SDC) |
|---|---:|---:|---:|---:|---:|
| Baseline（原版） | `81,328` | 基准 | `58` | `1.517 ns` / `659.2 MHz` | `2.157 ns` (`res[63]`) |
| Contest-Min (`19-bit`) | `82,518` | `+1.46%` | `58` | `1.644 ns` / `608.4 MHz` | `2.875 ns` (`res[18]`) |
| `finals_v7`（旧 `io.vd`） | `86,365` | `+6.19%` | `58` | `1.689 ns` / `592.0 MHz` | `3.034 ns` (`res[31]`) |
| **`finals_v8`（`vdFull` 直出）** | **`85,083`** | **`+4.62%` (0 新 DFF)** | **`58`** | **`1.569 ns` (`+3.44%`) / `637.3 MHz`** | **`2.286 ns` (`res[63]`, `-24.7%`)** |

- **操作数隔离翻转率**（Verilator 监控 `vdot` 内部 82 线 / 1,917 bit，全负载 `OUT_DIFF=0`）：纯 RVV 无效翻转 `41.07% → 0.00%`（`-100%`），8 元素 `vdot.acc` 高半区 `-100%`（整体 `-24.38%`），10% `vdot16.acc` + 90% RVV 混合净降 **`78.82%`**。见 [`evidence/v8_verilator_unit.log`](evidence/v8_verilator_unit.log)。
- **`VLEN=64 / 128 / 256` 双向实测缩放**（同口径 `perfVec` 裁剪，各跑 1,050,000 次 Verilator 随机 0 失配，合计 **3,150,000 向量 0 错**）：
  - `VLEN=64`（1×`VIMac64b` 下界）：`48,039 → 49,963 µm²`（**`+4.01%`**，`ltp=58` 不变，ABC `1.511 → 1.500 ns`）；
  - `VLEN=128`（2×`VIMac64b` 默认）：`81,328 → 85,083 µm²`（**`+4.62%`**，`ltp=58` 不变，ABC `1.517 → 1.569 ns`）；
  - `VLEN=256`（4×`VIMac64b` 高吞吐）：`170,333 → 177,399 µm²`（**`+4.15%`**，`ltp=58` 不变，ABC `1.530 → 1.562 ns`）。

### 3. 多层验证闭环（完整 `DefaultConfig`）

| 验证层次 | 规模与覆盖 | 结果 | 证据 |
|---|---|---|---|
| 全核锁步 DiffTest | `370` 主家族 + `110` `SEW=16` = `480` 断言，`88,199` 提交指令 | **0 失配** | [`v8_family_diff.summary.txt`](evidence/v8_family_diff.summary.txt) / [`v8_sew16_diff.summary.txt`](evidence/v8_sew16_diff.summary.txt) |
| 非法配置陷阱 | `16` 项（`vm=0` / 越界 `SEW` / `LMUL≠m1` / `vstart≠0`） | **`16/16` PASS** | [`v8_traps.summary.txt`](evidence/v8_traps.summary.txt) |
| RTL 单元随机 | `VIMacU-finals-v8` 全部 7 种 `(op, SEW)` 各 `150,000` 向量 | **`1,050,000` 0 错** | [`v8_verilator_unit.log`](evidence/v8_verilator_unit.log) |
| Z3 形式化证明 | 算术数据通路模型对 ISA 规格（给定 `S_hi` 值域） | **`12/12 UNSAT` + `2/2 SAT`** | [`v8_formal_equiv.log`](evidence/v8_formal_equiv.log) |

### 4. 性能实测（完整 `DefaultConfig` 含 4 切片 L3）

| 基准 | 基线 | `vdot16.acc`（同分块） | 8 行消融 / 备注 | 证据 |
|---|---|---|---|---|
| **L1 峰值与 RAW** | 自建 4 指令环 `4.000` 拍/轮 | `1.000` 拍/轮（**`4.00×`**） | 背靠背 RAW `7.000` 拍，4 路交错 `1.750` 拍 | [`v7_l1_peak.summary.txt`](evidence/v7_l1_peak.summary.txt) |
| **L2 长内积 `K=1024`** | 对称 4 路强 RVV `586` 拍 | `366` 拍（**`1.60×`** vs RVV / `5.70×` vs 标量） | `2.80 MAC/拍` | [`v7_l2_strong.summary.txt`](evidence/v7_l2_strong.summary.txt) |
| **GEMV 4KB→128KB** | 4 行强 RVV `1,993→59,007` 拍 | `941→22,186` 拍（**`2.12× → 2.66×`**） | 128KB 达 `5.91 MAC/拍`；64KB 起 4 行反超 8 行 | [`v8_gemv_memwall.summary.txt`](evidence/v8_gemv_memwall.summary.txt) |
| **W8A8 代理微层** | 4 行强 RVV `11,326` 拍 | `6,084` 拍（**`1.86×`** / `3.83×` vs 标量） | `11,776 MACs` | [`v8_l3_llm_block.summary.txt`](evidence/v8_l3_llm_block.summary.txt) |
| **真实 5 层 `stories260K`** | 4 行强 RVV `562,401` 拍 | `317,060` 拍（**`1.77×`**，指令 `-10.5%`） | 8 行 `278,279` 拍（**`2.02×`**）；生成 `" Once upon"` | [`v8_stories260k.summary.txt`](evidence/v8_stories260k.summary.txt) |

> 发射带宽边际斜率诊断（`128−64` 扣固定开销）：纯 `vdot16.acc` `0.95`、纯 `vle8.v` `1.02`、交替配对 `1.94–2.09` 拍/对（≈1.0 向量指令/拍），支持后端向量发射为主导瓶颈的判断（[`v8_issue_bw.summary.txt`](evidence/v8_issue_bw.summary.txt)）。

---

## 目录结构

```plain
deck/       20 页解题思路与答辩 PPT（.pptx / .pdf）及图表与 PPT 生成脚本
docs/       01–03 三阶段技术报告 + 04 总决赛核心技术报告（.md / .pdf）
patches/    RTL、YunSuan、NEMU、Binutils 2.42 及 VLEN=256 实验补丁
code/       内联宏、Z3 证明、测试与 L1–L3 基准、Verilator 单元测试、45nm PPA/OpenSTA 脚本与归档顶层
scripts/    静态译码互斥穷举校验脚本 check-decode-disjoint.py
charts/     5 张 300-DPI 图表
evidence/   PPA、OpenSTA、Z3、翻转率、反汇编与全核仿真日志摘要
```

---

## 复现步骤

依赖环境：Ubuntu 22.04，Verilator 5.x，JDK 17，Yosys 0.9（含 `yosys-abc`），OpenSTA 2.0.17，Z3 4.8+，`riscv64-linux-gnu-gcc`。

```bash
# 0. 设置路径（非交互 shell 需显式导出）
export NOOP_HOME="$HOME/xs-env/XiangShan"
export NANGATE_LIB="$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib"
export PPA_OUT="/tmp/vdot_ppa_out"

# 1. 应用补丁（XiangShan base 16ae9ddcd；NEMU base a48a11f；GNU binutils 2.42）
git -C "$NOOP_HOME" apply "$PWD/patches/xiangshan-vdot-finals-v8.diff"
cp patches/VdotOpcode.scala "$NOOP_HOME/src/main/scala/xiangshan/backend/fu/wrapper/VdotOpcode.scala"
git -C "$NOOP_HOME/yunsuan" apply "$PWD/patches/yunsuan-vdfull.diff"

# 2. 静态译码互斥检查（471 表项 / 110,685 对 / Zvdot4a v0.7 槽位校验）
python3 scripts/check-decode-disjoint.py --xs "$NOOP_HOME"

# 3. 45nm PPA + OpenSTA（使用 code/synth/rtl_tops/ 下 4 个 perfVec 裁剪归档顶层）
bash code/synth/run_ppa5_buffered.sh baseline    code/synth/rtl_tops/VIMacU-baseline.sv    "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh contest_min code/synth/rtl_tops/VIMacU-contest-min.sv "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh finals_v8   code/synth/rtl_tops/VIMacU-finals-v8.sv   "$NOOP_HOME/build/rtl"
bash code/synth/run_opensta_3pt.sh   finals_v8   code/synth/rtl_tops/VIMacU-finals-v8.sv   "$NOOP_HOME/build/rtl"

# 4. 形式化证明 + 基准编译 + Verilator 百万随机与翻转率
bash code/formal/run_formal_vdot.sh
bash code/bench/build_all.sh /tmp/vdot_bins
bash code/bench/run_verilator_unit.sh "$NOOP_HOME/build/rtl"
```

> 可选：生成真实 `stories260K` W8A8 头文件（上游 [karpathy/tinyllamas/stories260K](https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K)）：  
> `stories260K.bin` SHA-256：`b0a507e7ad0f626624f17112325e66691f9076d622e1d3274d103d00299f2696`  
> `tok512.bin` SHA-256：`037cb335abb25d1fa9e8ecae30ed2a3a8ace9302862ebcdc05d51a6bbb10c312`  
> ```bash
> python3 code/bench/gen_stories260k_q8.py --bin stories260K.bin --tok tok512.bin --out /tmp/stories260k_q8.h
> bash code/bench/build_all.sh /tmp/vdot_bins
> ```

---

## 口径与边界说明

- **PPA 与时序口径**：单 `VIMacU` 综合后估算（非后端 sign-off）。OpenSTA 4 点脚本均无 Tcl/netlist Error，但 `2.0 ns` 约束未收敛（`finals_v8` WNS `−0.46 ns` / TNS `−539.41 ns`），仅供综合后相对演进评估。归档的 4 个 `perfVec` 裁剪顶层均为 `1,836 DFF_X1 + 4 DFFR`（0 新增 DFF）；完整带 `perfVec` 的 `build/rtl/VIMacU.sv` 额外含 `1,154` bit 调试寄存器。
- **自定义语义与编译期开关**：全家族忽略 `vl`/`vta`/`vma` 并将高位清零；`Parameters.scala` 中 `hasVdot` 与 `hasVdotExt` 可独立关断。
- **工具链与扩展边界**：Binutils 与 NEMU 补丁为赛题本地定制件，非上游合入 PR；NEMU 当前仅支持 `VLEN=128`；`patches/vlen256-experimental.diff` 仅做 Chisel 生成与 45nm 综合评估，未做全核仿真。
- **模型与基准边界**：`stories260K` 为真实预训练小模型整网验证（末步 512 维 FP32 logits 与同代码 RVV 逐比特一致，两词与 Python Q8 参考一致；最终源码输出 `GOLDEN_TOKENS_OK` / `FINAL_LOGITS_BIT_EXACT_OK`，归档摘要保留构建期旧 `BIT_EXACT_OK` 标签，`v8_sew16_diff` 与 `v8_traps` 摘要同理）。
- **访存与瓶颈归因**：L2/L3(8KB) 为热 L1D 计算侧上限，`bench_gemv_memwall` 补充了 64–128KB 跨 L1D 冷权重实测；64KB 起 4 行反超 8 行与流预取器/MSHR 资源争用假说一致，尚待硬件计数器消融验证。
