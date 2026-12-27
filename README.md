# 面向边缘 AI 大语言模型推理的 RISC-V 自定义 `vdot` 指令设计与微架构优化（香山昆明湖 V2）

**2026 CIE 全国 RISC-V 高水平创新及应用大赛 · CIE-香山社区-RISC-V 应用创新赛道 · 总决赛定稿（`finals-v8.6-final`）**  
**参赛团队**：你可知我冷暖（陈炯、周振杨，武汉大学）

在国产开源高性能处理器“香山”昆明湖 V2（完整 `DefaultConfig`，含 4 切片 L3 缓存）上，**不新增一颗硬件乘法器、0 新增触发器（`perfVec` 裁剪综合口径下 `1,836` `DFF_X1` + `4` `DFFR` 保持不变）、0 新增流水级**，复用既有 `VIMacU` 双 64×64 Booth 乘法阵列，结合 **共享主 32 位 3:2 CSA 树 + 偏置式（Baugh-Wooley 风格）19 位无符号高半区 CSA + 操作数隔离 + `vdFull(63,0)` 寄存器直出 S2 旁路优化**，在 **通用逻辑深度保持 58 级（+0 级）** 的前提下，将 45nm 单 `VIMacU` 面积增量压缩至 **`+4.62%`**（`81,328 → 85,083 µm²`）、OpenSTA 标准 SDC S2 关键路径从 `3.034 ns` 直降至 **`2.286 ns`（-24.7%，关键路径重回原版 `res_data[63]`）**、ABC `stime` 延迟增量压至 **`+3.44%`**（估算 Fmax `-3.3%`）。100% 合规实现赛题标准 **`vdot.vv`**（`0xFA20A1D7`）及方案 A 5 指令家族（`SEW=8/16`），完成 **Z3 `QF_BV` 12/12 算术数据通路模型形式化等价证明（0 反例）**、完整 `DefaultConfig` 锁步 NEMU difftest（`88,199` 指令 0 失配，`480` 断言）+ **105 万次 Verilator 单元随机** + GNU `binutils 2.42` 原生汇编/反汇编，并在完整 `DefaultConfig` 上实测 **GEMV 4KB 热 L1D → 128KB 冷权重访存拐点（同 4 行 `2.12× → 2.66×`，`5.91 MAC/拍`）**、发射带宽诊断微基准与 **真实 5 层 W8A8 `stories260K` Transformer 推理（真 FP32 RMSNorm+RoPE+Causal Softmax+SwiGLU，生成 `" Once upon"`，最终步 512 维 logits 与 RVV 逐比特一致，两词与 Python Q8 参考一致，同 4 行 `1.77×` / 8 行 `2.02×`）**。

---

## 一、怎么读本仓库（推荐阅读顺序）

本仓库为 **总决赛最终定稿（`finals-v8.6-final`）** 的精简完整交付仓，顶层目录直达全部答辩材料、技术文档、硬件补丁、基准代码与实测证据。

### 1. 评委 3 分钟速览（推荐入口）
1. **14 页总决赛答辩 PPT（设计思路与全栈成果，含 5 张 300-DPI 图表）**：  
   [`deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf`](deck/CIE2026-vdot-你可知我冷暖-总决赛答辩.pdf)（源文件同目录 `.pptx`）
2. **总决赛核心技术报告（微架构、45nm PPA、验证与边缘 LLM 实测）**：  
   [`docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf`](docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf)（同目录 `.md`）

### 2. 对照官方 100 分评审表逐阶段审阅
| 评审阶段 | 推荐文档 | 核心内容 |
|---|---|---|
| **阶段一**（15 分） | [`docs/01-阶段一-向量加法执行过程.pdf`](docs/01-阶段一-向量加法执行过程.pdf)（同目录 `.md`） | 香山环境部署、`vadd.vv` 端到端流水线拆解、lane 隔离实验与逐拍波形 |
| **阶段二**（20 分） | [`docs/02-阶段二-设计与实现.pdf`](docs/02-阶段二-设计与实现.pdf)（同目录 `.md`） | 赛题 `vdot.vv` 语义、471 条译码互斥证明、零乘法器复用微架构与基础测试 |
| **阶段三**（25 分） | [`docs/03-阶段三-协同仿真与性能.pdf`](docs/03-阶段三-协同仿真与性能.pdf)（同目录 `.md`） | NEMU 扩展、`difftest_load_flash_v2`、乱序 `mcycle` 校准、L1 4.00× 峰值与 800 连发波形 |
| **总决赛深化**（可行/探索/创新 40 分） | [`docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf`](docs/04-总决赛完善技术报告-架构PPA验证与边缘LLM实测.pdf) | `finals_v8` 极简面积与 `vdFull(63,0)` 时序旁路、OpenSTA 无 Tcl/netlist Error 4 点分析（2.0ns WNS −0.46ns，仅供相对评估）、Z3 算术模型形式化证明、Verilator v8 单元随机与翻转率、GNU `binutils 2.42` 工具链、冷热 GEMV 访存曲线与真实 5 层 `stories260K` 推理闭环 |

