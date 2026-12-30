# 香山昆明湖 V2 自定义 `vdot` 指令设计与微架构优化

> **2026 CIE 全国 RISC-V 高水平创新及应用大赛（第二届）· 香山社区赛道总决赛**  
> **团队**：你可知我冷暖（陈炯、周振杨 · 武汉大学）

在国产开源乱序处理器 **香山昆明湖 V2**（完整 `DefaultConfig`，含 4 切片 L3）上，以 **0 新增乘法器、0 新增触发器、逻辑深度保持 58 级不变** 为前提，复用 `VIMacU` 既有的两颗 `VIMac64b` 乘法阵列，实现赛题标准 `vdot.vv`（`0xFA20A1D7`）并扩展出面向边缘 AI 大模型 W8A8/INT16 推理的五指令家族。

| 关键指标 | 实测结果 | 证据 |
|---|---|---|
| **硬件开销（45nm 单 `VIMacU`）** | 面积仅 **`+4.62%`**（最小赛题版 **`+1.46%`**），0 新乘法器 / 0 新 DFF / 深度恒 **58 级** | [`ppa_vlen128_final.txt`](evidence/ppa_vlen128_final.txt) |
| **最长路径时序（OpenSTA S2）** | `vdFull` 直出旁路绕开舍入链：**`3.034 → 2.286 ns`**（`-24.7%`，仅比原版 `2.157 ns` 多 `0.129 ns`） | [`opensta_vlen128_4pt.txt`](evidence/opensta_vlen128_4pt.txt) |
| **跨级访存与真实模型加速** | L1 **`4.00×`** · L2 强 RVV **`1.60×`** · GEMV 4→128KB **`2.12×→2.66×`** · 5 层 `stories260K` **`1.77×/2.02×`** | [`bench_stories260k_llm.summary.txt`](evidence/bench_stories260k_llm.summary.txt) |
| **验证与 `VLEN` 双向缩放** | 全核锁步 `88,199` 指令 0 错 + Z3 `12/12 UNSAT` + `VLEN=64/128/256` 各 `10⁶` 级随机 0 错 | [`formal_z3_equiv.log`](evidence/formal_z3_equiv.log) |

---

## 文档与汇报入口

- **总决赛解题思路 PPT（23 页）**：[`deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf`](deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf)（同目录含 `.pptx`）
- **阶段一 · 环境部署与 `vadd.vv` 波形分析**：[`docs/01-阶段一-向量加法执行过程.pdf`](docs/01-阶段一-向量加法执行过程.pdf)
- **阶段二 · `vdot` 指令设计与 RTL 实现**：[`docs/02-阶段二-设计与实现.pdf`](docs/02-阶段二-设计与实现.pdf)
- **阶段三 · NEMU 协同仿真、性能与 PPA 分析**：[`docs/03-阶段三-协同仿真与性能.pdf`](docs/03-阶段三-协同仿真与性能.pdf)

---

## 一、指令家族与译码互斥

通过 `Parameters.scala` 中的两个独立编译期开关 `hasVdot`（赛题底线）与 `hasVdotExt`（扩展家族）严格隔离，所有指令均位于 `OP-V = 0x57`、`OPMVV (funct3=010)`、`vm = 1`：

| 定位 | 指令 | `funct6` | 示例机器码 (`v3,v2,v1`) | 支持 `SEW` | 单拍语义 (`VLEN=128`) | `vdRen` |
|---|---|---:|---:|---|---|---|
| 赛题底线 | **`vdot.vv`** | `0x3E` | `0xFA20A1D7` | 严格 `e8` | 8×int8 点积 → `vd[31:0]`，高 96 位清零 | `F` |
| 扩展 1 | `vdot.acc.vv` | `0x39` | `0xE620A1D7` | `e8` | 8×int8 累加至 `vd[31:0]`，高 96 位清零 | `T` |
| 扩展 2 | `vdot16.vv` | `0x2E` | `0xBA20A1D7` | `e8 / e16` | 16×int8 或 8×int16 满载点积 → `vd[31:0]` | `F` |
| 扩展 3 | `vdot16.acc.vv` | `0x16` | `0x5A20A1D7` | `e8 / e16` | 16×int8 或 8×int16 满载累加至 `vd[31:0]` | `T` |
| 扩展 4 | `vdot2.vv` | `0x15` | `0x5620A1D7` | `e8` | 双路独立 8×int8 → `vd[31:0]` 与 `vd[63:32]` | `F` |

