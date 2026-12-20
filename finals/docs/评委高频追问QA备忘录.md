# 2026 CIE 全国 RISC-V 大赛总决赛 · 评委高频追问 Q&A 备忘录（`finals_v5`）

> 团队：**你可知我冷暖**（陈炯、周振杨）｜所有数字与 [数值表-总决赛版.md](file:///D:/xiangshan/_finals-20261220/数值表-总决赛版.md) 100% 一致

---

## Q1：你们报告的面积是香山整核还是单个执行单元？`finals_v5` 面积增加了多少？
**标准答复**：明确是 **`VIMacU` 单个向量乘加执行单元**的综合口径（Yosys `-top VIMacU -flatten`），不是香山昆明湖整核（百万门级）。在 **Nangate 45nm（含缓冲/DFF）** 统一口径下：
- **赛题最小复用版 `Contest-Min`（仅 `vdot.vv`）**：`81,328 → 82,518 µm²`，仅增 **`+1.46%`**（`+1,190 µm²`），`ltp -noff = 58` 级不变。
- **总决赛全功能 `finals_v5`（5 指令 + `SEW=8/16` + 共享 CSA + 门控）**：`94,080 µm²`，相对 `VIMacU` 增 **`+15.68%`**（`+0.0128 mm²`），放在香山百万门级整核尺度下占比 **`< 0.5%`**，且通用门数 `69,685` 仍比初版单指令独立单元（`71,599`）少 1,914 门。

---

## Q2：你们的 4.00× 基线公平吗？如果强 RVV 基线也做 4 行分块和热 Cache 会怎样？
**标准答复**：我们专门做了 **完全公平的 L3 对比（`emu-finals-v5` 实测）**：
- 给强 RVV 1.0 基线（`vwmul.vv m1→m2 + vwadd.wv m2→m4`）**同样加上 4 行输出驻留分块（`v8/v12/v16/v20` 四个 `m4` 累加器复用 `X_vec`）和统一 warmup 热 Cache**，且把 `vsetivli` 摊薄到 4 行一次（RVV 1.0 因 `e8→e16→e32` 两级拓宽客观必须切换 `vsew`，无法在循环内完全消除）。
- 实测结果：在 `32×256` GEMV 上，公平 4 行强 RVV 从未分块的 4,998 拍降到 **3,698 拍**（快于无累加的题面 `vdot.vv` 7,302 拍）；而我们的 **`vdot16.acc.vv`（同样 4 行分块 + 热 Cache）仅需 1,571 拍**，依然领先公平 4 行强 RVV **2.35×**、领先标量 **10.33×**！在 `32×128` Attention `Q·K^T` 上同样领先公平 4 行强 RVV **2.11×**、领先标量 **8.52×**。

---

## Q3：扩展了 5 条指令和 `SEW=16`，关键路径组合深度与主频有没有恶化？
**标准答复**：我们在迭代中彻底解决了这个问题：
- `finals_v3`（串行 CPA）曾恶化至 70 级，`finals_v4`（并列 3 棵 CSA 树）压到 59 级；
- **`finals_v5`** 将 `SEW=8` 低半区与 `SEW=16` 前置复用进 **单共享参数化 3:2 CSA 树**，并将 `mgu.io.out.vd` 合并为 **单级 2:1 输出 Mux**，使 `ltp -noff` **严格回归原版 58 级（+0 级）**！
- 在 Nangate 45nm ABC `stime`（`buffer; upsize; dnsize; topo; stime`，`WireLoad="none"`）实测中：Baseline `1.517 ns`（659 MHz）→ `Contest-Min` `1.644 ns`（608 MHz）→ **`finals_v5` `1.671 ns`（598 MHz，仅比 `Contest-Min` 多 27.7 ps / +1.68%）**。

---

## Q4：为什么 `vdot16.acc` 理论峰值 16 MACs/拍，GEMV 实测是 5.21 MACs/拍？瓶颈在哪？
**标准答复**：香山昆明湖 V2 拥有多端口 L1D（≥32 B/cyc，在 `OI=0.80` 处访存屋顶 25.6 MAC/cyc），因此 `5.21 MACs/拍`（每轮 64 MACs 耗 `12.27` 拍）**并非受限于 L1D 带宽**，而是由三部分微架构开销构成：
1. **7 拍 RAW 依赖环路（~7.0 拍）**：4 路累加器恰好在 4 条 `vdot16.acc` 发射后等待第 1 路写回唤醒；
2. **内层循环 5 路指针标量地址递增与分支发射（~3.5 拍）**；
3. **外层 4 行结束时的 `vsetivli` + `vmv.x.s` 标量提取排空（~1.8 拍）**。
只要进一步扩大到 **8 行分块（8 个累加器完全覆盖 7 拍 RAW 环路）**，即可继续向 16 MACs/拍峰值逼近。

---

## Q5：为什么不新增 8 个 8×8 乘法器，而要复用 `VIMac64b`？
**标准答复**：我们第一版（v1）做过独立 `VDotUnit`，综合净增 **+5,497 门**（71,599 门）。复用香山 `VIMacU` 既有的 `N = VLEN/64` 个 64×64 Booth 阵列（仅在 `yunsuan` 加 4 行引出 `io.vdFull := walOut`），**零新增乘法器**，单 uop 就能同时输出 `16×16b`（`SEW=8`）或 `8×32b`（`SEW=16`）精确乘积；最终全功能 `finals_v5` 通用门数（69,685）甚至比 v1 单指令独立单元还少 1,914 门。

---

## Q6：非 `vdot` 指令执行时，新增归约树会不会白白耗电？怎么证明没有破坏既有 `VIMacU` 指令？
**标准答复**：
- **操作数隔离**：`sharedTerms32` 与 `highTerms19` 输入端均按 `outIsVdot` 和 `vsew` 门控清零，普通 `vmul/vmacc/vwmul` 执行时归约树输入恒为 0，消除无效动态翻转功耗。
- **零破坏证明**：① 静态：`check-decode-disjoint.py` 穷举校验 **471 条**表项（110,685 对）0 冲突；② 动态：在 `emu-finals-v5` + `nemu-finals-v5.so` 上跑通 **361 项主家族 + 既有 `vmul/vmacc/vnmsac/vwmul/vwmacc` 交错回归 difftest（61,966 指令 0 失配）** + **110 项 `SEW=16` difftest（24,916 指令 0 失配）** + **16 项陷阱自检**。

---

## Q7：香山乱序核上 `vdRen` 与 `isDependOldVd` 踩过什么坑？
**标准答复**：香山是否读取旧 `vd` 由 `VecDecoder.vdRen` 与 `DecodeUnit.scala` 的 `isDependOldVd` 双处共同决定。`vdot.vv` 置 `vdRen=F` 消除假依赖；而 `vdot.acc / vdot16.acc` 必须同时置 `vdRen=T` 并在 `isDependOldVd` 中注册 `VDOT_ACC_VV || VDOT16_ACC_VV`，否则乱序重命名会静默丢失旧 `vd`。

---

## Q8：如何向更高 SEW、更高 VLEN 扩展？和 `Zvdot4a8i` 草案有没有编码冲突？
**标准答复**：
- **更高 SEW（已硬件实测）**：采用方案 A，`vdot.vv` 严格锁定 `SEW=8`，`vdot16.vv / vdot16.acc.vv` 原生多态支持 `SEW=16`（8×int16→int32），已通过 **110 项 difftest（含 `-32768*-32768`、`vl=0`、`tu/mu`、`vd==vs1`、8 连 RAW）**，NEMU 侧采用 `uint32_t` 累加彻底消除有符号溢出 UB。
- **真 `VLEN` 参数化**：`VIMacU.scala` 中 `nLow = 4 * numVecModule` 与 `vimacs.reverse.map(...)` 全程无硬编码索引，直接支持 `VLEN=128/256/512`（`VLEN=256/512` 仅分别增 1/2 级 CSA）。
- **避让 `Zvdot4a8i`**：全部 5 条指令均避开了 `Zvdot4a8i` 的 `101000/101010/101100` 草案槽位（`vdot2.vv` 已定于 `010101 / 0x15`）；架构上 `Zvdot4a8i` 面向 4 路块乘累加，而 `vdot16.acc` 面向边缘端 batch=1 LLM Decode GEMV 的跨通道长内积归约。
