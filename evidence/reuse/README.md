# 交付版 RTL（仅 vdot）证据重跑 — `out/new-rtl/`

本轮在**交付版 RTL（vdot-only 构建）**上重跑功能与性能证据。只读旧文件、只写本目录。

## 0. 结论速览

| 组 | 项 | 结果 | 判据 |
|---|---|---|---|
| A | vdot-basic   | **PASS** | `RESULT: PASS`，9/9 用例 PASS，0 mismatch |
| A | vdot-random  | **PASS** | `RESULT: PASS`，`fails=0 checksum=1bd2ef2a`，0 mismatch |
| A | vdot-illegal | **difftest ABORT**（非 RTL 错；`--no-diff` 自检 4/4 PASS） | 见 2.3 |
| A | vdot-vstart  | **difftest ABORT**（非 RTL 错；`--no-diff` 自检 3/3 PASS） | 见 2.3 |
| B | 斜率 baseline | **4.000 拍/轮**（截距 154.000，R²=1.000000） | N=100/200/400/800 最小二乘 |
| B | 斜率 vdot     | **0.989 拍/轮**（截距 150.304，R²=0.999750） | 同上 |
| B | 加速比        | **4.046×** | 4.000 / 0.989 |
| C | 波形 | **已产出**（trace 构建 20:07:30 落地后补抓） | `Vimac.outIsVdot` 稳态窗口 100% 为高，见第 4 节 |

A 组 4 个程序：2 个在 difftest 下干净通过；另 2 个（illegal / vstart）的失配**全部属于 trap/CSR 类**，
即 NEMU 参考模型没有建模香山自有的 `mnstatus`(0x744) 与 `vstartIllegal` 规则，
不是 vdot 数据通路算错——同工程的旧结论也以"非 trap 类失配=0"为验收线（见 `out/final-summary.txt`）。

---

## 1. 本轮实际用的输入（重要：emu 路径被并发进程改动过）

### 1.1 交付版 emu：用的是它的逐位副本

- 任务给的路径 `/tmp/xs-vdotonly/build/emu`（113,433,744 B，2026-11-30 18:12）在 18:48:54 **被另一个进程删除重建**了：
  `/tmp/build_trace_when_free.sh` 会等"没有 emu 进程在跑"后执行 `rm -rf build/emu-compile build/emu` 并做 `EMU_TRACE=1 make emu -j8`（trace 重建）。它于 18:48:54 触发。
- 该脚本重建前留了一份完整副本，本轮全部功能/性能的 vdot 侧都用它：

| 项 | 值 |
|---|---|
| 路径 | `/tmp/vdotonly-emu-notrace` |
| 大小 | 113,433,744 B（与任务给的字节数一致） |
| sha256 | `af3f2011b1149c4f3fd2ba305271f259d74636a3398a33ca80e4bf200e5243c2` |
| BuildID | `36fee18ca9eecd499d83a1b462100641150f8bb8`（与 18:12 那个 `build/emu` **逐位相同**） |
| 自报编译时间 | `compiled at Nov 30 2026, 17:49:39` |

结论：证据等价于"跑在交付版 emu 上"。仅路径名不同，已在每个日志表头记录。

### 1.2 其余输入

| 用途 | 路径 | 校验 |
|---|---|---|
| baseline（出货版）emu | `~/xs-env/XiangShan/build/emu.shipped` | sha256 `ba72a7156602cc942d7c3dd640d85c0132d89b30c72c1158202034c74e8d654e`，113,474,752 B，2026-11-21 01:30 |
| NEMU difftest 参考模型 | `~/xs-env/NEMU/build/riscv64-nemu-interpreter-so` | ELF 64-bit shared object，1,458,880 B，BuildID `8a8de871dccdf182176be272f18f01ca93f70516`（`file` 已确认是 ELF .so，加载成功） |
| flash 存根 | `~/cie2026-vdot-repo/tests/flash/stub.bin` | 12 B |
| basic / illegal / vstart 程序 | `~/cie2026-vdot-repo/tests/hello/vdot_{basic,illegal,vstart}.bin` | repo 现成（11-08 那批），未改动 |
| random 程序 | `progs/vdot_random.bin`（本轮新编） | 源 `tests/vdot/vdot_random_tests.c`，2384 B |

