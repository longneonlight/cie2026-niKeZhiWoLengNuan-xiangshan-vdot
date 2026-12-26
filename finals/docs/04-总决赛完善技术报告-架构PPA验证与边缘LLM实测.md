# 2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 总决赛技术升级报告（`finals_v7`）

**项目**：面向边缘 AI 大语言模型推理的 RISC-V 自定义 `vdot` 指令设计与微架构优化（香山昆明湖 V2）  
**团队**：你可知我冷暖（陈炯、周振杨）  
**最终版本**：`finals_v7`（极简面积版：全量 `480+16` 验证、L1–L3 性能基准与端到端 W8A8 Transformer 解码层 100% 实测自 `emu-finals-v7`，辅以 GNU `binutils 2.42` 原生汇编/反汇编、Verilator RTL 操作数隔离翻转率实测及 `VLEN=128/256` Nangate 45nm PPA）

---

## 1. 总决赛阶段的问题定位与工程迭代脉络

在选拔赛完成三阶段 100% 合规交付后，我们针对总决赛评审细则（可行性 20 分、探索性 10 分、创新性 10 分）与边缘 LLM 推理真实需求，完成了多轮深度迭代（`v2` 复用 → `v3` 家族原型 → `v4` CSA+`SEW=16` → **`finals_v6` 共享主 32 位 CSA + 门控高半区 32 位 CSA + 58 级逻辑深度保持 + 统一 `v6` 强 RVV 与 8 行分块消融闭环**）：

1. **口径严谨化与真实 45nm STA 闭环**：纠正选拔赛阶段将 `-top VIMacU` 误称为“整核门数”的口径偏差，统一标定为 **`VIMacU` 单执行单元级**，并搭建 **Yosys + Nangate 45nm + ABC `stime`（`buffer; upsize; dnsize; topo; stime`）** 真实静态时序与面积评估流程。
2. **微架构最优性打磨（`finals_v6`）**：针对 `v3`（串行 CPA 导致 `ltp=70` 级）与 `v4`（并列 3 棵 CSA 树导致 `ltp=59` 级与面积偏高）的问题，在 `finals_v6` 中将 `SEW=8` 低半区与 `SEW=16` 满载输入前置复用进 **共享主 32 位 3:2 CSA 压缩树**（`numVecModule = VLEN / 64`，零硬编码 `vimacs(0)/vimacs(1)`），高半区采用按需门控 32 位 CSA 树消除窄位宽符号扩展误差（验证 `0x00014080` 反例），并将 `mgu.io.out.vd` 合并为 **单级 2:1 输出 Mux**——使 `ltp -noff` **严格保持原版 58 级（+0 级）**，通用门数降至 `69,718`（比初版单指令独立单元 `71,599` 少 1,881 门；注：`v1` 为选拔赛旧脚手架口径）。
3. **方案 A 指令家族、无冲突编码与 NEMU 健壮性**：赛题标准 `vdot.vv`（`0xFA20A1D7`）100% 锁定 `SEW=8`；扩展家族（`hasVdotExt` 独立开关）支持 `vdot.acc.vv`、`vdot16.vv`、`vdot16.acc.vv`（原生支持 `SEW=8/16` 双精度满载）、`vdot2.vv`（迁至 `funct6=010101 / 0x15` 彻底避让 `Zvdot4a8i` 草案槽位）；`VIMacU` 显式增加 `vstart =/= 0.U` 检查；NEMU `vdot16_e16_sum` 改用 `uint32_t` 累加消除 C 有符号溢出 UB。
4. **完全公平的强基线对比与边缘 LLM 算子闭环**：L3 强 RVV 1.0 基线同样采用 **4 行输出驻留分块（4 组 `m4` 累加器复用 `X_vec`）+ 统一 warmup 热 Cache**，且 L2/L3 全部使用通用内联宏 `vdot_intrinsics.h`（告别硬编码 `.word`），避免任何不公平对比。

---

## 2. 零新增乘法器复用与共享主 3:2 CSA 微架构（`finals_v6`）