> 译码表静态穷举检查（[`scripts/check-decode-disjoint.py`](scripts/check-decode-disjoint.py)）：香山 `VecDecoder` 全表 **471 条指令 / 110,685 对 0 重叠**；与社区 `Zvdot4a8i` 草案在 `OP-V (funct6, funct3)` 槽位同样 0 重叠（见 [`evidence/decode_disjoint.txt`](evidence/decode_disjoint.txt)）。配套提供 GNU `binutils 2.42` 汇编/反汇编补丁与 C 内联宏 [`vdot_intrinsics.h`](code/include/vdot_intrinsics.h)。

---

## 二、微架构数据流与三处核心优化

### 2.1 逐条指令硬件位宽数据流

复用 `VIMacU` 既有的两颗 `VIMac64b`（每颗内部含 64 位宽 Booth-Radix4 + Wallace 乘法阵列及两道流水寄存器，严格维持 **2 拍延迟、1 条/拍吞吐**）：

**① 赛题底线 `vdot.vv` 与累加扩展 `vdot.acc.vv`（8×int8）：**

![vdot 与 vdot.acc 数据流](charts/fig6_dataflow_base.png)

**② 满载扩展 `vdot16 / vdot16.acc`（16×int8 / 8×int16）与双路 `vdot2.vv`：**

![vdot16 数据流](charts/fig7_dataflow_ext1.png)

![vdot2 数据流](charts/fig7_dataflow_ext2.png)

**③ 复用边界（黄色 = 香山原有硬件 0 改动复用，绿色 = 新增纯组合逻辑，0 新增乘法器 / 0 新增 DFF）：**

![复用边界图](charts/fig10_vdot_reuse_legend.png)

---

### 2.2 最长路径时序优化：`vdFull` 寄存器直出旁路

早期从 `VIMac64b.io.vd` 取低半区乘积时，数据通路串联了定点指令（如 `vsmul`）使用的舍入、饱和与条件判断电路，OpenSTA S2 路径从原版 `2.157 ns` 增至 `3.034 ns`（`+40.7%`）。在 `YunSuan/VIMac64b.scala` 增加 **4 行只读连线** `io.vdFull := walOut`，从 S2 寄存器 Q 端直接分叉绕开舍入链后，S2 延迟降至 **`2.286 ns`（-24.7%，较原版增加 `0.129 ns`）**；由于时序压力缓解，综合器减少大驱动单元替换，单单元面积同步减少 **`1,282 µm²`**。

![vdFull 寄存器直出旁路时序优化](charts/fig8_vdfull_bypass.png)

---

### 2.3 面积优化：高半区 19 位 Baugh-Wooley 偏置树“一加一减”

高半区 8 个有符号 `int16` 乘积若直接符号扩展到 32 位压缩，高 13 位全加器均用于处理冗余符号位。入口处用 **8 个反相器** 将每个乘积的符号位 `bit15` 取反（数学上等价于每项加 `+2¹⁵`，全部转为正无符号数），8 项偏置和最大 `393,216 < 2¹⁹` 不发生溢出，高半区压缩树宽缩至 **19 位**。出口按两条路径无额外延迟抵消 `+2¹⁸`：`vdot16 / .acc` 通过并行 14 位减法器 `oldVd[31:18] − 1` 将偏置折叠进 `oldVd` 支路，`vdot2.vv` 高路则以 **1 个反相器** 取反 `bit18` 还原符号位。

![19b 偏置树一加一减数据流](charts/fig9_19b_bias_flow.png)

---

### 2.4 动态功耗优化：两级操作数隔离门控

由于两颗 `VIMac64b` 由常规 RVV 与 `vdot` 家族共用，未加隔离时常规向量指令每拍均会驱动后级归约树产生 `41.07%` 无效翻转。在 32b CSA 与高半区 19b CSA 入口分别增设按需置零门控后，纯常规 RVV 下的归约树翻转降至 **`0.00%`（-100%）**，8 路 `vdot.acc` 高半区归零（总翻转 `-24.38%`），10% `vdot` + 90% RVV 混合流量净降 **`78.82%`**，全部工况输出逐比特一致（`OUT_DIFF=0`，见 [`evidence/verilator_unit_vlen128.log`](evidence/verilator_unit_vlen128.log)）。

