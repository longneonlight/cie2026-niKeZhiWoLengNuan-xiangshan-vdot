# 2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 总决赛技术升级报告（`finals-v8.5`）

**项目**：面向边缘 AI 大语言模型推理的 RISC-V 自定义 `vdot` 指令设计与微架构优化（香山昆明湖 V2）  
**团队**：你可知我冷暖（陈炯、周振杨）  
**最终版本**：`finals-v8.5-final`（`vdFull` 寄存器直出 S2 时序优化 + Z3 12/12 算术模型形式化证明 + OpenSTA 无 Tcl/netlist Error 剖析（2.0ns 未收敛，v8 WNS −0.46ns，仅供相对评估） + 完整 `DefaultConfig` 4 切片 L3 全核实测 + 真实 5 层 `stories260K` Transformer 推理 + GEMV 4KB→128KB 冷热访存实测 + 边际发射带宽诊断）

---

## 1. 总决赛阶段的问题定位与工程迭代脉络

在选拔赛完成三阶段 100% 合规交付后，我们针对总决赛评审细则（可行性 20 分、探索性 10 分、创新性 10 分）与边缘 LLM 推理真实需求，完成了多轮深度迭代（`v1` 独立单元 → `v2` 复用 → `v3` 家族原型 → `v4` CSA+`SEW=16` → `v6` 共享 32b CSA → **`finals_v7` 偏置式 19b 极简面积 + 操作数隔离内部翻转率实测 + GNU `binutils 2.42` + W8A8 整数代理微层 + `VLEN=256` 实验性 45nm 综合**）：

1. **口径严谨化与 45nm 综合后 ABC `stime` 估算流程**：纠正选拔赛阶段将 `-top VIMacU` 误称为“整核门数”的口径偏差，统一标定为 **`VIMacU` 单执行单元级**，并搭建 **Yosys + Nangate 45nm + ABC `stime`（`buffer; upsize; dnsize; topo; stime`，无 SDC，非后端 sign-off）** 综合后延迟与面积估算流程；`VLEN=128` 四点 `perfVec` 裁剪顶层均已归档在 `code/synth/rtl_tops/` 可直接复现。
2. **微架构持续打磨（`v1 → v6 → finals_v7`）**：针对 `v3`（串行 CPA 导致 `ltp=70` 级）与 `v4`（并列 3 棵 CSA 树导致 `ltp=59` 级与面积偏高）的问题，在 `finals_v6/v7` 中将 `SEW=8` 低半区与 `SEW=16` 满载输入前置复用进 **共享主 32 位 3:2 CSA 压缩树**（`numVecModule = VLEN / 64`），`finals_v7` 进一步采用偏置式 19 位无符号高半区 CSA 并合并 `mgu.io.out.vd` 为 **单级 2:1 输出 Mux**——使 `ltp -noff` **严格保持原版 58 级（+0 级；45nm 综合后 ABC `stime` 延迟 `1.517 → 1.689 ns`，Fmax `-10.2%`，非 sign-off）**，单 `VIMacU` 仅净增 `+3,568` 通用门 / `+6.19%` 面积，且 `perfVec` 裁剪口径下严格 0 新增 DFF（`1,836` `DFF_X1` + `4` `DFFR` 不变）。
3. **方案 A 指令家族、无冲突编码与自定义归约语义**：赛题标准 `vdot.vv`（`0xFA20A1D7`）100% 锁定 `SEW=8`；扩展家族（`hasVdotExt` 独立开关）支持 `vdot.acc.vv`、`vdot16.vv`、`vdot16.acc.vv`（原生支持 `SEW=8/16` 双精度满载）、`vdot2.vv`（迁至 `funct6=010101 / 0x15`，全家族 `funct6+funct3` 与 `Zvdot4a8i` 草案 0 重叠）。全家族采用**自定义归约语义：忽略 `vl`/`vta`/`vma`，结果写入低 32/64 位并将高位清零**；`VIMacU` 显式增加 `vstart =/= 0.U` 检查；NEMU `vdot16_e16_sum` 改用 `uint32_t` 累加消除 C 有符号溢出 UB。
4. **同分块与统一预热的强基线对比**：L3 强 RVV 1.0 基线采用 **4 行输出驻留分块（4 组 `m4` 累加器复用 `X_vec`）+ 统一 warmup 热 Cache**，且 L2/L3 全部使用通用内联宏 `vdot_intrinsics.h`（告别硬编码 `.word`），主结果均以同分块对比为准（8 行单列为消融）。

