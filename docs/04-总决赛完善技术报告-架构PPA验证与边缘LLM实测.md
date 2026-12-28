# 香山昆明湖 V2 自定义 `vdot` 指令：微架构优化、45nm PPA 与边缘 LLM 实测

**参赛团队**：你可知我冷暖（陈炯、周振杨，武汉大学） · **赛道**：2026 CIE 香山社区赛道总决赛 · **版本**：`finals-v9.0-final`

---

## 1. 迭代主线：从“跑通功能”到“极简面积 + 时序收敛”

选拔赛阶段我们完成了 `vdot.vv` 的三阶段基础实现。进入总决赛后，围绕“零新增乘法器、零新增触发器、不拉长流水线”的目标，我们在 `VIMacU` 上做了五轮架构迭代（`v1` 独立单元 → `v2` 复用阵列 → `v3` 家族原型 → `v4` 3 树 CSA → `v6/v7` 偏置式 19b 共享树 → **`v8` `vdFull` 寄存器直出旁路**）：

- **面积与逻辑深度**：`v3` 的串行 CPA 把通用逻辑深度拉到 70 级，`v4` 并列 3 棵 CSA 树仍有 59 级。`v6/v7` 将 `SEW=8` 低半区与 `SEW=16` 合并进一棵共享 32 位 CSA 树，并用 Baugh-Wooley 符号翻转将高半区压到 19 位无符号 CSA，既有 `Mgu` 输出只多过一级 2:1 Mux，逻辑深度回到原版 **58 级（+0 级）**。
- **时序关键突破（`v7 → v8`）**：用 OpenSTA 2.0.17 做分阶段时序剖析时，我们发现 `v7` 的 S2 输出路径达到 `3.034 ns`（`res[31]`），原因是低半区误接了 `VIMac64b.io.vd`，被拖进了内部的舍入与饱和链（`Adder_chain_rnd`/`vdFixP`）。`v8` 仅改 1 行 Chisel，将 `lowRawE8` 改为直接从 S1/S2 寄存器 `walOut`（`_.io.vdFull(63, 0)`）抽头，OpenSTA S2 延迟直降 `748 ps`（`-24.7%`）至 **`2.286 ns`**，关键路径回到原版 `res[63]`，同时面积再省 `1,282 µm²`。
- **指令家族与语义**：严格保留赛题 `vdot.vv`（`0xFA20A1D7`，锁定 `SEW=8`）；通过独立开关 `hasVdotExt` 扩展 `vdot.acc.vv`、`vdot16.vv`、`vdot16.acc.vv`（支持 `SEW=8/16`）与 `vdot2.vv`（`funct6=0x15`）。全家族采用自定义归约语义：忽略 `vl`/`vta`/`vma`，结果写入低 32/64 位并将高位清零，显式检查 `vstart ≠ 0`；NEMU `SEW=16` 累加使用 `uint32_t` 避免有符号溢出 UB。

---

## 2. 零乘法器复用与极简 CSA 微架构

### 2.1 `VIMac64b` 阵列复用与 AI 扩展场景
香山 `VIMacU` 内置 `numVecModule = VLEN / 64` 个 `64×64` Booth-Radix4 + Wallace 阵列。令 `useWiden = widen || isVdotIn`，仅在 `yunsuan` 加 4 行引出只读端口 `io.vdFull := walOut`，单拍即可吐出 16 路 `int8×int8` 或 8 路 `int16×int16` 精确乘积：