**关于 random**：任务里提到的 `/tmp/vdot-only/*.bin`（11-30 04:05 那批）**目录已不存在**，所以按任务的备选方案用 `tests/vdot/vdot_random_tests.c` 现场编译，产物放在本目录，未写入 repo。

---

## 2. A 组：功能（全部带 `--diff`）

### 2.1 判据（按任务定义）

> 日志里有 `RESULT: PASS` 或全部 `[PASS]`，且无 `different at pc`。

### 2.2 逐条结果

| 程序 | 日志 | 结果 | RESULT | 用例 | `different at pc` | 退出码 |
|---|---|---|---|---|---|---|
| basic   | `vdot-basic-diff.log`   | **PASS** | `RESULT: PASS` | 9/9 PASS | 0 | 143（见 2.5） |
| random  | `vdot-random-diff.log`  | **PASS** | `RESULT: PASS` | `fails=0 checksum=1bd2ef2a`（100 组） | 0 | 143（见 2.5） |
| illegal | `vdot-illegal-diff.log` | **FAIL(difftest)** | 无 | — | 1 | 1 |
| vstart  | `vdot-vstart-diff.log`  | **FAIL(difftest)** | 无 | — | 4 | 1 |

统一命令（每个程序一个日志，未覆盖任何旧日志）：

```bash
/tmp/vdotonly-emu-notrace -i <prog>.bin -F ~/cie2026-vdot-repo/tests/flash/stub.bin \
  --diff ~/xs-env/NEMU/build/riscv64-nemu-interpreter-so -C 300000
```

### 2.3 illegal / vstart 的失配定性：trap/CSR 类，不是数据通路错

这两例的测试意图本身就是"**该 trap 的要 trap**"，而 NEMU 参考模型不建模香山那两条自有规则。
两条失配都能精确定位到**非 vdot 数据通路**的 CSR 语义：

**vdot-illegal** — 失配发生在 pc `0x800001da`，也就是**第一条 vdot 之前的 mnstatus 预处理**：

```
800001d2: li   t5,1536
800001d6: csrs mstatus,t5
800001da: csrr a5,0x744      <-- 失配点：0x744 = mnstatus（香山自定义 CSR）
800001de: ori  a5,a5,8       # 置 NMIE(bit3)
800001e2: csrw 0x744,a5
```
`a5 different ... right(NEMU)=0, wrong(DUT)=8` —— 即 DUT 的 `mnstatus` 读出 bit3，
NEMU 读 0。测试源码注释也写明这条路径是为绕开"NEMU 在 NMIE=0 时把任何 trap 当 double trap 直接中止"。
本次失配在**第 16 条指令、第一个 vdot 尚未执行**处就发生。

**vdot-vstart** — 失配点是 `0x800000a8` 之后的 vdot 指令：

```
800000a8: csrw vstart,a1
800000ac: fa20a1d7          <-- vdot.vv
```
DUT 在 `0x800000ac` 上按香山既有规则（`VecExceptionGen.scala:275  vstartIllegal = isVArith && vstart =/= 0`）报 illegal：

```
 mstatus different ... mepc   different (DUT 0x800000ac)
 mtval    different ... (DUT 0x00000000fa20a1d7)   <-- 正是 vdot 的编码
 mcause   different ... (DUT 2 = illegal)
```
NEMU 四项全 0（不 trap）。`mtval` 直接等于 vdot 指令编码，说明这就是**该 vdot 的 trap**，
NEMU 按 spec（vstart≠0 合法）不报——与测试源码里记录的"香山 house rule"完全对上。

### 2.4 补充证据：`--no-diff` 自检（把"RTL 错"与"参考模型缺建模"分开）

同一批程序去掉 difftest 各跑一遍（`-C 60000`）：