### 3. 按关注点直达代码与实测证据
- **看 RTL / NEMU / Binutils 硬件与工具链改动**：[`patches/xiangshan-vdot-finals-v8.diff`](patches/xiangshan-vdot-finals-v8.diff)、[`patches/VdotOpcode.scala`](patches/VdotOpcode.scala)、[`patches/yunsuan-vdfull.diff`](patches/yunsuan-vdfull.diff)（仅 +4 行引出 `walOut`）、[`patches/nemu-vdot-finals-v6.diff`](patches/nemu-vdot-finals-v6.diff)、[`patches/binutils-2.42-vdot.diff`](patches/binutils-2.42-vdot.diff)
- **看通用内联宏、测试、翻转率测试台与边缘 LLM 基准源码**：[`code/include/vdot_intrinsics.h`](code/include/vdot_intrinsics.h)、[`code/tests/`](code/tests/)、[`code/bench/`](code/bench/)
- **看原始验证、45nm PPA、翻转率与反汇编证据**：[`evidence/`](evidence/)（含 `ppa5_3pt.json`、`ppa5_final_*.txt`、`v8_opensta_summary.txt`、`v8_formal_equiv.log`、`v8_verilator_unit.log`、`v8_*.summary.txt`、`objdump_vdot_demo.txt`）与 5 张 300-DPI 图表 [`charts/`](charts/)

---

## 二、核心实测结论一览（`finals-v8.6-final`）

