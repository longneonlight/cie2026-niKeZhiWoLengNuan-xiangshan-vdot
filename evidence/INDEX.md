# 证据索引（交付版）

> 目的：文档里每一句带数字的话，都能在这里找到落地文件。
>
> **路径约定**：下表路径均相对仓库根目录。
>
> **口径约定（先读这一段，否则数字会串）**：
>
> - **交付版** = 复用 `VIMacU` 里既有的两个 `VIMac64b`，末级加一棵 8 项 32 位归约树。**整核 67,140 门 / 58 级 / 4.00× / 吞吐 1 条/拍、延迟 2 拍**。正文所有结论只用这一套。
> - **预选版（第一版）** = 自建专用点积单元 `VDotUnit`。模块级 4,887 门、整核 71,599 门、旧三口径 11→1 / 5→3（1.67×）/ 17→1。**只作对照，不作结论依据**，全部归档在第 8 节。
> - 交付版相对第一版的净收益：**71,599 → 67,140，省 4,459 门**，58 级不变。

---

## 0. 一句话总览

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| 交付版 = 复用两个 `VIMac64b` + 8 项归约树，没有新增乘法器 | `rtl/final-diff/README.md`、`rtl/final-diff/xiangshan-vdot.diff` | 6 文件 / +146 −8；`VIMacU.scala` 内 `vdotProds`、`vdotTree` 全在输出级组合逻辑，`yunsuan` 子模块零改动 |
| 功能：交付版 116 次执行全过（非 trap 类） | `evidence/reuse/verif/` | 9 定向 + 100 随机 + 4 非法 + 3 vstart |
| 性能：**4.000 / 1.000 = 4.00×** | `evidence/reuse/minsweep.txt` | 5 点扫描 + 三点拟合，两侧 R² = 1.000000 |
| 波形：吞吐 1 条/拍、延迟 2 拍 | `evidence/reuse/wave/*-burst.txt` | 稳态 200/200 拍；入口 `in` 116 拍 vs `out` 114 拍 |
| 结构：**+1,038 门，58 级不变** | `evidence/synth/ltp-noff.txt` | 66,102 → +281 → +757 → 67,140 |

---

## 1. 功能与正确性（交付版 116 次执行）

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| 9 个定向用例全过、difftest 零失配 | `evidence/reuse/verif/vdot-basic-diff.log` | 9 行 `got=/want=` 全 PASS，末行 `RESULT: PASS`；日志尾注明 `exit=143` 是为让出 CPU 给 trace 构建而人工 SIGTERM，用例结果已在此之前全部打印 |
| 100 组随机输入两侧一致 | `evidence/reuse/verif/vdot-random-diff.log` | `fails=0  checksum=1bd2ef2a`、`RESULT: PASS`；被测程序 `evidence/reuse/verif/progs/vdot_random.bin`（同目录有 `.elf`） |
| 4 条非法条件：difftest 红，`--no-diff` **4/4 PASS** | `evidence/reuse/verif/vdot-illegal-diff.log`、`evidence/reuse/verif/vdot-illegal-nodiff.log` | diff 版 ABORT @ `0x800001da`，失配点是 `csrr a5,0x744`（`mnstatus`，香山自定义 CSR），DUT 读 bit3=8、NEMU 读 0——发生在**第 16 条指令、第一个 `vdot` 执行之前**，与数据通路无关 |
| 3 条 `vstart≠0`：difftest 红，`--no-diff` **3/3 PASS** | `evidence/reuse/verif/vdot-vstart-diff.log`、`evidence/reuse/verif/vdot-vstart-nodiff.log` | diff 版 ABORT @ `0x800000a8`：`mtval=0xfa20a1d7`、`mcause=2`、`mepc=0x800000ac`，NEMU 侧四项全 0——即香山的 `vstartIllegal` 规则未被参考模型建模 |
| 四项执行的汇总与时间线 | `evidence/reuse/verif/run_a.console.log`、`evidence/reuse/verif/run_a_nodiff.console.log` | 4 个 `[done]`（basic/random 为 143=人工终止，illegal/vstart 为 1=ABORT）+ `ALL_A_DONE`；`--no-diff` 组以 `DIAG_DONE` 收尾 |
| 跑法可复现 | `evidence/reuse/verif/run_a.sh`、`evidence/reuse/verif/run_a_nodiff.sh` | 每份日志头记录 emu 路径与 sha256、被测程序 sha256、`--diff <ref>` 完整命令行 |
| flash 注入：两侧看到同一份内存 | `evidence/flashv2/summary.txt`、`evidence/flashv2/random-nof.log` | `flash.c:97 load_flash_contents_from_mem ... 16 bytes`，DUT 侧 flash 内容回灌给参考模型（开发期 10-29 的运行） |