- **`SEW=8`（16×int8 → int32）**：对应边缘端 W8A8 量化 LLM 的 Linear GEMV 与 KV-Cache Attention `Q·K^T`。
- **`SEW=16`（8×int16 → int32，已过 110 项全核 DiffTest）**：面向激活离群值敏感层（W16A16 或配合 `vsext.vf2` 做 W8A16）及语音 ASR / 音频 DSP，直接复用同一棵 32 位主 CSA 树。
- **`VLEN=64 / 128 / 256` 双向实测缩放**：`VIMacU.scala` 已按 `nLow = 4 * numVecModule`、`hiW = 16 + log2Ceil(nLow)` 参数化。在同一套 `finals_v8` 硬件上分别生成 `VLEN=64`（1×`VIMac64b` 最小下界，同时参数化上游 `Mgu.scala`）与 `VLEN=256`（4×`VIMac64b`）真 RTL，完成三档各 `1,050,000` 次（合计 **3,150,000 次**）Verilator 随机验证（0 失配）与同口径 `perfVec` 裁剪 45nm 综合：面积增量分别为 `+4.01% / +4.62% / +4.15%`，通用逻辑深度恒为 `58` 级（+0 级）。

### 2.2 偏置式 19b 高半区、操作数隔离与提案对比
- **偏置式 19 位无符号高半区**：将高半区 8 个 16-bit 有符号乘积的符号位取反，每个偏置项上限 `49,152`（`16,384 + 32,768`），8 项偏置和上限 `8 × 49,152 = 393,216 < 2¹⁹`（任意 `int16` 亦满足 `8 × 65,535 = 524,280 < 2¹⁹`），因此 19-bit 无符号 CSA 零溢出，比 32-bit 树省约 40% 全加器。常数偏置 `−8 × 2¹⁵ = −2¹⁸` 经并行 14-bit `accHiDec` 折入主树，`vdot2` 高路只需 19-bit CPA 加 1 个反相器还原符号位。
- **操作数隔离实测**：在 Verilator 中监控 `vdot` 归约树内部全部 82 条线（1,917 bit，含高半区 26 线 483 bit；统计范围仅限 `vdot` 内部归约网络，非整单元功耗），用真实 `VimacOpcode`（`vmul=0x60`/`vwmul=0x68`/`vmacc=0x72`）做 2 拍对齐实测 2,000 拍，全部 4 组负载架构输出逐比特一致（`OUT_DIFF=0`，见 `evidence/v8_verilator_unit.log`）：
  1. 100% 常规 RVV：无效翻转 `1,574,531`（`41.07%`）→ **`0`（`-100%`）**；
  2. 100% 8 元素 `vdot.acc`：高半区 19b 树翻转 **`-100%`**，整体 **`-24.38%`**；
  3. 混合负载（10% `vdot16.acc` + 90% RVV）：翻转率 `42.26% → 8.95%`，净降 **`78.82%`**；
  4. 100% 满载 `vdot16.acc`：两者翻转数逐比特相等（`1,787,185`）。
- **与 `IME` / `Zvdot4a` 的工程定位**：`IME` 2D Tile 面向大 batch Prefill GEMM，在边缘 `batch=1` Decode（`M=1` GEMV）下行维利用率低；`Zvdot4a` 的 `.vv` 需每行尾归约，`.vx` 需离线 4-byte VNNI 重排，不利于逐 token 追加的行主序 `K_cache`。`vdot16.acc` 兼得零重排与零尾归约，且全家族在 `OP-V=0x57 (funct6, funct3)` 槽位与 `Zvdot4a` v0.7 草案 0 重叠（`0x2E` 与 `vdot4aus.vx` 靠 `funct3=010/110` 互斥）。

---

## 3. Nangate 45nm 同口径 PPA、OpenSTA 时序与 Z3 形式化证明