| 维度 | 核心指标 | 实测结果（完整 `DefaultConfig` 含 4 切片 L3 `emu-finals-v8` / `v7`） |
|---|---|---|
| **指令与编码** | 赛题标准 + 方案 A 4 条扩展 + GNU 工具链 | `vdot.vv` (`0xFA20A1D7`, 严格 `SEW=8`) + `vdot.acc` / `vdot16` (`SEW=8/16`) / `vdot16.acc` (`SEW=8/16`) / `vdot2` (`0x15`)；自定义归约语义（忽略 `vl`/`vta`/`vma`，高位清零）；**471 条译码表项（110,685 对）0 冲突且 `funct6+funct3` 与 `Zvdot4a8i` 草案 0 重叠**（注：与厂商扩展 `xtheadvector` 互斥，`evidence/decode-disjoint-v8.txt`）；标准 `git diff -p1` GNU `binutils 2.42` 原生汇编/反汇编补丁 |
| **OpenSTA 时序突破 & 45nm PPA** | Nangate 45nm 同口径（`perfVec` 裁剪 `1,840` seq，0 新增 DFF，ABC + OpenSTA 2.0.17 2.0ns SDC，非后端 sign-off） | **Baseline**：`81,328 µm²` / `58` 级 / ABC `1.517 ns` / OpenSTA `2.157 ns` (`res[63]`)<br>**Contest-Min (19-bit)**：`82,518 µm²` (`+1.46%`) / `58` 级 / ABC `1.644 ns` / OpenSTA `2.875 ns`<br>**`finals_v7`（旧 `io.vd`）**：`86,365 µm²` (`+6.19%`) / `58` 级 / ABC `1.689 ns` (`+11.36%`) / OpenSTA `3.034 ns` (`res[31]`)<br>**`finals_v8`（`vdFull` 直出）**：**`85,083 µm²`（`+4.62%` FU，0 新增 DFF）/ `58` 级 / ABC `1.569 ns`（仅 `+3.44%`，Fmax `-3.3%`）/ OpenSTA `2.286 ns`（`-24.7%`，关键路径重回原版 `res[63]`）**<br>`VLEN=256` 实验性综合（`patches/vlen256-experimental.diff`，含 `Vsetu.scala` 4-bit 修复，**仅综合未仿真**）：`129,994 → 139,819 µm²` (`+7.56%` FU，0 新增 DFF，`60` 级，`1.704 ns` `+9.34%`) |
| **操作数隔离翻转率** | Verilator RTL `vdot` 内部 82 线（1,917 bit，`VIMacU-finals-v8.sv`，全负载 `OUT_DIFF=0`） | 仅统计 `vdot` 归约树内部翻转（非整单元功耗）：100% 非 `vdot` RVV 下 **100.00% 消除**（`41.07% → 0.00%`）；8 元素 `vdot.acc` 高半区 19b 树 **100.00% 消除**（整体 `-24.38%`）；10% `vdot16.acc` + 90% RVV 混合流量净降 **78.82%**（`evidence/v8_verilator_unit.log`） |
| **形式化 + 全核验证** | Z3 形式化证明 + `DefaultConfig` 锁步 difftest + 105 万随机 | **Z3 `QF_BV` 算术数据通路模型形式化证明**（给定 8×int16 乘积值域）：12/12 定理 `UNSAT`（0 反例）+ 2/2 故障注入 `SAT`（`evidence/v8_formal_equiv.log`）<br>**完整 `DefaultConfig` `emu-finals-v8` 锁步 NEMU difftest**：`88,199` 提交指令 0 失配（`370` 主家族 + `110` `SEW=16` = `480` 断言）+ **16 项 RTL 陷阱自检** + **1,050,000 次 `VIMacU-finals-v8` Verilator 单元随机 0 失配** |
| **发射带宽与冷热 GEMV 拐点** | `DefaultConfig` `emu-finals-v8` 实测（`v8_issue_bw` + `v8_gemv_memwall`） | **发射带宽诊断（128−64 边际斜率）**：纯 `vdot16.acc` `0.95`、纯 `vle8` `1.02`、交替 **`1.94–2.09` cyc/对（≈1.0 向量指令/拍）**，支持后端向量发射为主导瓶颈的判断；<br>**GEMV 4KB 热 L1D → 128KB 冷权重**：同 4 行 **`2.12× → 2.43× → 2.62× → 2.65× → 2.66×`（`5.91 MAC/拍`）**，64/96/128KB 冷点下 4 行反超 8 行（与预取器/MSHR 资源争用假说一致，待计数器消融） |
| **真实 5 层 `stories260K` Transformer** | `karpathy/llama2.c` 真实权重（5 层、`D=64`、`FFN=172→176`、`8Q/4KV`、`512` 词表，真 FP32 RMSNorm/RoPE/Softmax/SwiGLU） | 完整 `DefaultConfig` `emu-finals-v8` 实测 2 步生成 **`" Once upon"`**（`toks=403,407`，**最终步 512 维 FP32 logits 与同代码 RVV 逐比特一致（源码输出 `GOLDEN_TOKENS_OK` / `FINAL_LOGITS_BIT_EXACT_OK`），两词与 Python Q8 参考一致**）：4 行强 RVV `562,401` cyc → **同 4 行 `vdot16.acc` `317,060` cyc（`1.77×`，指令 `-10.5%`）** → **8 行 `vdot16.acc` `278,279` cyc（`2.02×`，指令 `-15.2%`）**（`evidence/v8_stories260k.summary.txt`）；另有 W8A8 整数代理微层（11,776 MACs）严格同 4 行 `1.86×`（`11,326 → 6,084` cyc） |

---

## 三、仓库目录导航

```plain
deck/                   14 页总决赛答辩 PPT（.pptx + .pdf）与图表/PPT 生成脚本
docs/                   01/02/03 三阶段报告与 04 总决赛技术报告（.md + .pdf）
patches/                洁净补丁：xiangshan-vdot-finals-v8.diff、VdotOpcode.scala、yunsuan-vdfull.diff、nemu-vdot-finals-v6.diff、binutils-2.42-vdot.diff、vlen256-experimental.diff
code/                   通用内联宏、Z3 形式化证明脚本、全部测试与 L1/L2/L3（含真实 stories260K、memwall、issue_bw）基准、Verilator v8 单元测试台、45nm ABC/OpenSTA 脚本与归档顶层
scripts/                静态译码互斥穷举校验脚本 check-decode-disjoint.py（471 条 110,685 对 0 冲突）
charts/                 5 张 300-DPI 论文级配图（架构图、L2/L3 加速比、Roofline、流水线波形、45nm PPA）
evidence/               45nm ABC + OpenSTA（无 Tcl/netlist Error，2.0ns WNS −0.46ns）4 点结果、Z3 证明日志、v8 Verilator 单元测试日志、译码互斥日志、binutils 反汇编及全部 v7/v8 实测摘要
```

