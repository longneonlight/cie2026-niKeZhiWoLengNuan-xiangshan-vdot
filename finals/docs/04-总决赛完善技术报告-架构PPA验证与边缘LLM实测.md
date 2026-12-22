# 2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 总决赛技术升级报告（`finals_v6`）

**项目**：面向边缘 AI 大语言模型推理的 RISC-V 自定义 `vdot` 指令设计与微架构优化（香山昆明湖 V2）  
**团队**：你可知我冷暖（陈炯、周振杨）  
**最终版本**：`finals_v6`（全部功能、性能与 PPA 实测均基于 `emu-finals-v6`、`nemu-finals-v5.so` 与 Nangate 45nm ABC `stime`）

---

## 1. 总决赛阶段的问题定位与工程迭代脉络

在选拔赛完成三阶段 100% 合规交付后，我们针对总决赛评审细则（可行性 20 分、探索性 10 分、创新性 10 分）与边缘 LLM 推理真实需求，完成了四轮深度迭代（`v2` 复用 → `v3` 家族原型 → `v4` CSA+`SEW=16` → **`v5` 单共享参数化 CSA 树 + 58 级零恶化 + 公平 4 行强 RVV 闭环**）：

1. **口径严谨化与真实 45nm STA 闭环**：纠正选拔赛阶段将 `-top VIMacU` 误称为“整核门数”的口径偏差，统一标定为 **`VIMacU` 单执行单元级**，并搭建 **Yosys + Nangate 45nm + ABC `stime`（`buffer; upsize; dnsize; topo; stime`）** 真实静态时序与面积评估流程。
2. **微架构最优性打磨（`finals_v6`）**：针对 `v3`（串行 CPA 导致 `ltp=70` 级）与 `v4`（并列 3 棵 CSA 树导致 `ltp=59` 级与面积偏高）的问题，在 `v5` 中将 `SEW=8` 低半区与 `SEW=16` 满载输入前置复用进 **同一套参数化 3:2 CSA 压缩树**（`numVecModule = VLEN / 64`，零硬编码 `vimacs(0)/vimacs(1)`），并将 `mgu.io.out.vd` 合并为 **单级 2:1 输出 Mux**——成功将 `ltp -noff` **严格压回原版 58 级（+0 级）**，通用门数降至 `69,718`（比初版单指令独立单元 `71,599` 还少 1,881 门（注：v1 71,599 门为选拔赛旧脚手架口径））。
3. **方案 A 指令家族、无冲突编码与 NEMU 健壮性**：赛题标准 `vdot.vv`（`0xFA20A1D7`）100% 锁定 `SEW=8`；扩展家族（`hasVdotExt` 独立开关）支持 `vdot.acc.vv`、`vdot16.vv`、`vdot16.acc.vv`（原生支持 `SEW=8/16` 双精度满载）、`vdot2.vv`（迁至 `funct6=010101 / 0x15` 彻底避让 `Zvdot4a8i` 草案槽位）；`VIMacU` 显式增加 `vstart =/= 0.U` 检查；NEMU `vdot16_e16_sum` 改用 `uint32_t` 累加消除 C 有符号溢出 UB。
4. **完全公平的强基线对比与边缘 LLM 算子闭环**：L3 强 RVV 1.0 基线同样采用 **4 行输出驻留分块（4 组 `m4` 累加器复用 `X_vec`）+ 统一 warmup 热 Cache**，且 L2/L3 全部使用通用内联宏 `vdot_intrinsics.h`（告别硬编码 `.word`），避免任何不公平对比。

---

## 2. 零新增乘法器复用与单共享参数化 3:2 CSA 微架构（`finals_v6`）

### 2.1 `VIMac64b` 乘积复用与真 `VLEN` 参数化
香山 `VIMacU` 内置 `numVecModule = VLEN / 64` 个 64×64 Booth-Radix4 + Wallace 乘法阵列（`VIMac64b`）。在 `useWiden = widen || isVdotIn` 下，仅在 `yunsuan` 中增加 4 行只读端口 `io.vdFull := walOut`：
- **`SEW = 8`**：每个模块在单拍单 uop 内输出 8 个 16-bit 乘积，共 `8 * numVecModule`（`VLEN=128` 为 16 个）；
- **`SEW = 16`**：每个模块原生切槽输出 4 个 32-bit 乘积，共 `4 * numVecModule`（`VLEN=128` 为 8 个，覆盖全部 8 个 `int16` 元素）。

### 2.2 单共享 CSA 树、操作数隔离与单级输出 Mux
- **前置复用 + 9→6 首轮压缩**：`sharedTerms32`（长度 `4 * numVecModule`）前置 `Mux` 选择 `SEW=16` 或 `SEW=8` 低半区乘积，并将 `accTerm32` 直接并入首轮 3:2 CSA 压缩（9 项→6→4→3→2 仅需 4 级 FA，与 8 项同深度）。
- **操作数隔离（Operand Isolation）**：`sharedTerms32` 与 `highTerms32` 均在输入端按需门控清零，执行普通 `vmul/vmacc/vwmul` 时归约树零无效动态翻转。
- **单级最终 CPA 与单级输出 Mux**：主通路仅保留 1 个最终 32 位 CPA（`finalSum32`，`vdot2.vv` 直接复用它作低路，仅并行增 1 个 19 位 CPA 算高路）；既有 `mgu.io.out.vd` 仅经过单级 `Mux(outIsVdot, vdotRes, mgu.io.out.vd)`，彻底保护原版关键路径。

---

## 3. Nangate 45nm 三点消融 PPA + 真实 ABC 静态时序（`VIMacU` 执行单元级）