### 2.1 `VIMac64b` 乘积复用与 SEW / VLEN 扩展的 AI 应用场景
香山 `VIMacU` 内置 `numVecModule = VLEN / 64` 个 64×64 Booth-Radix4 + Wallace 乘法阵列（`VIMac64b`）。在 `useWiden = widen || isVdotIn` 下，仅在 `yunsuan` 中增加 4 行只读端口 `io.vdFull := walOut`：
- **`SEW = 8`（`16×int8 → int32`，已硬件闭环）**：面向边缘端 W8A8 量化 LLM（1B–7B Decode 阶段 Linear GEMV、量化 KV-Cache Attention `Q·K^T`）与 CNN（YOLO/MobileNet）低比特推理；
- **`SEW = 16`（`8×int16 → int32`，已通过 110 项硬件 difftest 闭环）**：面向 LLM **激活离群值敏感层（原生单指令 W16A16，配合 `vsext.vf2` 解包支持 W8A16）**以及端侧语音 ASR（Whisper）/ 雷达与音频 DSP（FIR 滤波，配合受控定点缩放避免 `int32` 累加溢出），单 uop 原生复用同一套 32-bit 主 CSA 树且零新增乘法器；
- **`VLEN = 128 → 256 → 512` 扩展场景与 `VLEN=256` 真实 45nm 综合验证**：`VIMacU.scala` 已通过 `nLow = 4 * numVecModule` 与 `hiW = 16 + log2Ceil(nLow)` 完成归约网络参数化并在 `VLEN=128`（边缘端轻量级 1B–3B Decode，16 MACs/拍）完成全栈仿真验证；我们进一步将输入分组泛化为 `groupBy(_._2 % numVecModule).toSeq.sortBy(_._1)`（同时参数化 `ByteMaskTailGen`）并实际生成了 **`VLEN=256`（`numVecModule=4`，17 项 6 级主 CSA + 20-bit Baugh-Wooley 高半区 CSA，32 MACs/拍）**的 `VIMacU` SystemVerilog，在 Nangate 45nm 下完成实测综合对比（`evidence/ppa5_final_vlen256_*.txt`）：Baseline `129,994.2 µm²`（`ltp=58`, `1.559 ns`）→ `finals_v7` **`139,818.9 µm²`（仅增 `+7.56%` FU、严格 0 新增 DFF、`ltp=60` 精确吻合 `+2` 级理论预测、延迟 `1.704 ns` 仅比 `VLEN=128` 多 `15.2 ps`）**；向 `VLEN=512`（服务器长上下文 Attention，64 MACs/拍）扩展时可沿 `vdot2.vv` 思路按 128-bit 子通道分段归约，并同步扩展整核与 NEMU 模型。

