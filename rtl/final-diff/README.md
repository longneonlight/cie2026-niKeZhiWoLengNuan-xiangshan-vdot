# vdot.vv 的最终 RTL 补丁（6 个文件 / +146 −8）

> **交付物**：`xiangshan-vdot.diff`（= 最终补丁 `vdot-only.diff`，13,889 字节 / 257 行 / 12 个 hunk）
> **基线**：XiangShan 提交 **`16ae9ddcd`**（`feat(Top): make address spaces of seperate TL port configurable (#4496)`）
> **规模**：**6 个文件 / +146 −8**（`git diff --numstat`），其中 `VdotOpcode.scala` 是新增文件（+40）
> **实现口径**：复用 `VIMacU` 里**既有的 2 个 `VIMac64b`** + 末级 **8 项归约树**；**没有专用点积单元**，一个乘法器都没新增
> **`yunsuan` 子模块**：**零改动**（补丁只落在 `src/main/scala/xiangshan/` 下的 6 个文件）

## 文件清单

`rtl/final-diff/` 只有一件交付物：`xiangshan-vdot.diff`。新增的 `VdotOpcode.scala` **就在补丁里**
（`new file mode 100644` / `@@ -0,0 +1,40 @@`），不另附 `.scala` 源文件——应用补丁即得到全部 6 个文件。

## 逐文件 numstat

路径前缀统一省略 `src/main/scala/xiangshan/`，顺序与补丁内各 `diff --git` 的出现顺序一致。

| # | 文件 | +/− | 内容 |
|---|---|---|---|
| 1 | `Parameters.scala` | **+4** | `XSCoreParameters` 末尾加 `hasVdot: Boolean = true`（编译期开关；注释写明"开关真假都不例化任何专用单元"） |
| 2 | `backend/decode/DecodeUnit.scala` | **+10 −1** | `private val hasVdot` / `isVdotEntry(pat)`（按 `value`+`mask` 认表项）/ `decode_table` 末尾 `.filter { case (pat, _) => hasVdot || !isVdotEntry(pat) }` |
| 3 | `backend/decode/Instructions.scala` | **+11** | 新增 `object VDot { def VDOT_VV = BitPat("b1111101??????????010?????1010111") }` 及选槽依据、寄生风险注释 |
| 4 | `backend/decode/VecDecoder.scala` | **+7** | 两行 import（`VDot._`、`VdotOpcode`）+ 一条表项 `VDOT_VV -> OPMVV(F, FuType.vimac, VdotOpcode.vdot, F, T, F, UopSplitType.VEC_VVV)`，**`vdRen = F`** |
| 5 | `backend/fu/wrapper/VIMacU.scala` | **+74 −7** | `hasVdot` / `isVdotIn` / `useWiden`；`widen`→`useWiden` 三处替换；`if (hasVdot)` 分支里 `vdotProds`（取两个 `VIMac64b` 的 `io.vd` 拼 128 位乘积视图）、`vdotTree` 8 项三级平衡树、`vdotIllegal`，三条输出按 `outIsVdot` 分流 |
| 6 | `backend/fu/wrapper/VdotOpcode.scala` | **+40** | **新增**：`object VdotOpcode { def vdot: UInt = "b00_110_0_111".U(9.W); def isVdot(fuOpType: UInt): Bool }` |
| | **合计** | **+146 −8** | **6 个文件** |

## 怎么应用

```bash
# 基线必须对齐 16ae9ddcd，否则 hunk 会偏移（Parameters.scala 那一处对上下文最敏感）
git checkout 16ae9ddcd
git apply --check /path/to/xiangshan-vdot.diff      # 先干跑
git apply         /path/to/xiangshan-vdot.diff
export NOOP_HOME=$PWD NEMU_HOME=<NEMU 目录>
make emu JVM_XMX=16G -j8
```

补丁自带新增文件，**不需要**另外 `cp` 任何 `.scala`；也不需要改 `yunsuan` 子模块。

## 自检

| 检查 | 结果 |
|---|---|
| 干净树 `git apply --check`（`git archive 16ae9ddcd` 取的干净树） | **通过** |
| 打上后与实现工作副本逐字比对（6 个文件 `cmp`） | **全 SAME** |
| 补丁规模 | 257 行 / 12 个 hunk / **6 个文件 / +146 −8** |
| `VdotOpcode.scala` 的内容 | 只有 `def vdot`（9 位内部操作码 `0b00_110_0_111`）与 `def isVdot(fuOpType)`：**只含 opcode 判据，无运算逻辑**，不含 `Module`、不含任何乘法/加法 |
| `yunsuan` 子模块 | **零改动**（补丁里没有 `yunsuan/` 路径下的任何 hunk） |
| 新增行里出现 `vdot.acc` / `vdot16` / `vdot2` / `vdFull` / `VDOT_ACC` / `VDOT16` / `VDOT2` | 全部 **0 次** |
| 编译 | `make emu` 已过 Scala 编译与 elaborate 阶段（进入 Verilator）；功能与性能证据见 `evidence/INDEX.md` |