![操作数隔离门控](charts/fig11_operand_isolation.png)

---

## 三、端到端性能、45nm PPA 与 `VLEN` 双向缩放

### 3.1 全栈性能实测（完整 `DefaultConfig` 含 4 切片 L3）

性能评测覆盖 L1 稳态吞吐、L2 长内积、跨 64KB L1D 访存墙 GEMV 与真实 5 层预训练小模型 `stories260K`，L2 起均以手写 4 路展开强优化 RVV 为基线：

![L2 长内积 + GEMV 访存墙 + stories260K 实测](charts/fig2_l2_l3_speedup.png)

| 基准 | 基线 | `vdot16.acc`（同分块） | 关键发现 / 消融 | 实测证据 |
|---|---|---|---|---|
| **L1 峰值与 RAW** | 4 指令参考环 `4.000` 拍/轮 | `1.000` 拍/轮（**`4.00×`**） | 流水延迟 2 拍（800 连发 800 拍），单路 RAW 7 拍，4 路交错摊至 `1.75` 拍 | [`bench_l1_peak.summary.txt`](evidence/bench_l1_peak.summary.txt) |
| **L2 长内积 `K=1024`** | 对称 4 路强 RVV `586` 拍 | `366` 拍（**`1.60×`** / `5.70×` 标量） | 仅用赛题 `vdot.vv` 为 `1,020` 拍，体现 `.acc` 与 16 路扩展的收益 | [`bench_l2_long_dot.summary.txt`](evidence/bench_l2_long_dot.summary.txt) |
| **GEMV 访存墙 `4→128KB`** | 4 行强 RVV `1,993→59,007` 拍 | `941→22,186` 拍（**`2.12×→2.66×`**） | 128KB 达 `5.91 MAC/拍`，跨过 64KB L1D 后 **4 行反超 8 行**（`22,186` vs `22,805`） | [`bench_gemv_memwall.summary.txt`](evidence/bench_gemv_memwall.summary.txt) |
| **W8A8 代理微层** | 4 行强 RVV `11,326` 拍 | `6,084` 拍（**`1.86×`** / `3.83×` 标量） | `11,776 MACs` 全整数 Attention + FFN 流水 | [`bench_l3_proxy_layer.summary.txt`](evidence/bench_l3_proxy_layer.summary.txt) |
| **真实 5 层 `stories260K`** | 4 行强 RVV `562,401` 拍 | `317,060` 拍（**`1.77×`**，指令 `-10.5%`） | 8 行 `278,279` 拍（**`2.02×`**），含真 FP32 算子，生成 `" Once upon"` 末步 logits 逐比特一致 | [`bench_stories260k_llm.summary.txt`](evidence/bench_stories260k_llm.summary.txt) |

> 发射带宽边际斜率诊断（[`bench_issue_bw.summary.txt`](evidence/bench_issue_bw.summary.txt)）：纯 `vdot16.acc` `0.95` 拍/条、纯 `vle8` `1.02` 拍/条、交替配对 `1.94–2.09` 拍/对（上限 `8.00 MAC/拍`），说明 GEMV 受限于单核向量发射端口带宽而非 `vdot` 执行延迟。

### 3.2 Nangate 45nm PPA、OpenSTA 时序与 `VLEN` 双向缩放

![45nm PPA 与 OpenSTA 四点演进](charts/fig5_ppa_45nm.png)