> 验收线：**非 trap 类失配 = 0**。两组 difftest 红都定位在参考模型缺建模，不是设计错误。

---

## 2. 性能（4.000 / 1.000 拍每轮 = 4.00×）

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| 五个点的原始周期数 | `evidence/reuse/minsweep.raw.txt` | 12 行 `side=… N=… D=…`；N=800 两侧各跑第二遍：`3354→3354`、`943→943`，逐位相同 |
| 拟合结果：**4.00×** | `evidence/reuse/minsweep.txt` | 拟合 A（N=100/200/400/800）：baseline 4.000、vdot 0.989 → 4.046；拟合 B（N=200/400/800）：**4.000 / 1.000，两侧 R² = 1.000000** → 4.00×。N=100 是唯一不共线的点（100→200 只涨 88 拍，其余区间都是整 100），故正文取拟合 B，A 组作敏感性对照 |
| 空块不能当截距 | 同上 | 空块（N=0）只有 **92~94 拍**，拟合截距却是 **154 / 143**，差的约 60 拍是尾部 `fence` 等向量流水排空 |
| 被测程序与编译方式 | `evidence/reuse/b-progs/wm-base-{0,100,200,400,800}.bin`、`wm-vdot-{…}.bin`（各带 `.elf`） | 同一份最小单块程序用 `-DNBLK=N` 与 `-DUSE_VDOT` 编出 base / vdot 两版；源码 `tests/vdot/wave_min.c` |
| 拟合脚本 | `evidence/reuse/fit.py` | 从 `minsweep.raw.txt` 取点做最小二乘，输出斜率/截距/R² |
| 跑批脚本与时间线 | `evidence/reuse/run_b.sh`、`evidence/reuse/run_b.console.log` | 三轮 `### waveN` 的起止时间戳，可与 `minsweep.raw.txt` 逐行对上 |
| 每次运行的完整输出 | `evidence/reuse/minsweep-logs/*.log` | 每个 (side, N) 一份约 4.6 MB 仿真输出，含 `D=` 打印 |

---

## 3. 波形（吞吐 1 条/拍、延迟 2 拍）

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| 稳态：每拍吃进一条 | `evidence/reuse/wave/wave-vdot-800-burst.txt`、`evidence/reuse/wave/wave-vdot-800.vcd.gz` | 窗口 9000–9200：201 个采样拍里 `io_in_valid` / `io_out_valid` / `outIsVdot` **各高 200 拍**，`out_valid` 是一整段 200 拍 → 吞吐 1 条/拍 |
| 入口：延迟 2 拍 | `evidence/reuse/wave/wave-vdot-start-burst.txt`、`evidence/reuse/wave/wave-vdot-start.vcd.gz` | 窗口 8480–8620：`io_in_valid` 高 **116** 拍、`io_out_valid` 高 **114** 拍，差 2 拍 = `wallaceOut_mid_reg` + `walOut` 两级 |
| 拍窗怎么定出来的 | `evidence/reuse/wave/wave-window-note.txt` | `-C` 扫 pc：8000 还在 boot / 8400 setup / 8800 内核第 ~298 条 / 9200 第 ~697 条 / 10000 已进 `wfi`；内核区间 `0x80000078..0x80000cf4`，objdump 确认 800 个 `0xfa20a1d7` |
| 抓波形的命令与产物 | `evidence/reuse/wave/run_c.sh`、`evidence/reuse/wave/run_c.console.log`、`evidence/reuse/wave/wave-vdot-800.log`、`evidence/reuse/wave/wave-vdot-start.log` | 日志头记录 emu 路径 + sha256、`-b/-e/-C` 参数；原始 VCD 112,647,373 B → gz 11,397,183 B |
| 逐拍统计脚本 | `rtl/wave_burst.py` | 只认 `…exus.Vimac` 作用域，逐拍读 `io_in_valid` / `io_out_valid` / `outIsVdot`；`outIsVdot` 上升沿数与 `out_valid` 连续段一并输出 |

---