---

## 2. 零新增乘法器复用与共享主 3:2 CSA 微架构（`finals_v7`）

### 2.1 `VIMac64b` 乘积复用与 SEW / VLEN 扩展的 AI 应用场景
香山 `VIMacU` 内置 `numVecModule = VLEN / 64` 个 64×64 Booth-Radix4 + Wallace 乘法阵列（`VIMac64b`）。在 `useWiden = widen || isVdotIn` 下，仅在 `yunsuan` 中增加 4 行只读端口 `io.vdFull := walOut`：
- **`SEW = 8`（`16×int8 → int32`，已硬件闭环）**：面向边缘端 W8A8 量化 LLM（1B–7B Decode 阶段 Linear GEMV、量化 KV-Cache Attention `Q·K^T`）与 CNN（YOLO/MobileNet）低比特推理；
- **`SEW = 16`（`8×int16 → int32`，已通过 110 项硬件 difftest 闭环）**：面向 LLM **激活离群值敏感层（原生单指令 W16A16，配合 `vsext.vf2` 解包支持 W8A16）**以及端侧语音 ASR（Whisper）/ 雷达与音频 DSP（FIR 滤波，配合受控定点缩放避免 `int32` 累加溢出），单 uop 原生复用同一套 32-bit 主 CSA 树且零新增乘法器；
- **`VLEN = 128 → 256 → 512` 扩展场景与 `VLEN=256` 实验性 45nm 综合验证**：`VIMacU.scala` 已通过 `nLow = 4 * numVecModule` 与 `hiW = 16 + log2Ceil(nLow)` 完成归约网络参数化并在 `VLEN=128`（边缘端轻量级 1B–3B Decode，16 MACs/拍）完成全栈仿真验证；我们在独立实验补丁 `patches/vlen256-experimental.diff` 中泛化了 `VIMacU` 输入分组与 `ByteMaskTailGen` 并生成 **`VLEN=256`（`numVecModule=4`，17 项主 CSA + 20-bit 偏置高半区，归约元素数随 VLEN 线性缩放，32 MACs/拍）**的 `VIMacU` 开展 Nangate 45nm 综合对比（`evidence/ppa5_final_vlen256_*.txt`，**注：仅完成综合评估，未做全核仿真，且 `VLEN=256` 下 `vdot.vv` 元素数随 `nLow=16` 缩放、NEMU 目前固定 `VLEN=128`**）：Baseline `129,994.2 µm²`（`ltp=58`, `1.559 ns`, `4,572` `DFF_X1`）→ `finals_v7` **`139,818.9 µm²`（`+7.56%` FU、0 新增 DFF、`ltp=60`、延迟 `1.704 ns` 相对自身基线 `+9.34%` / Fmax `-8.5%`）**。