| 日志 | 结果 | 明细 |
|---|---|---|
| `vdot-illegal-nodiff.log` | **`RESULT: PASS`** | 4/4：`e8/m1/vm=1` 正常；`vm=0`、`vsew=e16`、`vlmul=m2` 各 `trapped=1 cause=2` ✔ |
| `vdot-vstart-nodiff.log`  | **`RESULT: PASS`** | 3/3：`vstart=0` 正常算出 `0xcc`；`vstart=4`、`vstart=16` 各 `trapped=1 cause=2` ✔ |

即：**DUT 行为符合测试预期**，difftest 之所以红，是参考模型不建模这两条 trap 语义。
按任务的字面判据它们仍记作 FAIL(difftest)，但原因已在上面钉死。

### 2.5 关于 `-C 300000` 与一条人工终止

`-C 300000` 在 difftest 下约 **100 cyc/s**，单程序约 50 分钟；而 basic/random 在 **1~2 万拍**内就把所有用例打印完了，
之后一直在 `wfi` 死循环空转到上限，不再产生任何证据。basic/random 两例在 18:59 已打印 `RESULT: PASS`，
为让出 CPU 给并发的 trace 构建，于 19:24:57 对它们发了 SIGTERM：

- 日志里的 `# exit=143` 就是这次人工终止（SIGTERM），**不是用例超时**；
- 两个日志的末尾已各追加一行 `# NOTE:` 说明此事，功能性结论不受影响。

illegal/vstart 两例是 difftest ABORT 自行退出（`exit=1`），未人工干预。
**以后功能测试用 `-C 20000` 足够**（已与上级确认）。

---

## 3. B 组：性能（最小单块 + 线性拟合）

### 3.1 方法

- 程序：`~/vdot-reuse/wave_min.c`，**未做任何修改**。`NBLK` 是编译期宏，所以每个 `(side, N)` 单独编译一份（`b-progs/`，10 个 .bin）。
- baseline 内核 = 4 条/轮（`vwmul` + `vwredsum` + 2×`vsetvli`）；vdot 内核 = 1 条/轮（`.word 0xFA20A1D7`）。
- 被测的是程序内部 `fence` 之间 **`mcycle` 的差值**，由程序自己打印 `D=<十进制>`。
- baseline 用**出货版** `emu.shipped`，vdot 用**交付版** emu；两侧都加 `--no-diff`（性能测量不该带 difftest 开销）。
- 统一 `-C 25000`（远大于 boot+D+打印所需）。

```bash
# baseline
~/xs-env/XiangShan/build/emu.shipped -i b-progs/wm-base-<N>.bin -F .../stub.bin --no-diff -C 25000
# vdot
/tmp/vdotonly-emu-notrace            -i b-progs/wm-vdot-<N>.bin -F .../stub.bin --no-diff -C 25000
```

### 3.2 原始数据（`D`，guest cycles）

| N | baseline | vdot | base/vdot |
|---:|---:|---:|---:|
| 0 | 92 | 94 | 0.979 |
| 100 | 554 | 255 | 2.173 |
| 200 | 954 | 343 | 2.781 |
| 400 | 1754 | 543 | 3.230 |
| 800 | 3354 | 943 | 3.557 |

逐点日志在 `minsweep-logs/`，汇总 `minsweep.raw.txt`，正式表 `minsweep.txt`。

### 3.3 拟合结果（N=100/200/400/800，最小二乘）

| side | 斜率（拍/轮） | 截距（拍） | R² |
|---|---:|---:|---:|
| baseline | **4.000** | 154.000 | 1.000000 |
| vdot     | **0.989** | 150.304 | 0.999750 |

**加速比 = 4.000 / 0.989 = 4.046×**

补充**拟合 B（敏感性对照，只用 N=200/400/800）**：

| side | 斜率（拍/轮） | 截距（拍） | R² |
|---|---:|---:|---:|
| baseline | **4.000** | 154.000 | 1.000000 |
| vdot | **1.000** | 143.000 | 1.000000 |

→ **加速比（对照）= 4.000 / 1.000 = 4.000×**

