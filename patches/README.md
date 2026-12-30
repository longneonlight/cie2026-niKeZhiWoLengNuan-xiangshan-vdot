# 补丁清单与应用顺序

| 补丁文件 | 目标仓库与基线 | 许可证 | 说明 |
|---|---|---|---|
| [`xiangshan-vdot.diff`](xiangshan-vdot.diff) | `OpenXiangShan/XiangShan` (`16ae9ddcd`) | Mulan PSL v2 | 编译期双开关 `hasVdot` / `hasVdotExt`、5 条指令编码与译码注册、`DecodeUnit.isDependOldVd`、`VIMacU` 偏置归约树与新建 `VdotOpcode.scala`（单文件 `git apply` 即可完成） |
| [`yunsuan-vdfull.diff`](yunsuan-vdfull.diff) | `OpenXiangShan/YunSuan`（`XiangShan/yunsuan` 子模块） | Mulan PSL v2 | 在 `VIMac64b.scala` 增加 4 行只读连线 `io.vdFull := walOut`，旁路定点舍入/饱和链 |
| [`vlen-scaling.diff`](vlen-scaling.diff) | `OpenXiangShan/XiangShan`（**须在 `xiangshan-vdot.diff` 之后叠加**） | Mulan PSL v2 | 参数化 `VIMacU` 交错分组、`ByteMaskTailGen.maxVLMAX` 与 `Vsetu.log2Vlmax`，用于 `VLEN=64/256` 双向缩放综合与验证 |
| [`nemu-vdot.diff`](nemu-vdot.diff) | `OpenXiangShan/NEMU` (`a48a11f`) | Mulan PSL v2 | 为 NEMU 新增五指令译码与执行语义，并补齐 `difftest_load_flash_v2` |
| [`binutils-2.42-vdot.diff`](binutils-2.42-vdot.diff) | GNU Binutils `2.42` | **GPL-3.0-or-later** | 为 `gas` / `objdump` 增加 5 条 `vdot` 指令汇编与反汇编支持 |

### 关于 `hasVdotExt=false` 与选拔赛快照的口径说明

- `code/synth/rtl_tops/VIMacU-contest-min.sv` 为**选拔赛阶段归档网表**（仅含赛题 `vdot.vv`，19-bit 有符号归约、连接标准口 `io.vd`），用于四点 PPA/OpenSTA 演进对照。
- 当前 `xiangshan-vdot.diff` 中的 `hasVdotExt=false` 分支已同步继承决赛的 `io.vdFull` 旁路与 20-bit 无溢出符号守卫及 `vstart=0` 检查，使最小赛题配置也受益于决赛时序优化。