### 2.2 极简面积共享主 CSA 树、Baugh-Wooley 19 位无符号偏置与理论下界论证（`finals_v7`）
- **前置复用 + 9→6 首轮压缩**：`sharedTerms32`（长度 `4 * numVecModule`）前置复用 `SEW=16` 与 `SEW=8` 低半区（高 16 位仅单符号位门控），将 `accTerm32` 并入首轮 3:2 CSA 压缩（9 项→6→4→3→2 仅需 4 级 FA）。
- **Baugh-Wooley 常数偏置消除高半区符号扩展**：对高半区 8 个 16-bit 有符号乘积反转最高符号位，化为 8 个无符号数（`int8×int8` 精确总和上限 $8 \times 49,152 = 393,216 < 2^{19}$，即使任意 `int16` 亦满足 $8\times 65535 = 524,280 < 2^{19}$，**19-bit 无符号 CSA 压缩 0 溢出且较 32b 树省 40% FA**）；固定偏置 $-8\times 2^{15} = -2^{18}$ 通过与 CSA 并行的 14-bit 高位减法器融入 `accTerm32`，`vdot2` 高路仅需 **19-bit 无符号 CPA + 1 个反相器**还原符号位。
- **操作数隔离（Operand Isolation）与 Verilator RTL 翻转率实测**：`sharedTerms32` 与 `highTermsU` 均在输入端按需门控清零。我们在 Verilator 中对完整 `VIMacU` RTL（监控全部 82 条 `vdot` CSA/CPA 内部线网共 1,917 bit，含高半区 19b CSA 子集 26 线 483 bit，对比开启/关闭隔离）进行了 4 组 2,000 拍翻转率实测（`evidence/v7_toggle_rate.log`）：① **100% 非 `vdot` 常规 RVV（`vmul/vmacc/vwmul`）**下无效翻转从 `1,701,675` 次（`44.38%`）降至 **`0` 次（`0.00%`，100.00% 消除）**；② **100% 8 元素 `vdot.acc`**下高半区 19b CSA 翻转 **100.00% 消除**（整体降 `24.58%`）；③ **混合负载（10% `vdot16.acc` + 90% 常规 RVV）**下翻转率从 `44.77%` 降至 **`8.24%`（净降 `81.60%`）**；④ **100% 满载 `vdot16.acc`**下两者翻转数逐比特相等（`1,785,818 == 1,785,818`，0 偏差）。
- **`ltp = 58` 约束下的 5 项面积下界论证**：① 乘法阵列增量 = 0（绝对下界）；② 主 CSA 树宽 32-bit 为 `SEW=16` 多态复用的精确位宽下界；③ 高半区 CSA 宽 19-bit 为 $\lceil\log_2(393,216)\rceil=19$ 无符号信息论下界；④ 每条独立标量输出通道 1 个最小位宽 CPA（主通路 1×32b + `vdot2` 1×19b，`ltp=58` 下的时序-面积 Pareto 最优）；⑤ 既有 `Mgu` 路径仅过单级 2:1 输出 Mux。
- **与 RVV AI 提案（`Zvdot4a8i` / `IME`）的差异化定位与共存**：① 对比 **`IME`**：`IME` 2D Tile 面向大 batch Prefill GEMM，但在边缘端 `batch=1` Decode（`M=1` GEMV）下 2D Tile 利用率退化至 $1/M$（12.5%–25%），而 1D `vdot16.acc` 保持 100% 阵列利用率且零矩阵状态；② 对比 **`Zvdot4a8i`**：行主序 `.vv` 虽免重排但每行尾端需 `vredsum.vs`（短维 Attention 开销显著），`.vx` 虽免尾归约但需离线 4-byte VNNI 权重重排（不适合每步动态追加行主序的 Attention `K_cache`）；`vdot16.acc` 兼得零重排与零尾归约，且全家族编码避让 `Zvdot4a8i`（`vdot2=0x15`），`vdot2.vv` 验证了同底座仅改路由即可共存。

---

## 3. Nangate 45nm 四点演化 PPA + 真实 ABC 静态时序（`VIMacU` 执行单元级）

| `VIMacU` 配置 | Yosys 通用门 | `ltp -noff` | 45nm 单元数（含缓冲/DFF） | 45nm 面积（`µm²`） | 相对原版面积 | ABC 延迟（`ns`） | 估算 `Fmax`（`MHz`） |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline**（`hasVdot=false`） | `63,768` | **`58`** | `71,725` | `81,328.17` | 基准 | **`1.517 ns`** | **`659.2 MHz`** |
| **Contest-Min**（赛题 `vdot.vv`，20b CSA+门控） | `64,994` | **`58` (`+0`)** | `73,257` | `82,517.99` | **`+1.46%`** | **`1.644 ns`** | **`608.4 MHz`** |
| **finals_v6**（5 指令 + `SEW=8/16` + 32b 高半区） | `69,718` | **`58` (`+0`)** | `80,054` | `94,053.88` | `+15.65%` FU | `1.662 ns` | `601.8 MHz` |
| **finals_v7（Baugh-Wooley 19b 偏置极简版）** | **`67,336`** | **`58` (`+0`)** | **`77,166`** | **`86,364.61`** | **`+6.19%` FU（单单元级）** | **`1.689 ns`** | **`592.0 MHz`** |
| **`VLEN=256` Baseline**（`numVecModule=4`） | `97,784` | `58` | `109,217` | `129,994.20` | `VLEN=256` 基准 | `1.559 ns` | `641.5 MHz` |
| **`VLEN=256` `finals_v7`**（17 项主 CSA + 20b 高半区） | **`103,789`** | **`60` (`+2`)** | **`119,110`** | **`139,818.91`** | **`+7.56%` FU（0 新增 DFF）** | **`1.704 ns`** | **`586.7 MHz`** |