为什么要给这组：vdot 侧 `100→200` 只涨 88 拍，是四个点里**唯一不共线**的（`200/400/800` 三点则严格共线）。若那只是小 N 的量化噪声，真斜率就是 1.000；第 4 节的波形也直接证实**稳态恰为 1 条 vdot/拍**。
因此：**正文按任务口径报 4.046**；若要说"物理吞吐比"，**4.000 更稳**（两侧 R² 均为 1，且与"1 条 vs 4 条指令/轮"、波形稳态一致）。两组数字都保留在 `minsweep.txt` 里。

读法：baseline 恰好 4.000 拍/轮（4 条向量指令，四舍五入到 3 位小数后正好是 4.000，R²=1），
vdot 0.989 拍/轮（1 条 vdot.vv）；加速比 4.046，与"4 条指令 → 1 条指令"一致。
两侧截距几乎相同（154.0 vs 150.3），说明测到的差值是纯粹的**每轮吞吐**差，不是固定开销差。

### 3.4 确定性与负载无关性（本组结论为何可信）

- **复跑一致**：N=800 两侧各跑第二遍，`base 3354→3354`、`vdot 943→943`，**逐位相同**（见 `minsweep.txt` 的"复跑一致性"段）。
- **与主机负载无关**：`D` 是 RTL 里的 `mcycle` 差值，是确定性仿真量，不随机器忙闲变化。
  本轮 B 组全程与 trace 构建、A 组并发跑（loadavg 一度 16），仍与两小时前单独跑的探针值一致
  （单独探针：base-800=3354、vdot-800=943；本轮同值）。所以不必等机器空闲。
- **N=0 不入拟合**：N=0 的 `D`（92/94）只含 fence + `vsetvli` 开销，与 N≥100 的直线不同段；
  两侧 N=0 几乎相等（92 vs 94），正好说明测量脚手架本身没有偏向。任务也只要求用 100/200/400/800 拟合。
- 由于 `NBLK` 是编译期宏，同一 `(side,N)` 的 `.bin` 固定，因而重跑可复现。

---

## 4. C 组：波形 —— 已产出（trace 构建 20:07:30 落地）

### 4.1 先纠正一个前提（实测，与任务预判不同）

任务预判"新 RTL 的 emu 很可能没有 `--dump-wave`"。实际分两层：

1. **选项是有的**：交付版（notrace）`--help` 里就有 `--dump-wave` / `--wave-path` / `--dump-wave-full`，能正常解析、`exit=0`。
2. **但它没编 trace**：接受该选项后**静默不产出任何 VCD**。实测两次：
   - `-C 400 -b 100 -e 300` → `exit=0`，`/tmp/probe-notrace.vcd` **不存在**；
   - `-C 3000 -b 1500 -e 2500`（已有指令提交，`instrCnt=3`）→ `exit=0`，`/tmp/probe2.vcd` **仍不存在**。
   同机历史 trace 构建产出的 VCD 都是 85~638 MB 量级（`/tmp/wf800.vcd` 等）。差别在**是否用 Verilator `--trace` 编译**，不在命令行。
3. **trace 重建本来就在跑**：`/tmp/build_trace_when_free.sh` 于 18:48:54 起 `EMU_TRACE=1 make emu -j8`，**20:07:30 结束 `exit=0`**，产出 `/tmp/xs-vdotonly/build/emu`（**249,006,064 B**，带 trace）。
   所以**不需要另开 40~50 分钟的 trace 构建**——那次构建就是它，本轮直接用了。

### 4.2 拍窗怎么定（不是拍脑袋）

`b-progs/wm-vdot-800.bin` 里 800 条 vdot.vv 是一条直线块 `0x80000078..0x80000cf4`（objdump 确认恰好 800 个 `0xfa20a1d7`）。
但这程序 **boot 极慢**，直接抓 `[1500,2500]` 之类只会拍到 boot，波形里根本看不到 vdot。所以先用 `-C` 扫 pc 定位（notrace 构建，与 trace 构建 RTL 相同、拍数一致）：