| 配置（`VLEN=128`，同口径 `1,840` DFF） | 面积 (`µm²`) | 相对基线 | 逻辑级数 `ltp` | ABC 延迟 / Fmax | OpenSTA S2 (2.0ns SDC) | 证据 |
|---|---:|---:|---:|---:|---:|---|
| Baseline（原版） | `81,328` | 基准 | `58` | `1.517 ns` / `659.2 MHz` | `2.157 ns` (`res[63]`) | [`ppa_vlen128_baseline.txt`](evidence/ppa_vlen128_baseline.txt) |
| Contest-Min（选拔赛最小版） | `82,518` | `+1.46%` | `58` | `1.644 ns` / `608.4 MHz` | `2.875 ns` (`res[18]`) | [`ppa_vlen128_contest_min.txt`](evidence/ppa_vlen128_contest_min.txt) |
| `pre_bypass`（绕开舍入链前） | `86,365` | `+6.19%` | `58` | `1.689 ns` / `592.0 MHz` | `3.034 ns` (`res[31]`) | [`ppa_vlen128_pre_bypass.txt`](evidence/ppa_vlen128_pre_bypass.txt) |
| **最终版（`vdFull` 直出）** | **`85,083`** | **`+4.62%`** | **`58`** | **`1.569 ns` (`+3.44%`) / `637.3 MHz`** | **`2.286 ns` (`res[63]`, `-24.7%`)** | [`ppa_vlen128_final.txt`](evidence/ppa_vlen128_final.txt) |

**`VLEN = 64 / 128 / 256` 双向参数化实测**（同一套最终版代码生成三档真 RTL，各跑 `1,050,000` 次 Verilator 随机 0 错，合计 **3,150,000 向量 0 失配**）：

| `VLEN` | 定位与阵列 | 基线面积 (`µm²`) | 最终版面积 (`µm²`) | 面积增量 | `ltp` | 随机验证 | 证据 |
|---|---|---:|---:|---:|---:|---|---|
| **`64`** | 超低功耗 `Zve64x` 下界（1 颗 `VIMac64b`） | `48,039` | `49,963` | **`+4.01%`** | `58 → 58` | `1,050,000` 0 错 | [`verilator_unit_vlen64.log`](evidence/verilator_unit_vlen64.log) |
| **`128`** | 昆明湖默认配置（2 颗 `VIMac64b`） | `81,328` | `85,083` | **`+4.62%`** | `58 → 58` | `1,050,000` 0 错 | [`verilator_unit_vlen128.log`](evidence/verilator_unit_vlen128.log) |
| **`256`** | 高吞吐扩展（4 颗 `VIMac64b`，32×int8/拍） | `170,333` | `177,399` | **`+4.15%`** | `58 → 58` | `1,050,000` 0 错 | [`verilator_unit_vlen256.log`](evidence/verilator_unit_vlen256.log) |

---

## 四、四层验证闭环

| 验证层次 | 覆盖内容 | 结果 | 证据 |
|---|---|---|---|
| **全核锁步 DiffTest** | 主家族 370 断言 + `SEW=16` 110 断言 = `480` 断言、`88,199` 提交指令（含三源别名、8 连 RAW、`2¹⁸` 借位、既有 `VIMacU` 回归） | **0 失配** | [`difftest_family_370.summary.txt`](evidence/difftest_family_370.summary.txt) / [`difftest_sew16_110.summary.txt`](evidence/difftest_sew16_110.summary.txt) |
| **非法配置陷阱自检** | `vm=0` / 越界 `SEW` / `LMUL≠m1` / `vstart=1,4,16` 共 16 项（纯净 RTL 断言 `mcause=2`） | **`16/16` PASS** | [`traps_illegal_16.summary.txt`](evidence/traps_illegal_16.summary.txt) |
| **Verilator 单元随机 + 翻转率** | `VLEN=64/128/256` 三档各 7 种 `(op, SEW)` × 15 万 + 4 组操作数隔离翻转率 | **`3,150,000` 0 错** | [`verilator_unit_vlen128.log`](evidence/verilator_unit_vlen128.log) |
| **Z3 算术数据通路形式化** | 证明 CSA 压缩、19b 零溢出、偏置抵消、`vdot2` 反相器还原及 7 种合法模式对 ISA 规格等价 | **`12/12 UNSAT` + `2/2 SAT`** | [`formal_z3_equiv.log`](evidence/formal_z3_equiv.log) |

---

## 五、目录结构与复现步骤

```plain
deck/       23 页解题思路与答辩 PPT（.pptx / .pdf）及图表/PPT 生成脚本
docs/       01–03 三阶段完整技术报告（.md / .pdf）
patches/    香山 RTL、YunSuan、NEMU、Binutils 2.42 与 VLEN 缩放补丁
code/       内联宏、Z3 形式化证明、全核测试与 L1–L3 基准、Verilator 单元验证、45nm PPA/OpenSTA 脚本与归档顶层
scripts/    译码表静态互斥校验脚本 check-decode-disjoint.py
charts/     数据流图、优化原理图与实测曲线图
evidence/   按实验名称归档的全部最终版实测与验证证据
```