## 4. 结构量化（66,102 → 67,140 门，58 级不变）

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| 整核门数与组合深度 | `evidence/synth/ltp-noff.txt` | `ship_notree 66,102` / `reuse_notree 66,383` / **`reuse 67,140`** / `ship 71,599`，`ltp_noff` **全为 58**。即：**+281（widen 分组）+757（归约树）= +1,038**；比第一版净省 **4,459** |
| 整 FU 级对照（含 FF，口径不同） | `evidence/synth/vimacu-compare.txt` | `ship 73,589` vs `reuse 69,040` cells（默认含触发器）。**与 `ltp-noff.txt` 的 71,599 / 67,140 不是同一口径，勿混用** |
| 归约树变体 | `evidence/synth/tree-compare.txt` | A=32 位逐级相加 **543** cells；B=19 位内部累加 **522** cells；C 变体语法错误未跑通。均为**模块级**，只用于选型 |
| 去掉输出 mux 的隔离实验 | `evidence/synth/mux-isolation.txt` | `reuse_nomux cells=66,273`，与 `ltp-noff.txt` 同一行，用来把"分组逻辑"与"归约树"的代价分开 |
| 复跑脚本 | `evidence/synth/run-synth.sh`、`evidence/synth/flatten_mgu.py` | Yosys 0.9：`synth -top VIMacU -flatten; stat; ltp -noff`；`Mgu` 的多维 net 由 `flatten_mgu.py` 先拍平 |
| 早期汇总（含未交付扩展） | `evidence/synth/final-summary.txt` | 末尾"复用版 vs acc+16 版"一节**数值为空**；文件里另有 `vdotacc` / `vdot16` 两条**未交付**扩展的 PASS 记录与旧三口径（11 / 5 / 17），**不作本版结论** |

---

## 5. 编码、译码与补丁

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| RTL 改动 **6 文件 / +146 −8** | `rtl/final-diff/xiangshan-vdot.diff` | 基线 `16ae9ddcd`；`VdotOpcode.scala` 为新增（+40，仅 opcode 判据，无运算逻辑）；`yunsuan` 子模块**零改动** |
| 逐文件 numstat 与含意 | `rtl/final-diff/README.md` | `Parameters.scala +4` / `DecodeUnit.scala +10 −1` / `Instructions.scala +11` / `VecDecoder.scala +7`（`vdRen = F`）/ `VIMacU.scala +74 −7` / `VdotOpcode.scala +40` |
| 译码表互斥 | `scripts/check-decode-disjoint.py` | 抽出全表 `BitPat` 与 `(value, mask)` 表项两两比对，打印 `合计可用模式: N` 与重复项；判定"加一条指令不改变既有的 466 条" |
| 译码 / 异常 testbench | `rtl/decode-tb/tb_decode_unit.cpp`、`rtl/decode-tb/tb_vec_exception.cpp`、`rtl/decode-tb/build.sh`、`rtl/decode-tb/patch_vec_exception.py`、`rtl/decode-tb/README.md` | 单独验 `vdot` 表项落位，以及 `vm=0` / `vsew` / `vlmul` 三种非法判定的触发点 |
| 机器码与写法 | `rtl/final-diff/xiangshan-vdot.diff`（`BitPat`） | `0xFA20A1D7` = `vdot.vv v3, v2, v1`（标准 `.vv` 顺序：`vd, vs2, vs1`；`funct6=111110`、`vm=1`、`funct3=010`、`opcode=1010111`） |
| 参考模型补丁 | `nemu/vdot.patch`、`nemu/difftest-flash-v2.patch` | `vdot.patch` 3 文件 +37（`vcompute.h` / `decode.h` / `isa-all-instr.h`）；flash 注入 2 文件 +34 |

---

## 6. 官方依据（题面 / 规范原文）

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| 题面语义：8 个元素、写 `vd[31:0]`、其余清零 | `evidence/official/official-vdot-semantics.png`、`evidence/official/README.md` | 赛题页面配图原图；抓取日期 2026-10-31、原始 URL、SHA-256 均记在 README |
| RVV 0.7.1 的 `vdot.vv` 与本题不同 | `evidence/official/rvv-0.7.1-vdot.adoc` | 0.7.1 原文摘录：其 `vdot` 是**逐元素 EDIV 子元素归约**，本题是"整寄存器 8 元素 → 标量" |

---