关键结论：① 四点 `ltp -noff` 均严格保持 **58 级（+0 级）**，且 `Baseline`/`Contest-Min`/`finals_v7` 触发器数完全一致（`1,840` 个 DFF = `8,323.67 µm²`，**0 新增触发器**）；② `finals_v7` 单 `VIMacU` 面积净增仅 **`+5,036.4 µm² (+6.19% / +0.0050 mm²)`**，较 `v6` 纯组合面积（`80,511.8 → 78,041.0 µm²`）削减 `2,470.9 µm²`（**`-32.9%` 组合增量**，总门数 `67,336` 比初版单指令 `v1` 少 **4,263 门**）；③ 时序物理成因：原版 58 级路径位于 S0/S1 高速 `NAND/AOI`（`1.517 ns`），加入 S2 归约树后 S2 逻辑级数仍 `≤58` 级，但 `XOR/FA` 单元单级延迟约 `3× NAND2`，使 S2 物理延迟（`1.644–1.689 ns`）成为新的主导级（`v7` 较最小版仅 `+2.78%`，较 `v6` `+27.7 ps` 为 `<0.8 FO4` 启发式波动与 14b `accHiDec` 到达偏斜共同作用）。

---

## 4. 软硬件协同验证与 GNU Binutils 工具链闭环（`emu-finals-v7` + `nemu-finals-v5.so`）

- **静态译码互斥与 GNU `binutils 2.42` 原生汇编/反汇编**：`check-decode-disjoint.py` 穷举校验全部 **471 条** `VecDecoder` 表项（110,685 对），**0 处重叠**（且 `VDOT2_VV = 0x15` 避开 `Zvdot4a8i`）。同时已提交 GNU `binutils 2.42` 补丁（`patches/binutils-2.42-vdot.diff`），在 `riscv-opc.h/c` 注册全部 5 条指令，实测 `as-new -march=rv64gcv` 可原生汇编产出精准机器码（`vdot.vv v3,v2,v1` → `0xfa20a1d7`），`objdump -d` 可直接反汇编真实 `bench_l3_llm_block_v7.elf` 内循环为 `vdot16.acc.vv v10..v17`（见 `evidence/objdump_vdot_demo.txt`）。
- **全量动态 difftest（480 项 NEMU difftest 0 失配 + 16 项 RTL 陷阱自检）**：
  - `test_vdot_family_diff_v7`：**370 项 PASS**（63,287 条提交指令 **0 失配**），覆盖 5 指令定向/边界/300 随机（50×6）、`0x00014080` CSA 进位保留反例、Baugh-Wooley `0x0003FFFF`/`0x00040000` 借位边界、`vdot2` 高路极值、`vd==vs1==vs2` 三源别名、`vsmul.vv` `vxsat` 隔离、脏旧 `vd`、`tu/mu`、`vl=0/4/8/16`、8 连 RAW，以及与既有 `vmul/vmacc/vnmsac/vwmul/vwmacc` 交错回归。
  - `test_sew16_diff_v5`：**110 项 PASS**（24,917 条提交指令 **0 失配**），完整覆盖 `SEW=16` 下 `-32768*-32768`、`-32768*32767`、`vl=0/4/8`、`tu/mu`、`vd==vs1` 别名、8 连 RAW 链与 50×2 随机。
  - `test_vdot_traps_clean_v5`：**16 项纯净陷阱 PASS**（`mcause=2`，1,070 条指令）。

---

## 5. 三层公平性能实测、端到端 Transformer 层与瓶颈归因（100% 跑在 `emu-finals-v7`）