| `VIMacU` 配置 | `perfVec` 口径 | 通用门 | `ltp` | 45nm 面积 (`µm²`) | 相对基线 | ABC 延迟 / Fmax | OpenSTA S2 (2.0ns SDC) |
|---|---|---:|---:|---:|---:|---:|---:|
| **Baseline** (`VLEN=128`) | 裁剪 (`1,840` seq) | `63,768` | `58` | `81,328.17` | 基准 | `1.517 ns` / `659.2 MHz` | `2.157 ns` (`res[63]`) |
| **Contest-Min** (`19-bit`) | 裁剪 (`1,840` seq) | `64,994` | `58` | `82,517.99` | `+1.46%` | `1.644 ns` / `608.4 MHz` | `2.875 ns` (`res[18]`) |
| **finals_v7**（旧 `io.vd`） | 裁剪 (`1,840` seq) | `67,336` | `58` | `86,364.61` | `+6.19%` | `1.689 ns` / `592.0 MHz` | `3.034 ns` (`res[31]`) |
| **`finals_v8`（`vdFull` 直出）** | 裁剪 (`1,840` seq) | **`67,343`** | **`58`** | **`85,082.76`** | **`+4.62%` (0 新 DFF)** | **`1.569 ns` (`+3.44%`) / `637.3 MHz`** | **`2.286 ns` (`res[63]`, `-24.7%`)** |
| **VLEN=64 Baseline / `v8`** | 裁剪 (`1×VIMac64b`) | `34,336 → 36,201` | `58 → 58` | `48,038.54 → 49,962.78` | **`+4.01%`** | `1.511 → 1.500 ns` (`-0.74%`) | `2.165 → 2.263 ns` |
| **VLEN=256 Baseline / `v8`** | 裁剪 (`4×VIMac64b`) | `129,561 → 136,358` | `58 → 58` | `170,333.10 → 177,398.59` | **`+4.15%`** | `1.530 → 1.562 ns` (`+2.12%`) | 见 `v8_vlen256_opensta` |

- **Z3 `QF_BV` 形式化等价证明**（`code/formal/prove_vdot_z3.py` → `evidence/v8_formal_equiv.log`）：在算术数据通路模型层面对 ISA 规格完成 **12/12 定理 `UNSAT`（0 反例）+ 2/2 故障注入 `SAT`**，严格证明 32/19-bit CSA 恒等、19-bit 零进位丢失、Baugh-Wooley `+2¹⁵` 偏置、`−2¹⁸` 抵消、`d2High32` 符号还原及全部 7 种合法模式在模型定义域（8 项 16-bit 有符号项和 `[-262144, +262136]`）内 100% 逐位等价。

---

## 4. 全核验证与工具链

- **译码互斥与 GNU `binutils 2.42`**：`check-decode-disjoint.py` 穷举校验 `VecDecoder` 全部 **471 条**表项（110,685 对）0 重叠，且与 `Zvdot4a` v0.7 草案 0 重叠（`evidence/decode-disjoint-v8.txt`）。本地定制补丁 `patches/binutils-2.42-vdot.diff` 支持 5 条指令原生汇编与反汇编（`vdot.vv v3,v2,v1` → `0xfa20a1d7`，见 `evidence/objdump_vdot_demo.txt`）。
- **完整 `DefaultConfig`（`emu-finals-v8` + `nemu-finals-v5.so`）验证**：
  - `test_vdot_family_diff`：**370 断言 PASS**（`63,286` 条提交指令锁步 0 失配），覆盖 5 指令定向/300 随机、`0x00014080` CSA 进位、`0x3FFFF/0x40000` 借位边界、三源别名、`vxsat` 隔离、`vl=0/4/8/16`、`tu/mu`、8 连 RAW 与既有 `VIMacU` 交错回归；
  - `test_sew16_diff`：**110 断言 PASS**（`24,913` 条提交指令锁步 0 失配），覆盖 `SEW=16` 极值、别名、8 连 RAW 与随机；
  - `test_vdot_traps_clean`：**16 项陷阱 PASS**（`mcause=2`，`1,002` 指令）；
  - Verilator 单元随机（`VIMacU-finals-v8.sv`）：全部 7 种 `(op, SEW)` 各 15 万向量，共 **1,050,000 次 0 失配**（`evidence/v8_verilator_unit.log`）。

---

## 5. 性能实测：从微基准到真实 5 层 `stories260K`

全部运行于完整 `DefaultConfig`（64KB L1D + 1MB L2 + 4 切片 L3）：