## 7. 阶段一（环境与 `vadd.vv`）

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| hello 双端跑通、输出一致 | `evidence/stage1/hello-nemu.log`、`evidence/stage1/hello-rtl.log` | 同一镜像在 NEMU 与 RTL 各输出一次 |
| `vadd.vv` 双端比对 | `evidence/stage1/vadd-nemu.log`、`evidence/stage1/vadd-rtl.log` | 结果与 `tests/hello/vadd.c` 的期望一致 |
| 字节间不互相进位 | `evidence/stage1/vadd-lane-isolation.log` | 源码 `tests/hello/vadd_lane_isolation.c`；构造"某 lane 溢出、相邻 lane 非零"的输入 |
| 逐拍信号 | `evidence/stage1/vadd-wave-cycle.txt` | `vadd` 在 t=8568 进、t=8569 出（FU 内 1 拍） |
| 环境与构建过程 | `evidence/stage1/environment.txt`、`evidence/stage1/stage1-deploy-20261031-103742.log`、`evidence/stage1/rtl-elaboration.log`、`evidence/stage1/rtl-elaboration-vdot.log`、`evidence/stage1/rtl-scale-clean-build.log` | 工具链版本、elaborate 与整核构建 |
| difftest 调试过程 | `evidence/stage1/difftest-debug-raw.log`、`evidence/stage1/difftest-fixed.log` | 从失配到修好的原始记录 |

---

## 8. 预选期证据（保留，只作对照）

> 本节全部属于**第一版专用单元 `VDotUnit`** 或交付前的探索。数字与交付版不是同一口径，**不得与 67,140 / 58 / 4.00× 混用**。

| 结论 | 证据文件 | 关键内容 |
|---|---|---|
| 专用单元模块级 **4,887 门 / ltp 35** | `evidence/synth/yosys-summary.txt`、`evidence/synth/yosys-recheck-20261102.txt`、`evidence/synth/mul-width.txt` | 单元级 `synth` + `ltp`，不是整核 |
| 专用单元源码与构成 | `evidence/synth/VDotUnit_clean.sv`、`evidence/synth/mul8s.sv`、`evidence/synth/mul16s.sv`、`evidence/synth/mul16s_trunc.sv`、`evidence/synth/add32.sv`、`evidence/synth/reducers.v`、`evidence/synth/reducer-comparison.txt` | 8 乘 + 7 加的结构、归约结构 A/B/C 对比 |
| 参数化研究（`NELEM` / `VLEN`） | `evidence/synth/nelem-scaling.txt`、`evidence/synth/width-comparison.txt`、`evidence/synth/width-variants.v`、`evidence/synth/tb_vdot_nelem.cpp` | 8→16 元素 4,887→9,894 门；VLEN 128→256 逻辑不变。**只说明扩展性，不是交付结构** |
| 旧三口径（**已作废**） | `evidence/final8/perf.log`、`evidence/a8/perf.log` | `[A] 11→1`、`[B] 5→3（1.67×）`、`[C] 17→1`；被 `csrr mcycle` 无定序污染，正文不再引用 |
| 旧回归（专用单元版构建） | `evidence/final8/00-summary.txt`、`evidence/final8/basic-diff.log`、`evidence/final8/illegal.log`、`evidence/final8/vstart.log`、`evidence/final8/random-{rtl,diff,nemu}.log`、`evidence/final8/hasvdot-off.log`、`evidence/final8/hasvdot-off.build-info.txt`、`evidence/final8/hasvdot-on-contrast.log`、`evidence/final8/trap-diff-control.txt`、`evidence/regress/00-summary.txt`、`evidence/regress/basic-diff.log`、`evidence/regress/illegal.log`、`evidence/regress/vstart.log` | 11-01 / 11-08 两轮 PASS；`trap-diff-control.txt` 的 `ecall` / 全零指令对照至今仍可用于解释"trap 时 difftest 不同步" |
| 旧波形窗口 | `evidence/wave/vdot-8318-window.vcd.gz`、`evidence/wave/vdot-fu-timing.txt`、`evidence/wave/vdot-smoke-uart.log` | t=8318 进 / 8320 出仍成立；但该表里 **8317 / 8319 两行是解析器 signal id 串位导致的误读，已作废** |
| 阶段一旧波形 | `evidence/wave/vadd-8568-window.vcd.gz` | 与 `evidence/stage1/vadd-wave-cycle.txt` 对应，仍可用 |
| GEMV 内核级性能研究 | `evidence/a8/gemv-kernel.md`、`evidence/a8/gemv-fairness-2026-11-01.md`、`evidence/a8/gemv-scheduling-2026-11-01.md`、`evidence/a8/baseline-candidates.txt`、`evidence/a8/a8-raw.log` | 内核级 1.16× 等数字属应用侧研究，不是本条指令的口径 |
| 根目录的旧综合摘要 | `evidence/yosys-summary.txt` | 4,976 门的早期数（与 `evidence/synth/yosys-summary.txt` 的 4,887 不同源），两版均已作废 |
| NEMU 首次跑通记录 | `evidence/stage3/nemu-vdot.log` | 开发期记录，其中 `decode.h` 的 `funct6=110000` 是**早期试错编码**，交付编码是 `111110` |