1. **L1 微基准（`v7_l1_peak.log`，`R²=1.000000`）**：赛题峰值 **4.00×**（`4.000` vs `1.000` 拍/轮），`vdot16.vv` 达 **16 MACs/拍**；实测 `vdot*.acc` 背靠背 RAW 环路精确 **7.000 拍/条**（2 拍 FU + 唤醒/VRF 读/写回旁路环路），4 路累加器交错隐藏至 **1.750 拍/条**。
2. **L2 长内积 `K=1024`（`v7_l2_strong.log`，同程序热 Cache + 独立标量参考）**：实测三套强 RVV 1.0 基线——1 路 `vwmul+vwadd.wv`（`699` 拍）、固定 `e16,m2` 零 `vsetvli` 4 路基线（`842` 拍，因 `vsext.vf2` 与 `m2→m4` 拆分反而变慢），以及**对称 4 路 `vwmul+vwadd.wv` 最优 RVV（`586` 拍，`456` 指令，`1.75 MAC/拍`）**。即便对比最强的对称 4 路 RVV，`vdot16.acc.vv`（**`366` 拍**，`360` 指令，`2.80 MAC/拍`）仍领先 **1.60×**（相对 1 路强 RVV **1.91×**、相对 4 路 `e16,m2` RVV **2.30×**、相对 `vdot.vv` **2.79×**、相对标量 `2,085` 拍 **5.70×**）。
3. **L3 边缘 LLM 统一实测（`v7_l3_gemv_fair.log` / `v7_l3_attn_fair.log` / `v7_l3_llm_block.log`，100% `emu-finals-v7`）**：
   - **W8A8 Linear GEMV（`32×256 = 8,192 MACs`）**：标量 `15,961` 拍 → **4 行强 RVV `3,654` 拍**（零 `vsetvli` `e16,m2` RVV 为 `5,231` 拍）→ 题面 `vdot.vv` `7,053` 拍 → `vdot.acc` `3,005` 拍 → **`vdot16.acc` 4 行分块 `1,623` 拍**（`5.05 MAC/拍`，相对 4 行强 RVV **2.25×**、相对标量 **9.83×**）→ **`vdot16.acc` 8 行分块消融 `1,407` 拍**（**5.82 MAC/拍**，相对 4 行强 RVV **2.60×**、相对标量 **11.34×**、相对 `vdot.vv` **5.01×**，动态指令较 4 行强 RVV 减 **33.8%**、较标量压缩 **29.5×**）。
   - **Self-Attention `Q·K^T`（`T=32, D=128 = 4,096 MACs`）**：标量 `8,377` 拍 → **4 行强 RVV `2,065` 拍**（`e16,m2` RVV 为 `2,847` 拍）→ `vdot16.acc` 4 行分块 **`964` 拍**（`4.25 MAC/拍`，**2.14×** vs 4 行强 RVV / **8.69×** vs 标量）→ **8 行分块消融 `838` 拍**（**4.89 MAC/拍**，相对 4 行强 RVV **2.46×**、相对标量 **10.00×**）。
   - **端到端 W8A8 Transformer Decoder Layer（`D=32, H=2, FFN=64, V=16 = 11,264 MACs` + 全套非 MAC 算子）**：完整执行 QKV 投影 → 动态 KV-Cache 追加 → Multi-Head Attention（$Q\cdot K^T$ + 加权 $V$）→ $W_o$ 残差 → SwiGLU FFN（$W_{\text{gate}}/W_{\text{up}}/$整数 SiLU$/W_{\text{down}}$ + 残差）→ LM Head → Argmax Next-Token ID，三方案 16 维词表 logits 逐比特一致（`tok=11, top0=0x00007cb3 OK`）：标量 `23,178` 拍（`91,880` 指令）→ 4 行强 RVV `11,287` 拍（`16,616` 指令）→ **`vdot16.acc` 8 行分块 `6,027` 拍（`14,732` 指令）**，计入全部非矩阵乘开销后整层端到端仍实现 **1.87×（对强 RVV）/ 3.85×（对标量）** 实测加速！
4. **Roofline 与 4 行→8 行分块消融瓶颈分析**：在香山昆明湖 V2（多端口 L1D 假设 `32 B/cyc` 带宽、`OI=0.80` 处访存屋顶 `25.6 MAC/cyc`、算力屋顶 `16 MAC/cyc`）上，结合 L1 实测 7 拍 RAW 依赖间隔，4 路累加器受限于 **`4×16/7 = 9.14 MAC/cycle`** RAW 上界（实测 `5.05 MAC/cycle`，`12.68` 拍/轮）。当分块扩至 **8 行消融（8 个独立累加器解开 7 拍 RAW 环路、RAW 上界抬升至 `16.0 MAC/cycle`）** 后，GEMV 周期再降 **13.3%**（吞吐 **+15.4%** 至 **`5.82 MAC/cycle`**，Attention 同降 **13.1%**），证实 4 行确实部分受 RAW 与 `X_vec` 摊薄约束，而解开 RAW 后的剩余差距主要归因于后端向量访存端口竞争与标量地址控制开销。