### 2.2 极简面积共享主 CSA 树、偏置式 19 位无符号高半区与设计依据（`finals_v7`）
- **前置复用 + 主树 4 级 FA + 末级 4:2 合并**：`sharedTerms32`（长度 `4 * numVecModule`）前置复用 `SEW=16` 与 `SEW=8` 低半区（高 16 位仅单符号位门控），将 `accTerm32` 并入首轮 3:2 CSA 压缩（主树 9→6→4→3→2 需 4 级 FA，末级 4:2 合并高半区再加 2 级 FA，合计 6 级 FA）。
- **偏置式（Baugh-Wooley 风格）常数偏置消除高半区符号扩展**：对高半区 8 个 16-bit 有符号乘积反转最高符号位，化为 8 个无符号数（MSB 翻转偏置项最大值 49,152（16,384 + 32,768），8 项偏置和上限 8 × 49,152 = 393,216 < 2¹⁹，即使任意 `int16` 亦满足 8 × 65,535 = 524,280 < 2¹⁹，**19-bit 无符号 CSA 压缩 0 溢出且较 32b 树省 40% FA**）；固定偏置 −8 × 2¹⁵ = −2¹⁸ 通过与 CSA 并行的 14-bit 高位减法器融入 `accTerm32`，`vdot2` 高路仅需 **19-bit 无符号 CPA + 1 个反相器**还原符号位。
- **操作数隔离（Operand Isolation）与 Verilator RTL 内部翻转率实测**：`sharedTerms32` 与 `highTermsU` 均在输入端按需门控清零。我们在 Verilator 中监控 `vdot` 归约树内部全部 82 条 CSA/CPA 线网（1,917 bit，含高半区 19b CSA 子集 26 线 483 bit；**统计范围为 `vdot` 内部归约网络翻转率，非整单元功耗**），采用真实香山 `VimacOpcode`（`vmul=0x60`/`vwmul=0x68`/`vmacc=0x72`）与 2 拍流水线对齐，在 **全部 4 组工作负载架构输出逐比特相等（`OUT_DIFF=0`）** 的前提下实测 2,000 拍（`VIMacU-finals-v8.sv`，`evidence/v8_verilator_unit.log`）：① **100% 非 `vdot` 常规 RVV**下无效翻转从 `1,574,531` 次（`41.07%`）降至 **`0` 次（`0.00%`，100.00% 消除）**；② **100% 8 元素 `vdot.acc`**下高半区 19b CSA 翻转 **100.00% 消除**（整体降 `24.38%`）；③ **混合负载（10% `vdot16.acc` + 90% 常规 RVV）**下翻转率从 `42.26%` 降至 **`8.95%`（净降 `78.82%`）**；④ **100% 满载 `vdot16.acc`**下两者翻转数逐比特相等（`1,787,185 == 1,787,185`，0 偏差）。
- **CSA 架构空间内的 5 项极简面积设计依据**：① 乘法阵列增量 = 0；② 主 CSA 树宽 32-bit 满足 `SEW=16` 多态复用；③ 高半区 CSA 宽 19-bit 为 ⌈log₂(393,216)⌉ = 19 无符号无溢出最小位宽；④ 每条独立标量输出通道配置 1 个最小位宽 CPA（主通路 1×32b + `vdot2` 1×19b）；⑤ 既有 `Mgu` 路径仅过单级 2:1 输出 Mux。
- **与 RVV AI 提案（`Zvdot4a8i` / `IME`）的定位分析**：① 对比 **`IME`**：`IME` 2D Tile 面向大 batch Prefill GEMM，在边缘端 `batch=1` Decode（`M=1` GEMV）下 2D 阵列行维度利用率显著下降，而 1D `vdot16.acc` 无需矩阵状态即可满载向量乘加阵列；② 对比 **`Zvdot4a8i`**：行主序 `.vv` 每行尾端需 `vredsum.vs`，`.vx` 则需离线 4-byte VNNI 权重重排（不适合每步动态追加行主序的 Attention `K_cache`）；`vdot16.acc` 兼得零重排与零尾归约，且全家族 OP-V=0x57 `(funct6, funct3)` 槽位与 `Zvdot4a` v0.7 草案 0 重叠（`0x2E` 靠 `funct3=010/110` 互斥）。

---

## 3. Nangate 45nm 同口径 PPA、OpenSTA 时序突破与 Z3 形式化证明（`finals_v8`）