| `VIMacU` 配置 | Yosys 通用门 | `ltp -noff` | 45nm 单元数（含缓冲/DFF） | 45nm 面积（`µm²`） | 相对原版面积 | ABC 延迟（`ns`） | 估算 `Fmax`（`MHz`） |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline**（`hasVdot=false`） | `63,768` | **`58`** | `71,725` | `81,328.17` | 基准 | **`1.517 ns`** | **`659.2 MHz`** |
| **Contest-Min**（赛题 `vdot.vv`，19b CSA+门控） | `64,994` | **`58` (`+0`)** | `73,257` | `82,517.99` | **`+1.46%`** | **`1.644 ns`** | **`608.4 MHz`** |
| **finals_v6**（5 指令 + `SEW=8/16` + 共享 CSA+门控） | `69,718` | **`58` (`+0`)** | `80,054` | `94,053.88` | **`+15.65%` FU（仅 `VIMacU` 单元级）** | **`1.662 ns`** | **`601.8 MHz`** |

关键结论：`finals_v6` 的 `ltp -noff` 与原版 `VIMacU` **完全持平（58 级，+0 级）**，45nm ABC 延迟仅比 `Contest-Min` 多 `18.0 ps`（+1.10%）；`Contest-Min` 面积增量仅 **+1.46%**；全功能 `finals_v6` 仅增 `0.0128 mm²`（单 `VIMacU` 单元级综合口径）。

---

## 4. 软硬件协同验证闭环（`emu-finals-v6` + `nemu-finals-v5.so`）

- **静态译码互斥**：`check-decode-disjoint.py` 穷举校验全部 **471 条** `VecDecoder` 表项（110,685 对），**0 处重叠**（且 `VDOT2_VV = 0x15` 避开 `Zvdot4a8i`）。
- **全量动态 difftest（473 项 NEMU difftest 0 失配 + 16 项 RTL 陷阱自检）**：
  - `test_vdot_family_diff_v6`：**363 项 PASS**（62,344 条指令 **0 失配**），覆盖 5 指令定向/边界/250 随机、脏旧 `vd`、`tu/mu`、`vl=0/4/8/16`、`vd==vs1`、8 连 RAW，以及与既有 `vmul/vmacc/vnmsac/vwmul/vwmacc` 交错回归。
  - `test_sew16_diff_v5`：**110 项 PASS**（24,916 条指令 **0 失配**），完整覆盖 `SEW=16` 下 `-32768*-32768`、`-32768*32767`、`vl=0/4/8`、`tu/mu`、`vd==vs1` 别名、8 连 RAW 链与 50×2 随机。
  - `test_vdot_traps_clean_v5`：**16 项纯净陷阱 PASS**（`mcause=2`）。

---

## 5. 三层公平性能实测与诚实瓶颈归因（全部跑在 `emu-finals-v6`）

1. **L1 微基准（`R²=1.000000`）**：赛题峰值 **4.00×**（`4.000` vs `1.000` 拍/轮），`vdot16.vv` 达 **16 MACs/拍**；实测 `vdot*.acc` 背靠背 RAW 环路精确 **7.000 拍/条**（2 拍 FU + 唤醒/VRF 读/写回旁路环路），4 路累加器交错隐藏至 **1.750 拍/条**。
2. **L2 长内积 `K=1024`**：强 RVV 1.0（`vwmul+vwadd.wv`，因 `e8→e16→e32` 两级拓宽需循环内切换 `vsew`）跑 `699` 拍，快于无累加题面 `vdot.vv`（`1,020` 拍）；扩展 `vdot16.acc.vv` 仅 **`366` 拍**（相对强 RVV **1.91×**、相对 `vdot.vv` **2.79×**、相对标量 **5.70×**）。
3. **L3 边缘 LLM 公平对比（4 行分块强 RVV + 统一热 Cache + `vdot_intrinsics.h` 宏）**：
   - **W8A8 Linear GEMV（`32×256 = 8,192 MACs`）**：标量 `16,222` 拍 → **公平 4 行分块强 RVV `3,655` 拍** → 题面 `vdot.vv` `7,054` 拍 → `vdot.acc` `2,879` 拍 → **`vdot16.acc` `1,578` 拍**（**5.19 MACs/拍**，相对公平 4 行强 RVV **2.32×**、相对标量 **10.28×**、相对题面 `vdot.vv` **4.47×**，指令压缩 **26.8×**）。
   - **Self-Attention `Q·K^T`（`T=32, D=128 = 4,096 MACs`）**：标量 `8,311` 拍 → **公平 4 行分块强 RVV `2,055` 拍** → **`vdot16.acc` `975` 拍**（**4.20 MACs/拍**，相对公平 4 行强 RVV **2.11×**、相对标量 **8.52×**）。
4. **诚实的 Roofline 与周期瓶颈拆解**：在香山昆明湖 V2（多端口 L1D 约 `32 B/cyc` 带宽、`OI=0.80` 处访存屋顶 `25.6 MAC/cyc`、算力屋顶 `16 MAC/cyc`）上，`vdot16.acc` 实测 `5.19 MAC/cyc`（每轮 64 MACs 耗 `12.33` 拍）尚未触及 L1D 带宽天花板；基于 L1 实测 7 拍 RAW 依赖间隔，4 路累加器对应的 RAW 理论上界为 **`4×16 / 7 = 9.14 MAC/cycle`**；实测 `5.19 MAC/cycle`（`12.33` 拍/64 MACs）与 `9.14` 上界之间的差距，还包含访存、地址生成、循环控制与写回排空等重叠开销（尚未通过消融实验精确拆分）。