## 设计要点（为什么只动这 6 处）

- **复用既有乘法阵列**：`VIMacU` 里本来就有 `numVecModule = 128/64 = 2` 个 `VIMac64b`（合计 16 个字节乘法器）。
  补丁**没有**为 vdot 新增任何乘法器：`useWiden` 只是让 `vdot` 也走既有的加宽走线，
  一个 uop 内两个模块各出 4 个**精确的 16 位补码乘积**，凑齐 8 项（模块 0 出元素 0..3、模块 1 出元素 4..7，
  都取 `uopIdx = 0` 的低半区）。
- **增量只有末级归约树**：`vdotProds` 把两个 `VIMac64b` 的 `io.vd` 拼成 128 位乘积视图
  （`[16i+15:16i]` = 第 i 项），逐项符号扩展到 32 位后做三级平衡树求和（8 项、32 位回绕）。
  这层是**输出级组合逻辑**，不新增流水级：`vimacs` 的输出本来就与本级 `outCtrl` 对齐，FU 仍是 2 拍。
- **不新增 `FuType`、不新增 `FuConfig`**：直接复用 `VimacCfg`/`VIMacU`，发射、重命名、派发、写回、
  VRF 读口全部沿用现有实现；唯一新增的参数是编译期开关 `hasVdot`（默认 `true`）。
- **源操作数只要 2 个**：`vdRen = F` → 只读 `vs1`/`vs2`，**不产生对 `vd` 的假依赖**；
  但**物理 VRF 读端口数不变**（`VimacCfg.srcData` 固定声明 3 个向量源）。
  这一条与"输出不经 `Mgu`"是**一对**，改一条必须同时看另一条。
- **输出整 128 位一次覆盖**：`res.data := Mux(outIsVdot, Cat(0.U((dataWidth - 32).W), vdotSum), mgu.io.out.vd)`，
  结果在 `[31:0]`、`[127:32]` 清零，归约结果不经过 `Mgu`（与 `VIPU` 实现 `vredsum` 的做法一致）。
- **非法判据在本单元**：`vdotIllegal = outVecCtrl.vsew =/= VSew.e8 || outVecCtrl.vlmul =/= VLmul.m1`；
  `vxsat` 在 vdot 路径上恒不置位。
- **`vl` 不参与计算**：题面是 `for i in range(8)`，所以通路里没有 `vl` 端口；
  代价是**调用方必须自己保证 `vl = 8`**——`vl < 8` 时会读到架构未定义的 tail。

## 关断路径（`hasVdot = false`）

`hasVdot` 是编译期常量。关掉后 `VIMacU` 的三条输出原样退回 `Mgu`，同时译码表摘掉 `VDOT_VV` 一条表项，
`0xFA20A1D7` 落回非法指令（`mcause = 2`），核的其余功能不受影响。
**只关 RTL、不摘译码表**会让这条指令译成"合法的 vimac"而 `outIsVdot` 恒 0，静默退化成一条 `vmul` 并写错 `vd`
——比报非法更糟，所以这两处必须成对改。

## 与结构 / 性能数字的关系

本文件只描述补丁本身，**不单独推出**结构或性能结论。对外的结构数字用**整核**口径：
Yosys 通用门级 **71,599 → 67,140**（净 **−4,459** 门），最长组合路径 **58 级**（两版相同）；
性能口径以 `docs/03` 与 `evidence/` 为准。
该组整核数字量在"复用版完整工作区"上；收窄到只保留 `vdot.vv` 后的重综合是出片前的待办，届时按新数替换。
模块级黑盒综合与整核 cells 是**两把尺子**，不可比、不可互相折算。

## 已知限制

- 内部操作码 `0x067` 借用 `VimacType` 9 位 `fuOpType` 命名空间里空闲的 `111` 槽
  （`pad=00 / vs2sign=1 / vs1sign=1 / vdsign=0 / format=0 / opcode=111`），**只在本 FU 内部用于选择通路，不是架构编码**。
- `111110 + funct3 010` 在 RVV 1.0 里属 Reserved；选槽依据与寄生风险（将来若补出 `vwmaccus.vv`，
  它占 `111110 + funct3 110`，与本设计不相交）写在 `Instructions.scala` 的补丁注释里。
- 只有 generic gate 数与逻辑级数，**没有工艺面积 / 功耗 / STA**（环境无 PDK、无 SDC），不主张 Fmax。