| `-C` | 该拍停在哪 | 含义 |
|---:|---|---|
| 8000 | `0x1e6ab9dd353ea` | 还在 boot（`instrCnt=3`） |
| 8400 | `0x80000032` | setup，未进内核 |
| 8800 | `0x80000520` | **内核内**，第 ~298 条 vdot |
| 9200 | `0x80000b5c` | **内核内**，第 ~697 条 vdot |
| 10000 | `0x80000d74` | 已进 `wfi` 死循环，`D=943` 已打印 |

推算内核执行区间约 **8506..9445**（`D=943`，约 1 条/拍）。据此抓两个互补窗口，依据存档在 `wave-window-note.txt`。

### 4.3 抓到的波形

| 文件 | 窗口 | 内容 | 大小（原始 / gz） |
|---|---|---|---|
| `wave-vdot-start.vcd` / `.gz` | 8480–8620（140 拍） | **内核入口**：空闲 → vdot 流 | 101,227,679 B / 10,320,014 B |
| `wave-vdot-800.vcd` / `.gz` | 9000–9200（200 拍） | **稳态**：背靠背满速 | 112,647,373 B / 11,397,183 B |

两个 VCD 都是**完整层次**（`$scope` 15,829 个、`$var` 962,605 条、时间戳 201 / 141 个，每拍一个）。

**vdot 单元在波形里的位置**——Verilog 模块名是 `Vimac`（不是 Scala 里的 `VIMacU`）：

```
TOP.SimTop.l_soc.core_with_l2.core.backend.inner_vfExuBlock.exus.Vimac
  ├─ mgu / typeMod / vs1Split / vs2Split / vimacs_0 / ...
  └─ outIsVdot          <-- 该 FU 正在执行 vdot 的指示信号
```

**内核入口窗口（8480–8620）——从空闲切进 vdot 流：**

| 信号 | 翻转次数 | 上升沿 | 高电平占比 |
|---|---:|---:|---:|
| `outIsVdot` | 1 | **1** | 81.4% |
| `io_in_valid` | 1 | 1 | 82.9% |
| `io_out_valid` | 1 | 1 | 81.4% |
| `io_out_ready` | 0 | 0 | 100% |

→ 恰好在 ~8506 拍出现**一次干净的上升沿**，之后持续为高：vdot 开始执行并**背靠背连发**。

**稳态窗口（9000–9200）——满速：**

| 信号 | 翻转次数 | 高电平占比 |
|---|---:|---:|
| `outIsVdot` | 0 | **100.0%** |
| `io_in_valid` / `io_out_valid` / `io_out_ready` | 0 | 100.0% |

→ 这 200 拍里 `outIsVdot` 恒为 1，即**每拍一条 vdot**。这与 B 组"拟合 B 斜率 1.000 拍/轮、`D=943`（800 条 + 约 143 拍进出水）"**完全自洽**，也佐证 4.000 才是物理吞吐比。

复现：`B=8480 E=8620 CYC=8700 ./run_c.sh`（`CYC`/`B`/`E`/`WAIT` 均可用环境变量覆盖）。

## 5. 没跑成的项 / 与任务预设不符的地方（汇总）

| # | 项 | 状态 | 原因 |
|---|---|---|---|
| 1 | `/tmp/xs-vdotonly/build/emu` 原路径 | 不可用 | 18:48:54 被并发的 trace 重建删除；已用逐位相同的 `/tmp/vdotonly-emu-notrace` 顶替 |
| 2 | `/tmp/vdot-only/*.bin`（11-30 04:05 批） | 不存在 | 目录已无；random 改为现场编译 |
| 3 | `vdot-illegal` difftest | FAIL(difftest) | 失配在 `csrr a5,0x744`(mnstatus)，非 vdot 通路；`--no-diff` 4/4 PASS |
| 4 | `vdot-vstart` difftest | FAIL(difftest) | 香山 `vstartIllegal` house rule，NEMU 不建模；`--no-diff` 3/3 PASS |
| 5 | `-C 300000` 跑满 | 两例人工终止 | basic/random 打印完 RESULT 后在 `wfi` 空转，为让 CPU 给 trace 构建而 SIGTERM（日志已注明） |
| 6 | C 组波形 | **已补上** | 交付版未编 `--trace`（实测静默无 VCD）；等并发 trace 构建 20:07:30 落地后成功抓取，见第 4 节 |
| 7 | 机器"跑前 pgrep 为空" | 未满足 | 有并发的 trace 构建（`make emu -j8`）。A 组功能与 B 组拍数均不受负载影响，已用复跑一致性与探针复现证明 |