---

## 四、复现方法

环境：Ubuntu 22.04，Verilator 5.x，JDK 17，Yosys 0.9（含 `yosys-abc`），OpenSTA 2.0.17，Z3 4.8+，RISC-V 交叉工具链（`riscv64-linux-gnu-gcc`）。

```bash
# 0. 先设置环境变量（非交互 shell 下必须显式导出）
export NOOP_HOME="$HOME/xs-env/XiangShan"
export NANGATE_LIB="$HOME/vdot-finals/pdk/NangateOpenCellLibrary_typical.lib"  # 开源 Nangate45 / FreePDK45 典型角库
export PPA_OUT="/tmp/vdot_ppa_out"

# 1. 在 XiangShan (base 16ae9ddcd) 上应用 patches/xiangshan-vdot-finals-v8.diff 与 patches/yunsuan-vdfull.diff，
#    并复制新增文件：cp patches/VdotOpcode.scala "$NOOP_HOME/src/main/scala/xiangshan/backend/fu/wrapper/VdotOpcode.scala"；
#    在 NEMU 上应用 patches/nemu-vdot-finals-v6.diff；
#    在 GNU binutils 2.42 上应用 patches/binutils-2.42-vdot.diff

# 2. 静态译码互斥验证（471 条表项 110,685 对 0 冲突 + Zvdot4a v0.7 草案 OP-V=0x57 (funct6, funct3) 交叉检查）
python3 scripts/check-decode-disjoint.py --xs "$NOOP_HOME"

# 3. Nangate 45nm PPA + ABC stime 综合（单 VIMacU 执行单元级，使用已归档的 perfVec 裁剪顶层）
#    以下 4 个归档 top 均为 1,836 DFF_X1 + 4 DFFR (1,840 seq)，可直接复现文中同口径 VLEN=128 四点 PPA 数值
#    （旧 finals_v6 含 perfVec 仅作历史对照，不在此四点复现范围）：
#    - Baseline   : code/synth/rtl_tops/VIMacU-baseline.sv    (sha256: a4b342d8..., 81,328.17 µm²)
#    - Contest-Min: code/synth/rtl_tops/VIMacU-contest-min.sv (sha256: de03ad98..., 82,517.99 µm²)
#    - finals_v7  : code/synth/rtl_tops/VIMacU-finals-v7.sv   (sha256: 81615dab..., 86,364.61 µm², 历史对照)
#    - finals_v8  : code/synth/rtl_tops/VIMacU-finals-v8.sv   (85,082.76 µm², +4.62%, ABC 1.569 ns)
#    注：完整带 perfVec 调试计数器的 $NOOP_HOME/build/rtl/VIMacU.sv 额外含 1,154 bit 调试寄存器 (2,990 DFF_X1)
bash code/synth/run_ppa5_buffered.sh baseline    code/synth/rtl_tops/VIMacU-baseline.sv    "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh contest_min code/synth/rtl_tops/VIMacU-contest-min.sv "$NOOP_HOME/build/rtl"
bash code/synth/run_ppa5_buffered.sh finals_v8   code/synth/rtl_tops/VIMacU-finals-v8.sv   "$NOOP_HOME/build/rtl"
# 3b. OpenSTA 2.0.17 全端口 2.0ns SDC 时序分析（无 Tcl/netlist Error 门控；注：2.0ns 约束未收敛，v8 WNS -0.46ns/TNS -539.41ns，仅供综合后相对评估）
bash code/synth/run_opensta_3pt.sh finals_v8 code/synth/rtl_tops/VIMacU-finals-v8.sv "$NOOP_HOME/build/rtl"

# 4. 运行 Z3 算术模型形式化证明 / 编译全部测试与基准 / 复跑 v8 Verilator 105 万随机与翻转率
python3 code/formal/prove_vdot_z3.py
# (可选) 生成真实 stories260K W8A8 权重头文件（上游 https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K
#        stories260K.bin SHA256: b0a507e7ad0f626624f17112325e66691f9076d622e1d3274d103d00299f2696；tok512.bin SHA256: 037cb335abb25d1fa9e8ecae30ed2a3a8ace9302862ebcdc05d51a6bbb10c312）
python3 code/bench/gen_stories260k_q8.py --bin stories260K.bin --tok tok512.bin --out /tmp/stories260k_q8.h
bash code/bench/build_all.sh /tmp/vdot_bins
bash code/bench/run_verilator_unit.sh "$NOOP_HOME/build/rtl"
```

