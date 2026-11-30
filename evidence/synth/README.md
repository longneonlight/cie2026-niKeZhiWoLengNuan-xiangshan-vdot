# evidence/synth — 交付版综合（复用 `VIMac64b`，无 `VDotUnit`）

## 1. 本目录的脚本只针对**交付版**

交付版把 vdot 做成 `VIMacU` 里的复用：乘积读平台已有的 `VIMac64b`，自己只加一棵归约树，
**没有第一版的专用单元**。`VIMacU.scala` 不再例化它，CIRCT 也就不再生成它的 `.sv`。

所以综合的顶层是**整个 FU**，不是某个子单元：

```
read_verilog -sv <libs> VIMacU.sv
synth -top VIMacU -flatten
stat
ltp -noff
```

取两个数：`Number of cells`（generic 门数，**不是**工艺面积）与
`Longest topological path`（`ltp -noff` 排除 FF，是组合逻辑级数，**不是** ns）。

## 2. 用法

```bash
NOOP_HOME=~/xs-env/XiangShan bash evidence/synth/run-synth.sh
```

- `NOOP_HOME` 默认 `$HOME/xs-env/XiangShan`，脚本从 `$NOOP_HOME/build/rtl` 取 `VIMacU.sv` 与子模块。
- 依赖：`yosys` 0.9（Ubuntu 22.04 apt）、`python3`。
- 结果打终端，并写 `synth-vimacu-reuse.txt`；完整 yosys 日志在 `/tmp/vimacu-synth-delivery/vimacu.log`。

脚本替 Yosys 0.9 绕两处（都是 VM 上现成的做法）：

| # | 现象 | 做法 |
|---|---|---|
| a | CIRCT 生成的 `N'(...)` 多位宽转换，Yosys 0.9 当语法错 | `sed -E "s/[0-9]+'\(/\(/g"`；位宽由赋值左侧决定，等价 |
| b | `Mgu.sv` 的 `wire [7:0][15:0]` 多维 net 声明解析不了 | 同目录 `flatten_mgu.py` 拍平成单条向量，只改声明与索引写法，语义不变 |

缺子模块：脚本循环 `yosys hierarchy -check`，抓 `Module ... is not part of the design`
报错，从 `$RTL/<名字>.sv` 补进 lib，最多 8 轮；补不到就报错退出。

两条硬约束，防止再出现"看似有效"的结果：

- 顶层 `VIMacU.sv` 里一旦出现 `VDotUnit` 引用，脚本直接报错退出（那是出货版口径）；
- 拿不到 `Number of cells` / `ltp` 就报错退出，不"沿用已有的网表文件"。

`flatten_mgu.py` 原样取自 VM 的 `~/vdot-reuse/flatten_mgu.py`，未改写。

## 3. 参考结果

| 版本 | cells | ltp -noff |
|---|---|---|
| **交付版**（复用 `VIMac64b`，无 `VDotUnit`） | **67,140** | **58** |
| 出货版（含 `VDotUnit`） | 71,599 | — |

两者差 4,459 门，即交付版不再单建那 8 个乘法器。上表为文档口径的既有测量值，
本目录脚本不重新生成它们；重跑得到的数若与 67,140 / 58 不符，脚本会在输出里打出差值。

## 4. 历史说明：第一版专用单元的综合记录

以下文件是**第一版专用单元**（`VDotUnit`）的测量与对照，属历史证据，**不作为交付版口径**：

- `yosys-summary.txt`、`yosys-recheck-20261102.txt` — 旧单元的 `synth` / `ltp` 原始日志（4,887 门 / ltp 35 一组）
- `nelem-scaling.txt`、`reducer-comparison.txt`、`width-comparison.txt` — 旧单元的参数扫描与结构对照
- `VDotUnit_clean.sv` — 旧单元的 CIRCT 网表；是上面那些日志的输入，删了历史日志无法复核
- `reducers.v`、`mul8s.sv`、`mul16s.sv`、`mul16s_trunc.sv`、`add32.sv`、`width-variants.v` — 单价对照用的手写模块
- `tb_vdot_nelem.cpp` — 旧参数化模型 `vdot-nelem.v` 的 Verilator 激励；该模型已移出本目录，
  此激励现在不能直接编译，只作留档

引用这些数字时必须写明"第一版专用单元"，不得与交付版的 67,140 / 58 混用。

**已移出本目录**的三个文件：`run-synth.sh`（旧）、`run-nelem.sh`、`vdot-nelem.v`。
它们锚在 `build/rtl/VDotUnit.sv`（**第一版专用单元，未交付**）上，而该文件已不再生成——旧脚本会走
`WARN ... 沿用已有 VDotUnit_clean.sv`，拿旧网表算出看似有效的结果。原件按原样备份在
交付包之外的 `_align-20261130/backup-scripts/`，不进交付包。
