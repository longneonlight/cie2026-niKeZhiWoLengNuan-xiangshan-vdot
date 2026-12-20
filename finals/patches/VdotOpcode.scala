// SPDX-License-Identifier: MulanPSL-2.0
// Copyright (c) 2026 CHEN JIONG (2026 CIE RISC-V Contest, XiangShan track)

package xiangshan.backend.fu.wrapper

import chisel3._

/** `vdot` 指令家族内部操作码（复用 `VimacType` 的 9 位 `fuOpType` 布局）。
  *
  * 布局：
  *   [8:7] pad(2) | [6] vs2sign | [5] vs1sign | [4] vdsign | [3] format(1) | [2:0] opcode(3)
  *
  * 低 3 位统一取空闲的 `111`，bit3 (`format`) 统一取 `0` (VVV)，`vs2sign=1, vs1sign=1`：
  *   - `highHalf/isMacc/isSub/isFixP/overWriteMultiplicand` 一律为 `false`
  *   - 在既有 VIMac64b 数据通路中严格走 plain `vmul` 路径（`useWiden` 由 `VIMacU` 显式控制）
  *   - 通过 `pad[8:7]` 区分模式（8-elem / 16-elem / dual-8），通过 `vdsign[4]` 区分是否累加旧 `vd`。
  */
object VdotOpcode {
  /** 赛题标准 `vdot.vv`（8 元素 int8 点积，高位清零）: 0x067 */
  def vdot: UInt      = "b00_110_0_111".U(9.W)
  /** 扩展 `vdot.acc.vv`（8 元素 int8 累加点积，vd[31:0] += dot8）: 0x077 */
  def vdotAcc: UInt   = "b00_111_0_111".U(9.W)
  /** 扩展 `vdot16.vv`（16 元素满载 int8 点积，VLEN=128 利用率 100%）: 0x0E7 */
  def vdot16: UInt    = "b01_110_0_111".U(9.W)
  /** 扩展 `vdot16.acc.vv`（16 元素满载 int8 累加点积，面向边缘 LLM GEMV）: 0x0F7 */
  def vdot16Acc: UInt = "b01_111_0_111".U(9.W)
  /** 扩展 `vdot2.vv`（双路独立 8 元素点积，vd[31:0]=lo, vd[63:32]=hi）: 0x167 */
  def vdot2: UInt     = "b10_110_0_111".U(9.W)

  def isVdot(fuOpType: UInt): Bool      = fuOpType === vdot
  def isVdotAcc(fuOpType: UInt): Bool   = fuOpType === vdotAcc
  def isVdot16(fuOpType: UInt): Bool    = fuOpType === vdot16
  def isVdot16Acc(fuOpType: UInt): Bool = fuOpType === vdot16Acc
  def isVdot2(fuOpType: UInt): Bool     = fuOpType === vdot2
}