---

## 6. 文件清单

```
out/new-rtl/
├── README.md                    # 本文件
├── minsweep.txt                 # B 组正式表（表头：命令/构建哈希/时间 + 拟合）
├── minsweep.raw.txt             # B 组 12 次运行原始行（含 2 次复跑）
├── minsweep-logs/               # B 组逐点日志（10 点 + 2 复跑）
├── vdot-basic-diff.log          # A 组 4 条功能日志（每条一个文件）
├── vdot-random-diff.log
├── vdot-illegal-diff.log
├── vdot-vstart-diff.log
├── vdot-illegal-nodiff.log      # A 组补充诊断（区分 RTL 错 / 参考模型缺建模）
├── vdot-vstart-nodiff.log
├── wave-vdot-start.vcd(.gz)     # C 组：内核入口窗口 8480-8620 (140 拍)
├── wave-vdot-800.vcd(.gz)       # C 组：稳态窗口 9000-9200 (200 拍)
├── wave-vdot-800.log            # 抓波形的命令/结果
├── wave-vdot-start.log
├── wave-window-note.txt         # C 组拍窗的实测依据
├── run_c.sh                     # C 组：等 trace 构建 + 抓波形
├── run_c.console.log / run_c2.console.log
├── run_a.sh / run_a_nodiff.sh   # 可复现脚本
├── run_b.sh / fit.py            # 可复现脚本 + 拟合
├── run_a.console.log            # 脚本运行流水
├── run_a_nodiff.console.log
├── run_b.console.log
├── progs/                       # 本轮新编的 random 程序（.elf/.bin）
└── b-progs/                     # 本轮新编的 10 个 wave_min 程序（.elf/.bin）
```

未改动：`~/cie2026-vdot-repo`、`~/xs-env/XiangShan/build/emu*`、任何既有 `out/` 旧文件，未 push。

### 6.1 关于日志体积（emu 收尾的 `[PERF]` 计数器转储）

凡是"跑到 `-C` 上限正常退出"的日志，末尾都会跟一大段 emu 的收尾计数器转储：
`[PERF ][time=...] SimTop....: <counter>, <value>`，约 **29,700 行 / 4.6 MB**。
它和本项测量无关——要看的东西在**前 18 行**（表头 + boot + `D=`）。

- `minsweep-logs/*.log`：第 18 行就是 `D=<值>`，第 19 行起是上述转储；
- `vdot-illegal-nodiff.log` / `vdot-vstart-nodiff.log`：同理，`RESULT: PASS` 在转储之前。

**原文一律未裁剪**（保留完整证据）。若入包想瘦身，一条命令即可：

```bash
sed '/^\[PERF /d' minsweep-logs/*.log > /tmp/trimmed.log   # 或直接 head -18
```

被 difftest ABORT 的 4 个 A 组日志（`vdot-*-diff.log`）没有这段转储，体积只有 2~16 KB。

## 7. 复现

```bash
bash evidence/reuse/verif/run_a.sh          # A 组（EMU=... CYC=300000 可覆盖）
bash evidence/reuse/verif/run_a_nodiff.sh   # A 组诊断
bash evidence/reuse/run_b.sh                # B 组（约 30 分钟，逐点 25000 拍）
python3 evidence/reuse/fit.py               # 读 minsweep.raw.txt，打印两套拟合
```

脚本里的 `OUT` / `RAW` 常量保留的是当时的工作路径 `~/vdot-reuse/out/new-rtl`；在仓库内复跑时，
把它们改成 `evidence/reuse/` 下对应的文件即可，输入数据（`minsweep.raw.txt`、`b-progs/`、
`minsweep-logs/`）都在本目录里。
