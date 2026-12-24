/***************************************************************************************
* Copyright (c) 2020-2024 Institute of Computing Technology, Chinese Academy of Sciences
* Copyright (c) 2020-2024 Peng Cheng Laboratory
*
* XiangShan is licensed under Mulan PSL v2.
* You can use this software according to the terms and conditions of the Mulan PSL v2.
* You may obtain a copy of Mulan PSL v2 at:
*          http://license.coscl.org.cn/MulanPSL2
*
* THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND,
* EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
* MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
*
* See the Mulan PSL v2 for more details.
***************************************************************************************/

package xiangshan.backend.fu.wrapper

import chisel3._
import yunsuan.OpType

// Internal 9-bit fuOpType encoding for custom vdot family in VIMacU.
// Low 3 bits = 111 (unused by VimacOpcode) and format = 00 so VIMac64b executes plain vmul.
object VdotOpcode {
  def vdot      = "b00_110_0_111".U(OpType.Width.W) // 0x067: vdot.vv       (8x int8 -> int32)
  def vdotAcc   = "b00_111_0_111".U(OpType.Width.W) // 0x077: vdot.acc.vv   (8x int8 + oldVd)
  def vdot16    = "b01_110_0_111".U(OpType.Width.W) // 0x0E7: vdot16.vv     (16x int8 / 8x int16)
  def vdot16Acc = "b01_111_0_111".U(OpType.Width.W) // 0x0F7: vdot16.acc.vv (16x int8 / 8x int16 + oldVd)
  def vdot2     = "b10_110_0_111".U(OpType.Width.W) // 0x167: vdot2.vv      (2x 8x int8 -> 2x int32)

  def isVdot(op: UInt): Bool      = op === vdot
  def isVdotAcc(op: UInt): Bool   = op === vdotAcc
  def isVdot16(op: UInt): Bool    = op === vdot16
  def isVdot16Acc(op: UInt): Bool = op === vdot16Acc
  def isVdot2(op: UInt): Bool     = op === vdot2
  def isAnyVdot(op: UInt): Bool   = isVdot(op) || isVdotAcc(op) || isVdot16(op) || isVdot16Acc(op) || isVdot2(op)
}