依赖环境：Ubuntu 22.04，Verilator 5.x，JDK 17，Yosys 0.9（含 `yosys-abc`），OpenSTA 2.0.17，Z3 4.8+，`riscv64-linux-gnu-gcc`。

```bash
# 0. 设置环境路径
export NOOP_HOME="$HOME/xs-env/XiangShan"
export NANGATE_LIB="$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib"
export PPA_OUT="/tmp/vdot_ppa_out"

# 1. 应用补丁（XiangShan base 16ae9ddcd；NEMU base a48a11f；GNU binutils 2.42）
git -C "$NOOP_HOME" apply "$PWD/patches/xiangshan-vdot.diff"
cp patches/VdotOpcode.scala "$NOOP_HOME/src/main/scala/xiangshan/backend/fu/wrapper/VdotOpcode.scala"
git -C "$NOOP_HOME/yunsuan" apply "$PWD/patches/yunsuan-vdfull.diff"

# 2. 译码互斥检查（471 表项 / 110,685 对 / Zvdot4a8i 槽位校验）
python3 scripts/check-decode-disjoint.py --xs "$NOOP_HOME"

# 3. 45nm PPA 与 OpenSTA 四点核验（使用 code/synth/rtl_tops/ 下 4 个归档顶层）
bash code/synth/run_ppa5_buffered.sh baseline    code/synth/rtl_tops/VIMacU-baseline.sv    "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh contest_min code/synth/rtl_tops/VIMacU-contest-min.sv "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh pre_bypass  code/synth/rtl_tops/VIMacU-pre-bypass.sv  "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh final       code/synth/rtl_tops/VIMacU-final.sv       "$NOOP_HOME/build/rtl"
bash code/synth/run_opensta_3pt.sh   final       code/synth/rtl_tops/VIMacU-final.sv       "$NOOP_HOME/build/rtl"

# 4. Z3 形式化证明 + 基准编译 + Verilator 百万随机与翻转率
bash code/formal/run_formal_vdot.sh
bash code/bench/build_all.sh /tmp/vdot_bins
bash code/bench/run_verilator_unit.sh "$NOOP_HOME/build/rtl"
```

> 可选：生成真实 `stories260K` W8A8 权重头文件（上游 [karpathy/tinyllamas/stories260K](https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K)）：  
> `stories260K.bin` SHA-256：`b0a507e7ad0f626624f17112325e66691f9076d622e1d3274d103d00299f2696`  
> `tok512.bin` SHA-256：`037cb335abb25d1fa9e8ecae30ed2a3a8ace9302862ebcdc05d51a6bbb10c312`
> ```bash
> python3 code/bench/gen_stories260k_q8.py --bin stories260K.bin --tok tok512.bin --out /tmp/stories260k_q8.h
> bash code/bench/build_all.sh /tmp/vdot_bins
> ```

---

## 六、口径与边界说明

- **PPA 与时序口径**：Nangate 45nm 单 `VIMacU` 综合后估算（非后端 sign-off）。OpenSTA 四点均无 Tcl/netlist Error，但 `2.0 ns` 约束下存在负 slack（最终版 WNS `−0.46 ns` / TNS `−539.41 ns`），用于同口径相对演进评估。
- **验证与模型边界**：Z3 证的是新增算术归约数据通路模型对 ISA 规格的等价性，全核接口与异常由 DiffTest 和 `10⁶` 级 Verilator 随机覆盖；`stories260K` 为真实预训练 5 层算法验证小模型（末步 logits 与同代码 RVV 逐比特一致）。
- **工具链与位宽边界**：Binutils 与 NEMU 补丁为赛题本地定制件，非上游合入 PR；全核协同仿真基于 `VLEN=128`，`VLEN=64 / 256` 完成了真 RTL 生成、`10⁶` 级单元随机与 45nm 综合/OpenSTA 评估。
- **访存归因说明**：64KB 起 4 行分块反超 8 行与流式预取/MSHR 争用假说一致，尚待硬件性能计数器消融作进一步定量确认。