| `VIMacU` 配置 | `perfVec` 口径 | Yosys 通用门 | `ltp` | 45nm 面积 (`µm²`) | 相对同口径基线 | ABC 延迟 (`ns`) / Fmax | OpenSTA S2 (2.0ns SDC) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Baseline** (`VLEN=128`) | 裁剪 (`1,840` seq) | `63,768` | `58` | `81,328.17` | 基准 | `1.517 ns` / `659.2 MHz` | `2.157 ns` (`res[63]`) |
| **Contest-Min** (`19-bit`) | 裁剪 (`1,840` seq) | `64,994` | `58` | `82,517.99` | `+1.46%` | `1.644 ns` / `608.4 MHz` | `2.875 ns` (`res[18]`) |
| **finals_v7**（旧 `io.vd`） | 裁剪 (`1,840` seq) | `67,336` | `58` | `86,364.61` | `+6.19%` | `1.689 ns` / `592.0 MHz` | `3.034 ns` (`res[31]`) |
| **`finals_v8`（`vdFull` 直出）** | 裁剪 (`1,840` seq) | **`67,343`** | **`58`** | **`85,082.76`** | **`+4.62%` (0 新增 DFF)** | **`1.569 ns` (`+3.44%`) / `637.3 MHz`** | **`2.286 ns` (`res[63]`, `-24.7%`)** |
| **VLEN=256 Baseline** | 含 perf (`4,572` DFF) | `97,784` | `58` | `129,994.20` | `VLEN=256` 基准 | `1.559 ns` / `641.5 MHz` | —（实验性综合） |
| **VLEN=256 finals_v7** | 含 perf (`4,572` DFF) | **`103,789`** | **`60`** | **`139,818.91`** | **`+7.56%` (0 新增 DFF)** | **`1.704 ns` (`+9.34%`) / `586.7 MHz`** | —（实验性综合） |

关键突破：① **OpenSTA 2.0.17 分阶段时序剖析**定位到 `v7` 的 S2 输出锥达 `3.034 ns` 的根因是 `lowRawE8` 误经 `VIMac64b` 内部 `Adder_chain_rnd`/`vdFixP` 舍入链；将 `lowRawE8` 改为直接从 S1/S2 寄存器 `walOut`（`_.io.vdFull(63, 0)`）抽头后，**OpenSTA S2 延迟直降 `748 ps`（`-24.7%`）至 `2.286 ns`，关键路径重回原版 `res_data[63]`，ABC 延迟增量从 `+11.36%` 压至仅 `+3.44%`（Fmax 仅 `-3.3%`），面积还同步再省 `1,281.85 µm²`（总增量仅 `+4.62%`，严格 0 新增 DFF）**；② **Z3 `QF_BV` 组合形式化等价证明**（`code/formal/prove_vdot_z3.py` → `evidence/v8_formal_equiv.log`）：全部 **12/12 定理 `UNSAT`（0 反例）+ 2/2 故障注入 `SAT` 检出**，严格证明 19-bit Baugh-Wooley 偏置 CSA 树零进位丢失、`-2^18` 抵消、`d2High32` 符号还原及全部 7 种合法模式在算术数据通路模型层面对 ISA 规格 100% 逐位等价（给定 8×有符号 16-bit 乘积值域 `[-262144, +262136]`；RTL 接口配对与异常由全核及百万随机覆盖）。

---

## 4. 软硬件协同验证与 GNU Binutils 工具链闭环（`emu-finals-v8` `DefaultConfig` + `nemu-finals-v5.so`）