1. **L1 微基准（`v7_l1_peak.summary.txt`，`R²=1.000000`）**：相对自建 4 指令参考环（`4.000` 拍/轮），`vdot.vv` / `vdot16.vv` 达 `1.000` 拍/轮（**4.00×** / 16 MACs/拍）；`vdot*.acc` 背靠背 RAW 延迟精确 **7.000 拍/条**，4 路交错隐藏至 **1.750 拍/条**。
2. **L2 长内积 `K=1024`（`v7_l2_strong.summary.txt`）**：对比最优对称 4 路强 RVV（`586` 拍，`1.75 MAC/拍`），`vdot16.acc` 耗时 **`366` 拍**（`2.80 MAC/拍`，**1.60×** vs 最优 RVV / **5.70×** vs 标量 `2,085` 拍）。
3. **L3 算子与冷热访存（`v7_l3_*.summary.txt`、`v8_gemv_memwall.summary.txt`、`v8_l3_llm_block.summary.txt`）**：
   - 热 L1D GEMV（`32×256`）：4 行强 RVV `3,654` 拍 → 同 4 行 `vdot16.acc` **`1,623` 拍（2.25×）** → 8 行消融 `1,407` 拍（2.60×）；Attention `Q·K^T`（`32×128`）同 4 行 **`2.14×`**（`2,065 → 964` 拍）。
   - **GEMV 4KB→128KB 冷热访存曲线**：同 4 行加速比随规模从 `2.12× (4KB)` → `2.43× (16KB)` → `2.62× (64KB)` → `2.65× (96KB)` → **`2.66× (128KB，5.91 MAC/拍)`** 持续上升。从 64KB 冷权重起，**4 行 `vdot16.acc` 反超 8 行**（128KB `22,186 vs 22,805` 拍），该现象与 4/8 条跨步流对硬件预取器及 MSHR 争用差异的假说一致（尚待硬件计数器消融）。
   - W8A8 整数代理微层（`11,776 MACs`，线性移位夹紧与分段线性门控）：同 4 行 **`1.86×`**（`11,326 → 6,084` 拍 / 相对标量 `3.83×`）。
4. **真实 5 层 W8A8 `stories260K`（`v8_stories260k.summary.txt`）**：加载开源 `karpathy/tinyllamas` 真实预训练权重（`dim=64, hidden=172→176, 5 层, 8Q/4KV GQA, 512 词表`），运行真实 FP32 RMSNorm、RoPE、Causal GQA Softmax 与 SwiGLU，2 步生成 `" Once upon"`（`toks=403,407`，末步 512 维 FP32 logits 与同代码 RVV 逐比特一致，两词与 Python Q8 参考一致）：4 行强 RVV `562,401` 拍 → **同 4 行 `vdot16.acc` `317,060` 拍（`1.77×`，指令 `-10.5%`）** → **8 行 `278,279` 拍（`2.02×`，指令 `-15.2%`）**。
5. **发射带宽诊断（`v8_issue_bw.summary.txt`）**：以 `N=128` 减 `N=64` 扣除固定开销后的边际斜率测得：纯 `vdot16.acc` `0.95`、纯 `vle8.v` `1.02`、交替配对 `1.94–2.09` 拍/对（≈1.0 向量指令/拍），支持 GEMV 主导瓶颈在于后端向量发射节奏而非 7 拍 RAW 的判断。

---

## 6. 口径与边界说明

- **PPA 非后端签核**：表 3 为 Nangate45 单 `VIMacU` 综合后估算；OpenSTA 4 点均无 Tcl/netlist Error，但 `2.0 ns` 约束未收敛（`v8` WNS `−0.46 ns` / TNS `−539.41 ns`），仅供同口径相对对比。
- **工具链与证据标签**：Binutils/NEMU 补丁为赛题本地定制件；`v8_sew16_diff`、`v8_traps` 与 `v8_stories260k` 归档摘要保留构建期旧横幅/旧 `BIT_EXACT_OK` 标签（最终源码输出 `GOLDEN_TOKENS_OK` / `FINAL_LOGITS_BIT_EXACT_OK`），功能断言与周期数值完全一致。