---

## 五、口径、版本映射与边界说明

1. **版本同源映射**：
   - `VLEN=128` 最终定稿 RTL：`patches/xiangshan-vdot-finals-v8.diff` + `patches/VdotOpcode.scala` + `patches/yunsuan-vdfull.diff`（在 `v7` 基础上仅 1 行 `lowRawE8` 改直连 `_.io.vdFull(63, 0)`；`emu-finals-v8`、`ppa5_final_finals_v8.txt`、`v8_opensta_summary.txt`、`v8_verilator_unit.log` 及 `v8_*.summary.txt` 均源于此版（注：`v8_sew16_diff`、`v8_traps` 与 `v8_stories260k` 摘要保留构建期旧横幅/旧 `BIT_EXACT_OK` 标签文本，功能断言与数值与最终源码完全一致）；`v7` 产物保留作历史演进对照；Binutils/NEMU 补丁面向赛题本地定制，非上游合入 PR）。
   - NEMU 参考模型：`patches/nemu-vdot-finals-v6.diff`（对应仿真所用 `nemu-finals-v5.so`，`v5→v7` 期间 ISA 语义零变更，两者源码完全一致；当前仅实现 `VLEN=128` 语义）。
   - `VLEN=256` 实验性综合：`patches/vlen256-experimental.diff`（仅在 `finals_v7` 基础上泛化 `VIMacU.scala` 输入分组与 `ByteMaskTailGen.scala`，**仅完成 Chisel 生成与 Nangate 45nm 综合，未进行全核仿真**）。
2. **PPA 口径与 `perfVec` 裁剪 top 归档**：综合顶层为 `-top VIMacU -flatten`（开源 `NangateOpenCellLibrary_typical.lib`，`buffer; upsize; dnsize; topo; stime`，无 SDC、`WireLoad = "none"`，属综合后逻辑延迟估算而非后端 sign-off）。`VLEN=128` 四点（Baseline / Contest-Min / `finals_v7` / `finals_v8`）所用剔除 `perfVec` 调试计数器的顶层已全部归档在 `code/synth/rtl_tops/`（均严格 `1,836` `DFF_X1` + `4` `DFFR` = `1,840` 时序单元，0 新增 DFF），按第 4 节命令可直接复现；完整带 `perfVec` 的 `build/rtl/VIMacU.sv` 额外包含 `1,154` bit 调试计数寄存器（`2,990` `DFF_X1`，`+5,218.4 µm²`）。`finals_v8` 逻辑深度 `ltp -noff` 保持 58 级，ABC 映射延迟压至 `1.569 ns`（仅 `+3.44%`，Fmax `659.2 → 637.3 MHz` `-3.3%`），OpenSTA 2.0.17（无 Tcl/netlist Error；2.0ns 未收敛，WNS −0.46ns / TNS −539.41ns，仅供相对评估）S2 延迟从 `v7` 的 `3.034 ns` 降至 `2.286 ns`（`-24.7%`，相对基线 `2.157 ns` 仍 `+5.97%`，非后端 sign-off）。
3. **Trap 路径与验证口径**：香山 difftest 在异常陷入（trap）时与 NEMU 对 `mcause/mepc/mtval` 存在已知同步机制差异，因此 16 项非法/`vstart` 陷阱用例在纯净 RTL 环境下通过自检 `mcause=2` 验证；普通路径通过 **2 套核内程序逐指令 lock-step NEMU difftest（`88,199` 条提交指令 0 失配，含 `480` 项自检断言）** 与 **1,050,000 次 Verilator RTL 随机等价性验证（0 失配）** 双重闭环。
4. **性能基准边界**：L2、L3(8KB) 与整数代理微层为 L1 热 Cache 下的计算侧加速上限；`bench_gemv_memwall` 进一步补充了 64KB–128KB 跨 L1D 冷权重测试（`DefaultConfig` 1MB L2 + 4 切片 L3），`stories260K` 为真实预训练小模型整网验证（非板端生产级 1B+ 大模型部署）。
5. **编译期双开关隔离**：`Parameters.scala` 中 `hasVdot` 与 `hasVdotExt` 可独立关断；关闭时译码表自动过滤对应表项落回非法指令，硬件侧不例化任何归约逻辑。