- **静态译码互斥与 GNU `binutils 2.42` 原生汇编/反汇编**：`check-decode-disjoint.py` 实测校验全部 **471 条** `VecDecoder` 表项（110,685 对），**0 处重叠**，并同步校验全家族 `(funct6, funct3)` 与已知 `Zvdot4a8i` 草案 0 重叠（`vdot16.vv` 与 `vdot4aus.vx` 同 `funct6=0x2e` 但 `funct3` 分别为 `010`/`110` 互斥，见 `evidence/decode-disjoint-v8.txt`）。同时提交 GNU `binutils 2.42` 补丁（`patches/binutils-2.42-vdot.diff`），实测 `as-new -march=rv64gcv` 可原生汇编产出精准机器码（`vdot.vv v3,v2,v1` → `0xfa20a1d7`），`objdump -d` 可直接反汇编真实 `bench_l3_llm_block_v7.elf` 内循环为 `vdot16.acc.vv v10..v17`（见 `evidence/objdump_vdot_demo.txt`）。
- **核内 lock-step difftest（2 套程序 88,199 条提交指令 0 失配，内含 480 项自检断言）+ 105 万次 RTL 单元随机验证 + 16 项 RTL 陷阱自检**：
  - `test_vdot_family_diff`：**370 项自检 PASS**（`emu-finals-v8` `63,286` 条提交指令逐指令 NEMU difftest **0 失配**），覆盖 5 指令定向/边界/300 随机（50×6）、`0x00014080` CSA 进位保留反例、偏置式 `0x0003FFFF`/`0x00040000` 借位边界、`vdot2` 高路极值、`vd==vs1==vs2` 三源别名、`vsmul.vv` `vxsat` 隔离、脏旧 `vd`、`tu/mu`、`vl=0/4/8/16`、8 连 RAW，以及与既有 `vmul/vmacc/vnmsac/vwmul/vwmacc` 交错回归。
  - `test_sew16_diff`：**110 项自检 PASS**（`emu-finals-v8` `24,913` 条提交指令逐指令 NEMU difftest **0 失配**），完整覆盖 `SEW=16` 下 `-32768*-32768`、`-32768*32767`、`vl=0/4/8`、`tu/mu`、`vd==vs1` 别名、8 连 RAW 链与 50×2 随机。
  - **Verilator RTL 单元级百万随机等价性验证（`code/bench/sim_1m_random_vimacu.cpp` → `evidence/v8_verilator_unit.log`）**：对全部 7 种合法 `(op, sew)` 组合各施以 `150,000` 组随机 128-bit 向量（含借位边界），共 **`1,050,000` 次硬件周期评估与 C 参考模型逐比特比对 `0` 失配（PASS）**。
  - `test_vdot_traps_clean`：**16 项纯净陷阱 PASS**（`emu-finals-v8` `mcause=2`，`1,002` 条指令）。

---

## 5. 三层性能实测、真实 `stories260K` 与瓶颈诊断（完整 `DefaultConfig` `emu-finals-v7/v8`）

1. **L1 微基准（`v7_l1_peak.summary.txt`，`R²=1.000000`）**：相对自建 4 指令朴素参考环（`2×vsetvli+vwmul+vwredsum`，2.0 MAC/拍）峰值 **4.00×**（`4.000` vs `1.000` 拍/轮），`vdot16.vv` 达 **16 MACs/拍**；实测 `vdot*.acc` 背靠背 RAW 环路精确 **7.000 拍/条**（2 拍 FU + 唤醒/VRF 读/写回旁路环路），4 路累加器交错隐藏至 **1.750 拍/条**。
2. **L2 长内积 `K=1024`（`v7_l2_strong.summary.txt`，同程序热 Cache + 独立标量参考）**：实测三套强 RVV 1.0 基线——1 路 `vwmul+vwadd.wv`（`699` 拍）、固定 `e16,m2` 零 `vsetvli` 4 路基线（`842` 拍，因 `vsext.vf2` 与 `m2→m4` 拆分反而变慢），以及**对称 4 路 `vwmul+vwadd.wv` 最优 RVV（`586` 拍，`456` 指令，`1.75 MAC/拍`）**。即便对比最强的对称 4 路 RVV，`vdot16.acc.vv`（**`366` 拍**，`360` 指令，`2.80 MAC/拍`）仍领先 **1.60×**（相对 1 路强 RVV **1.91×**、相对 4 路 `e16,m2` RVV **2.30×**、相对 `vdot.vv` **2.79×**、相对标量 `2,085` 拍 **5.70×**）。
3. **L3 边缘 LLM 统一实测（`v7_l3_gemv_fair.summary.txt` / `v7_l3_attn_fair.summary.txt` / `v7_l3_llm_block.summary.txt`，100% `emu-finals-v7`）**：
   - **W8A8 Linear GEMV（`32×256 = 8,192 MACs`）**：标量 `15,961` 拍 → **4 行强 RVV `3,654` 拍**（零 `vsetvli` `e16,m2` RVV 为 `5,231` 拍）→ 题面 `vdot.vv` `7,053` 拍 → `vdot.acc` `3,005` 拍 → **`vdot16.acc` 4 行分块 `1,623` 拍**（`5.05 MAC/拍`，相对 4 行强 RVV **2.25×**、相对标量 **9.83×**）→ **`vdot16.acc` 8 行分块消融 `1,407` 拍**（**5.82 MAC/拍**，相对 4 行强 RVV **2.60×**、相对标量 **11.34×**、相对 `vdot.vv` **5.01×**，动态指令较 4 行强 RVV 减 **33.8%**、较标量压缩 **29.5×**）。
   - **Self-Attention `Q·K^T`（`T=32, D=128 = 4,096 MACs`）**：标量 `8,377` 拍 → **4 行强 RVV `2,065` 拍**（`e16,m2` RVV 为 `2,847` 拍）→ `vdot16.acc` 4 行分块 **`964` 拍**（`4.25 MAC/拍`，**2.14×** vs 4 行强 RVV / **8.69×** vs 标量）→ **8 行分块消融 `838` 拍**（**4.89 MAC/拍**，相对 4 行强 RVV **2.46×**、相对标量 **10.00×**）。
   - **W8A8 整数代理微层（`llama2.c` micro-layer，`11,776 MACs`）与严格同 4 行对照（`v8_l3_llm_block.summary.txt`）**：补齐 4 行 `vdot16.acc` 严格同分块实测（`6,084` 拍 vs 4 行强 RVV `11,326` 拍 = **`1.86×`** / 相对标量 `23,288` 拍 = **`3.83×`**，`tok=11` 逐比特一致，注：该代理微层使用线性移位夹紧与分段线性门控）。
   - **真实 5 层 W8A8 `stories260K` Transformer 完整推理（`bench_stories260k_real.c` → `evidence/v8_stories260k.summary.txt`，完整 `DefaultConfig` `emu-finals-v8` 实测）**：接入开源 `karpathy/llama2.c` 真实预训练权重（`dim=64, hidden=172→176, 5 层, 8Q/4KV GQA, 512 词表`），实现**真实 FP32 RMSNorm、真实 FP32 RoPE、真实 Causal GQA Softmax、真实 FP32 SwiGLU** 与 W8A8 逐行量化线性层，完成 2 步真实英文生成（`BOS=1 → toks=403,407` 即 **`" Once upon"`**，**最终步 512 维 FP32 logits 与同代码 RVV 参考逐比特一致（最终源码输出 `GOLDEN_TOKENS_OK` / `FINAL_LOGITS_BIT_EXACT_OK`，归档摘要保留旧 `BIT_EXACT_OK` 标签），两词序列与独立 Python Q8 参考一致**）：4 行强 RVV `562,401` 拍（`539,518` 指令）→ **严格同 4 行 `vdot16.acc` `317,060` 拍（`1.77×`，指令 `-10.5%`）** → **8 行 `vdot16.acc` `278,279` 拍（`2.02×`，指令 `-15.2%`）**。
4. **边际发射带宽诊断与 4KB→128KB 冷热 GEMV 访存曲线（`DefaultConfig` `emu-finals-v8`）**：
   - **发射带宽诊断（`bench_issue_bw.c` → `evidence/v8_issue_bw.summary.txt`）**：以 `N=128` 减 `N=64` 扣除固定开销后的边际斜率实测：纯 `vdot16.acc` `0.95` cyc/条、纯 `vle8.v` `1.02` cyc/条、交替配对 `vle8 + vdot16.acc` 为 **`1.94–2.09` cyc/对（≈1.0 向量指令/拍）**，支持 GEMV 主导瓶颈为后端向量发射节奏而非 7 拍 RAW 的判断（4 路 RAW 上界为 `9.14 MAC/拍`）。
   - **GEMV 4KB 热 L1D → 128KB 超 L1D 冷权重访存拐点（`bench_gemv_memwall.c` → `evidence/v8_gemv_memwall.summary.txt`）**：在完整 `DefaultConfig`（64KB L1D + 1MB L2 + 4 切片 L3）下，同 4 行加速比随规模从 `2.12× (4KB)` → `2.43× (16KB)` → `2.62× (64KB)` → `2.65× (96KB)` → **`2.66× (128KB，5.91 MAC/拍)`** 稳步攀升；同时观察到从 64KB 冷权重起（64/96/128KB）**4 行 `vdot16.acc` 反超 8 行**（128KB `22,186 vs 22,805` cyc），该现象与 4/8 条跨步权重流对硬件流预取器及 L1D MSHR 争用差异的解释假说一致（尚待硬件事件计数器消融验证）。
