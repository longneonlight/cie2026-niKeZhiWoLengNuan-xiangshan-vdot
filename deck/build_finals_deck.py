#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build 14-slide CIE 2026 RISC-V Finals Defense PPTX with 300-DPI charts & speaker notes."""
import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE = Path("/home/ubuntu/vdot-finals")
CHARTS = BASE / "charts"
OUT_PPTX = BASE / "deck" / "CIE2026-vdot-你可知我冷暖-总决赛答辩.pptx"
OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)

ppa_json = BASE / "out" / "ppa5_3pt.json"
if ppa_json.exists():
    PPA = json.loads(ppa_json.read_text())
else:
    PPA = {
        "baseline":    {"gen_cells": 63768, "gen_ltp": 58, "n45_cells": 71725, "n45_area": 81328.170, "abc_delay_ps": 1516.96, "fmax_mhz": 659.2},
        "contest_min": {"gen_cells": 64994, "gen_ltp": 58, "n45_cells": 73257, "n45_area": 82517.988, "abc_delay_ps": 1643.54, "fmax_mhz": 608.4},
        "finals_v6":   {"gen_cells": 69718, "gen_ltp": 58, "n45_cells": 80054, "n45_area": 94053.876, "abc_delay_ps": 1661.55, "fmax_mhz": 601.8},
        "finals_v7":   {"gen_cells": 67336, "gen_ltp": 58, "n45_cells": 77166, "n45_area": 86364.614, "abc_delay_ps": 1689.23, "fmax_mhz": 592.0},
    }

NAVY  = RGBColor(0x1B, 0x36, 0x5D)
BLUE  = RGBColor(0x2E, 0x6D, 0xA4)
TEAL  = RGBColor(0x1F, 0x8A, 0x70)
AMBER = RGBColor(0xD9, 0x77, 0x06)
CORAL = RGBColor(0xC0, 0x39, 0x2B)
DARK  = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER= RGBColor(0xCB, 0xD5, 0xE1)

FONT_CN = "Noto Sans CJK SC"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def set_font(run, size=14, bold=False, color=DARK, name=FONT_CN):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color

def add_header(slide, title, subtitle="", page_num=None):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    st = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.95), Inches(13.333), Inches(0.05))
    st.fill.solid(); st.fill.fore_color.rgb = TEAL
    st.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.12), Inches(11.5), Inches(0.48))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run(); r.text = title
    set_font(r, size=24, bold=True, color=WHITE)

    if subtitle:
        tb2 = slide.shapes.add_textbox(Inches(0.55), Inches(0.58), Inches(11.5), Inches(0.32))
        p2 = tb2.text_frame.paragraphs[0]
        r2 = p2.add_run(); r2.text = subtitle
        set_font(r2, size=12.5, bold=False, color=RGBColor(0xCB, 0xD5, 0xE1))

    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.0), Inches(0.28))
    pf = ft.text_frame.paragraphs[0]
    rf = pf.add_run(); rf.text = "2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 总决赛答辩 ｜ 你可知我冷暖（香山昆明湖 V2 · vdot）"
    set_font(rf, size=9.5, color=MUTED)
    if page_num is not None:
        fp = slide.shapes.add_textbox(Inches(12.0), Inches(7.12), Inches(0.8), Inches(0.28))
        pp = fp.text_frame.paragraphs[0]; pp.alignment = PP_ALIGN.RIGHT
        rp = pp.add_run(); rp.text = f"{page_num} / 14"
        set_font(rp, size=10, bold=True, color=NAVY)

def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text

def add_card(slide, x, y, w, h, title, lines, accent=NAVY, bg=LIGHT, title_size=14, body_size=12):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = bg
    shp.line.color.rgb = BORDER; shp.line.width = Pt(1)
    acc = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y+0.08), Inches(0.08), Inches(h-0.16))
    acc.fill.solid(); acc.fill.fore_color.rgb = accent
    acc.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x+0.20), Inches(y+0.10), Inches(w-0.30), Inches(h-0.18))
    tf = tb.text_frame; tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run(); r0.text = title
    set_font(r0, size=title_size, bold=True, color=accent)
    for ln in lines:
        p = tf.add_paragraph(); p.space_before = Pt(4)
        r = p.add_run(); r.text = ln
        set_font(r, size=body_size, color=DARK)

def add_kpi(slide, x, y, w, h, value, label, sub="", color=TEAL):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = WHITE
    shp.line.color.rgb = color; shp.line.width = Pt(1.8)
    tb = slide.shapes.add_textbox(Inches(x+0.10), Inches(y+0.08), Inches(w-0.20), Inches(h-0.14))
    tf = tb.text_frame; tf.word_wrap = True
    p1 = tf.paragraphs[0]; p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run(); r1.text = value
    set_font(r1, size=26, bold=True, color=color)
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER; p2.space_before = Pt(2)
    r2 = p2.add_run(); r2.text = label
    set_font(r2, size=11.5, bold=True, color=NAVY)
    if sub:
        p3 = tf.add_paragraph(); p3.alignment = PP_ALIGN.CENTER; p3.space_before = Pt(1)
        r3 = p3.add_run(); r3.text = sub
        set_font(r3, size=9.5, color=MUTED)

def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=11):
    tbl_shp = slide.shapes.add_table(len(rows)+1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shp.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(cw)
    for j, hd in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = hd
        set_font(r, size=font_size, bold=True, color=WHITE)
    for i, row in enumerate(rows):
        bg = WHITE if i % 2 == 0 else LIGHT
        is_hl = (i == len(rows) - 1 and ("vdot16" in str(row[0]) or "finals_v6" in str(row[0]) or "Attention" in str(row[0])))
        for j, val in enumerate(row):
            cell = tbl.cell(i+1, j)
            cell.fill.solid(); cell.fill.fore_color.rgb = RGBColor(0xFD, 0xED, 0xEC) if is_hl else bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run(); r.text = str(val)
            set_font(r, size=font_size, bold=(j==0 or is_hl), color=CORAL if is_hl else DARK)

# SLIDE 1: Cover
s1 = prs.slides.add_slide(BLANK)
bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(5.85), Inches(13.333), Inches(0.10))
bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()

tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.15), Inches(11.5), Inches(0.5))
r = tb.text_frame.paragraphs[0].add_run(); r.text = "2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 总决赛答辩"
set_font(r, size=18, bold=True, color=RGBColor(0x7F, 0xDB, 0xCA))

tb2 = s1.shapes.add_textbox(Inches(0.9), Inches(1.85), Inches(11.5), Inches(1.6))
tb2.text_frame.word_wrap = True
r2 = tb2.text_frame.paragraphs[0].add_run(); r2.text = "面向边缘 AI 大语言模型推理的\nRISC-V 自定义 vdot 指令设计与微架构优化"
set_font(r2, size=34, bold=True, color=WHITE)

tb3 = s1.shapes.add_textbox(Inches(0.9), Inches(3.75), Inches(11.5), Inches(0.9))
tb3.text_frame.word_wrap = True
r3 = tb3.text_frame.paragraphs[0].add_run(); r3.text = "基于“香山”昆明湖 V2 处理器：零新增乘法器复用 · 3:2 CSA 统一归约树 · SEW=8/16 多态指令家族 · 边缘 LLM 算子闭环"
set_font(r3, size=15.5, color=RGBColor(0xE2, 0xE8, 0xF0))

tb4 = s1.shapes.add_textbox(Inches(0.9), Inches(6.15), Inches(11.5), Inches(0.8))
r4 = tb4.text_frame.paragraphs[0].add_run(); r4.text = "参赛团队：你可知我冷暖（陈炯、周振杨）    ｜    赛道：CIE-香山社区-RISC-V应用创新赛道    ｜    2026年12月"
set_font(r4, size=14, bold=True, color=WHITE)
add_notes(s1, "各位评委老师好！我们是“你可知我冷暖”团队，汇报题目是面向边缘AI大语言模型推理的RISC-V自定义vdot指令设计与微架构优化。")

# SLIDE 2: Background & Motivation
s2 = prs.slides.add_slide(BLANK)
add_header(s2, "问题背景与核心矛盾：边缘 LLM 推理的向量点积瓶颈", "为何需要“零乘法器复用 + 累加满载”自定义指令扩展", 2)
add_card(s2, 0.55, 1.25, 5.95, 2.45, "边缘 AI 大语言模型推理的计算特征", [
    "• W8A8 量化 LLM（Qwen2-0.5B / TinyLlama-1.1B）中，Linear 投影 GEMV 与 Self-Attention Q·K^T 占总计算量 60%–80%。",
    "• 边缘端 Decode 阶段以 batch=1 向量-矩阵乘（GEMV）为主，核心是大量高密度 int8 点积；片上驻留/Prefill/小块 Attention 场景下计算侧瓶颈显著（注：后文 L2/L3 为 L1 热 Cache 计算侧上限，未含片外 DRAM 带宽）。",
    "• 现有 RVV 1.0 需用 vwmul + vwadd.wv / vwredsum 多条指令组合，指令发射与 vsetvli 切换开销显著。"
], accent=BLUE)
add_card(s2, 6.80, 1.25, 5.98, 2.45, "我们的设计目标与四大核心亮点", [
    "• 100% 合规赛题基石：精确实现 vdot.vv（0xFA20A1D7，SEW=8，固定 8 元素 int8，高位清零）。",
    "• 零新增乘法器：复用香山 VIMacU 双 64×64 Booth 阵列 + 3:2 CSA 统一归约树 + 操作数隔离。",
    "• 面向真实 LLM 扩展（方案 A）：扩展 vdot.acc / vdot16 / vdot16.acc / vdot2 与 SEW=16 多态支持。",
    "• 全栈闭环验证：2 套核内 lock-step difftest (88,204 指令 0 失配，480 断言) + 105 万次 RTL 随机 + GNU binutils + 操作数隔离翻转率实测。"
], accent=TEAL)
add_kpi(s2, 0.55, 4.15, 2.85, 1.85, "0 颗 / +6.19%", "新增乘法器 / 45nm FU 面积", "ltp=58 (+0级), Fmax -10.2%, 0新DFF", TEAL)
add_kpi(s2, 3.68, 4.15, 2.85, 1.85, "2.25× / 2.60×", "LLM GEMV vs 4行强RVV", "同4行公平 2.25× / 8行消融 2.60×", BLUE)
add_kpi(s2, 6.80, 4.15, 2.85, 1.85, "3.85× / 1.87×", "整层 Transformer 解码加速", "L1热Cache计算上限, 逐比特OK", CORAL)
add_kpi(s2, 9.93, 4.15, 2.85, 1.85, "105万 + 88k", "RTL百万随机 + 核内difftest", "0 失配 + 16 陷阱 + Binutils 2.42", NAVY)
add_notes(s2, "点积在边缘LLM推理中占70%以上算力。我们的目标是零新增乘法器复用香山VIMacU，兼顾赛题合规与真实LLM算子加速。")

# SLIDE 3: Semantics & Conflict-Free Encoding
s3 = prs.slides.add_slide(BLANK)
add_header(s3, "指令语义规范与 471 项译码无冲突穷举证明", "严格遵守赛题 vdot.vv 语义，方案 A 隔离扩展家族", 3)
add_table(s3, 0.55, 1.25, 12.23, 3.25,
    ["指令助记符", "funct6 (OPMVV, vm=1)", "示例机器码 (v3,v2,v1)", "支持 SEW (方案 A)", "语义与用途", "vdRen / 旧 vd"],
    [
        ["vdot.vv (赛题标准)", "111110 (0x3E)", "0xFA20A1D7", "严格 SEW=8", "自定义归约：8×int8→vd[31:0]，忽略 vl/vta/vma，高位清零", "F (零假依赖)"],
        ["vdot.acc.vv (扩展)", "111001 (0x39)", "0xE620A1D7", "SEW=8", "8×int8 累加：vd[31:0] += dot8，忽略 vl/vta/vma，高位清零", "T (读旧 vd)"],
        ["vdot16.vv (扩展)", "101110 (0x2E)", "0xBA20A1D7", "SEW=8 / SEW=16", "满载 VLEN=128：16×int8 或 8×int16 点积（funct3 避让）", "F (零假依赖)"],
        ["vdot16.acc.vv (扩展)", "010110 (0x16)", "0x5A20A1D7", "SEW=8 / SEW=16", "满载累加：16×int8 或 8×int16，面向 LLM GEMV", "T (读旧 vd)"],
        ["vdot2.vv (扩展)", "010101 (0x15)", "0x5620A1D7", "SEW=8", "双路独立 8×int8 → vd[63:0]（funct6+funct3 0 冲突）", "F (零假依赖)"],
    ],
    col_widths=[2.2, 1.85, 1.85, 1.65, 3.33, 1.35], font_size=10.5
)
add_card(s3, 0.55, 4.78, 5.95, 2.05, "工程排坑：从编码冲突到 110,685 对穷举证明", [
    "• 初版曾误选 0xC220A1D7，与 RVV 1.0 vwaddu.vv 发生静态译码冲突。",
    "• 编写 check-decode-disjoint.py 对香山 VecDecoder 全部 471 条 BitPat（含 Rocket-Chip 与 Zvbb）两两穷举 110,685 对，实证 0 处重叠。",
    "• 双编译期开关 hasVdot / hasVdotExt：关闭时自动摘除译码表项（落回非法指令）。"
], accent=CORAL)
add_card(s3, 6.80, 4.78, 5.98, 2.05, "软件与工具链：通用宏 + GNU Binutils 2.42 原生支持", [
    "• 通用内联宏 vdot_intrinsics.h 支持 v0..v31 任意向量寄存器，已在全部 L2/L3 与端到端 Transformer 基准中启用。",
    "• 提交 GNU binutils 2.42 补丁（binutils-2.42-vdot.diff），as-new 原生汇编 vdot.vv v3,v2,v1 → 0xfa20a1d7，objdump -d 直接反汇编真实 LLM ELF 为 vdot16.acc.vv。",
    "• 非法条件严格对齐：vm=0、LMUL≠m1、vstart≠0、越界 SEW 精确触发 mcause=2。"
], accent=BLUE)
add_notes(s3, "本页展示赛题标准vdot.vv与4条扩展指令的完整编码。通过脚本穷举校验471条译码表项110685对0冲突，并提供通用内联宏。")

# SLIDE 4: Microarchitecture Diagram
s4 = prs.slides.add_slide(BLANK)
add_header(s4, "核心微架构创新：零新增乘法器 + 3:2 CSA 统一归约树", "深度复用 VIMacU 双 64×64 Booth 阵列，单 uop 产出全部 16×16b / 8×32b 乘积", 4)
s4.shapes.add_picture(str(CHARTS / "fig1_vimacu_arch.png"), Inches(0.45), Inches(1.12), width=Inches(12.43))
add_notes(s4, "我们没有新增乘法器，而是复用VIMacU现有的两个64x64 Booth阵列，通过useWiden切槽和4行改动引出walOut，在单uop内直接输出全部16个int8或8个int16精确乘积。")

# SLIDE 5: Microarchitecture Deep Dive
s5 = prs.slides.add_slide(BLANK)
add_header(s5, "微架构深度优化：Baugh-Wooley 19b 偏置、58 级保持与乱序排错", "从 v1 独立单元 (+5,497 门) → v3 (70级) → v4 (59级) → v6 → finals_v7 严格 58 级 (+0) & +6.19% 极简面积", 5)
add_card(s5, 0.55, 1.25, 3.88, 5.55, "1. 共享主 CSA + Baugh-Wooley 19b 极简", [
    "• 问题暴露：v3 串行 CPA 恶化至 70 级；v4 并列 3 棵 CSA 树仍有 +1 级（59 级）；v6 32b 高半区存在 13 位符号扩展冗余。",
    "• finals_v7 重构：主 32b 3:2 CSA 树共享 SEW=8 低半区与 SEW=16（oldVd 并入 9→6 首轮）；高半区采用 Baugh-Wooley 符号位取反转为 19b 无符号压缩（8×49,152=393,216 < 2¹⁹，0 溢出），偏置 -2¹⁸ 通过并行 14b accHiDec 折叠进主树。",
    "• 单级输出 Mux：既有 mgu.io.out.vd 仅过单级 2:1 Mux，使 ltp -noff 严格保持 58 级（+0 级）！"
], accent=CORAL, body_size=10.6)
add_card(s5, 4.72, 1.25, 3.88, 5.55, "2. 操作数隔离翻转率实测 & 零破坏", [
    "• Verilator 监控 vdot 内部 82 线 (1,917 bit，非整单元功耗)：100% 非 vdot RVV 下无效翻转 100.00% 消除 (44.38% → 0.00%)；8 元素 vdot.acc 下高半区 19b 树 100.00% 消除；10% vdot16 + 90% RVV 混合负载净降 81.60%。",
    "• 内部操作码零侵入：VdotOpcode 低 3 位取空闲 111、format=0，确定走 plain vmul 分支。",
    "• 仅改 yunsuan 4 行（引出只读端口 io.vdFull := walOut），对既有向量指令零改动。"
], accent=TEAL, body_size=10.6)
add_card(s5, 8.89, 1.25, 3.88, 5.55, "3. 香山乱序核真实排错亮点", [
    "• vdRen vs isDependOldVd 静默坑：香山是否读旧 vd 由 VecDecoder.vdRen 与 DecodeUnit.isDependOldVd 双处共同决定。",
    "• vdot.vv 置 vdRen=F 消除假依赖与冗余 VRF 读；而 vdot.acc / vdot16.acc 必须同时置 vdRen=T 并在 isDependOldVd 注册，否则重命名静默丢失旧 vd。",
    "• difftest_load_flash_v2 补丁（+34 行）：解决香山与 NEMU 启动阶段 flash 镜像同步问题。"
], accent=BLUE, body_size=11.5)
add_notes(s5, "这一页总结三项最硬核的微架构工程细节：finals_v7用Baugh-Wooley 19位无符号高半区CSA加并行14位accHiDec偏置将组合面积大幅压缩且严格保持原版58级、操作数隔离抑制非vdot无效翻转、以及解决香山乱序核isDependOldVd静默丢失旧vd的坑。")

# SLIDE 6: 45nm PPA + Real ABC stime (4-point evolution -> finals_v7 min-area!)
s6 = prs.slides.add_slide(BLANK)
add_header(s6, "45nm Nangate45 四点演化 PPA 与 CSA 极简面积设计依据 (finals_v7)", "明确口径：VIMacU 单执行单元级（非整核），ltp=58 (+0)，45nm 映射延迟 1.517→1.689 ns", 6)
if (CHARTS / "fig5_ppa_45nm.png").exists():
    s6.shapes.add_picture(str(CHARTS / "fig5_ppa_45nm.png"), Inches(0.38), Inches(1.22), width=Inches(7.35))
b = PPA["baseline"]; c = PPA["contest_min"]; f6 = PPA["finals_v6"]; f7 = PPA["finals_v7"]
d_c_area = (c["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
d_6_area = (f6["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
d_7_area = (f7["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
add_table(s6, 7.88, 1.22, 4.92, 3.30,
    ["VIMacU 配置", "通用门 / ltp", "45nm 面积 (µm²)", "延迟 / Fmax"],
    [
        ["Baseline (原版)", f"{b['gen_cells']:,} / {b['gen_ltp']}", f"{b['n45_area']:,.0f}", f"{b['abc_delay_ps']/1000:.3f}ns / {b['fmax_mhz']:.0f}M"],
        ["Contest-Min (20b)", f"{c['gen_cells']:,} / {c['gen_ltp']}", f"{c['n45_area']:,.0f} ({d_c_area:+.2f}%)", f"{c['abc_delay_ps']/1000:.3f}ns / {c['fmax_mhz']:.0f}M"],
        ["finals_v6 (32b高)", f"{f6['gen_cells']:,} / {f6['gen_ltp']}", f"{f6['n45_area']:,.0f} ({d_6_area:+.2f}%)", f"{f6['abc_delay_ps']/1000:.3f}ns / {f6['fmax_mhz']:.0f}M"],
        ["finals_v7 (19b偏置)", f"{f7['gen_cells']:,} / {f7['gen_ltp']}", f"{f7['n45_area']:,.0f} ({d_7_area:+.2f}%)", f"{f7['abc_delay_ps']/1000:.3f}ns / {f7['fmax_mhz']:.0f}M"],
    ],
    col_widths=[1.48, 1.04, 1.30, 1.10], font_size=8.6
)
add_card(s6, 7.88, 4.65, 4.92, 2.20, "偏置式 19b 极简面积设计依据与时序说明", [
    "• 单 FU 仅增 +6.19%（+5.04k µm²，严格 0 新增 DFF：1,836 DFF_X1 不变）；通用门净增量较 v1 (+5,497→+3,568) 降 35.1%。",
    "• 5 项设计依据：0 乘法器 + 32b 主 CSA + 19b 偏置无符号高半区 (393,216<2¹⁹) + 1×32b/1×19b CPA + 单级 Mux。",
    "• 诚实说明：逻辑级数保持 58 级，但 S2 XOR/FA 映射延迟增至 1.689 ns (Fmax 659→592 MHz，-10.2%；保频可拆 2 拍)。"
], accent=TEAL, body_size=9.2)
add_notes(s6, "我们在Nangate 45nm下完成了四点演化实测：finals_v7严格0新增DFF，单VIMacU面积仅增+6.19%（+5036平方微米），较v6纯组合面积增量削减32.9%，严格保持ltp=58级不变，总门数比初版单指令少4263门。")

# SLIDE 7: Verification
s7 = prs.slides.add_slide(BLANK)
add_header(s7, "软硬件协同验证：核内 Lock-Step Difftest + 105 万次 RTL 单元随机", "全部在最终极简面积版 emu-finals-v7 + nemu-finals-v5.so 上 0 失配通过", 7)
add_table(s7, 0.55, 1.25, 12.23, 3.65,
    ["测试套件", "验证模式", "自检 / 样本数", "提交指令数", "覆盖要点", "结果"],
    [
        ["test_vdot_family_diff_v7", "核内 lock-step difftest", "370 断言", "63,287", "5 指令定向/300 随机 + 0x00014080 CSA 反例 + 0x3FFFF/0x40000 借位 + vd==vs1==vs2 + VIMacU/vsmul 交错", "PASS (0 失配)"],
        ["test_sew16_diff_v5", "核内 lock-step difftest", "110 断言", "24,917", "SEW=16 满载（含 -32768*-32768、vl=0/4、tu/mu、vd==vs1、8 连 RAW、50×2 随机）", "PASS (0 失配)"],
        ["sim_1m_random_vimacu", "Verilator RTL 单元随机", "1,050,000 向量", "—", "全部 7 种合法 (op, sew) 各 15 万次随机 128b 向量（含借位边界）逐比特比对 C 参考模型", "PASS (0 失配)"],
        ["test_vdot_traps_clean_v5", "RTL --no-diff 自检", "16 陷阱", "1,070", "vm=0、e16(非vdot16)/e32/e64、m2/m4/mf2、vstart=1/4/16（精确触发 mcause=2）", "PASS (16/16)"],
        ["decode-disjoint-v7", "静态译码穷举 + 草案校验", "471 条 / 110,685 对", "—", "VecDecoder 内部 0 重叠 + (funct6, funct3) 与 Zvdot4a8i 草案 0 重叠", "PASS (0 冲突)"],
    ],
    col_widths=[2.30, 1.85, 1.35, 1.05, 4.33, 1.35], font_size=9.3
)
add_card(s7, 0.55, 5.15, 12.23, 1.65, "软硬件协同健壮性与工具链闭环", [
    "• 核内 2 套程序 lock-step difftest 累计提交 88,204 条指令 0 失配（含 480 项自检断言），辅以 105 万次 Verilator RTL 随机等价性 0 失配，彻底验证偏置式 CSA 算术正确性。",
    "• 配套 GNU binutils 2.42 原生汇编/反汇编补丁（binutils-2.42-vdot.diff），实测 objdump -d 可直接解码真实 LLM 二进制内循环。"
], accent=NAVY, body_size=10.6)
add_notes(s7, "我们在最终版emu-finals-v7与nemu-finals-v5.so上跑通了480项普通路径difftest（88204条提交指令0失配）及16项纯净RTL陷阱自检，并完成了GNU binutils 2.42原生汇编反汇编闭环。")

# SLIDE 8: L1 Waveform & RAW
s8 = prs.slides.add_slide(BLANK)
add_header(s8, "L1 微基准：乱序测量校准、RAW 依赖链与 800 连发波形实证", "fence rw,rw + N=200/400/800 线性拟合 (R²=1.000000) × Verilator 波形交叉验证", 8)
s8.shapes.add_picture(str(CHARTS / "fig4_waveform_burst.png"), Inches(0.97), Inches(1.10), width=Inches(11.40))
add_card(s8, 0.55, 5.10, 6.00, 1.75, "L1 稳态吞吐（N=200/400/800，R²=1.000000）", [
    "• 赛题基线（4 指令/轮）：886 / 1686 / 3286 拍 → 精确 4.000 拍/轮",
    "• vdot.vv / vdot16.vv 独立吞吐：270 / 470 / 870 拍 → 精确 1.000 拍/轮（4.00× / 16 MACs/拍）"
], accent=BLUE, body_size=11)
add_card(s8, 6.78, 5.10, 6.00, 1.75, "RAW 依赖链实测与软件隐藏", [
    "• 背靠背 vdot*.acc（写同一 vd）：1464 / 2864 / 5664 拍 → 精确 7.000 拍/条（2 拍 FU + 唤醒写回环路）",
    "• 4 路累加器交错（v3..v6）：隐藏至 1.750 拍/条（7/4），为 GEMV 分块提供理论依据。"
], accent=CORAL, body_size=11)
add_notes(s8, "我们用fence加三点拟合克服了乱序核mcycle噪声，并用800连发波形实证了2拍FU延迟与1条每拍稳态吞吐，同时精确测出RAW依赖链为7.000拍。")

# SLIDE 9: L2 & L3 Charts
s9 = prs.slides.add_slide(BLANK)
add_header(s9, "L2 & L3 多层次实测：强 RVV 基线对比与边缘 LLM 算子闭环", "直面“无累加”瓶颈，用真实 W8A8 Linear GEMV 与 Self-Attention Q·K^T 兑现硬件加速", 9)
s9.shapes.add_picture(str(CHARTS / "fig2_l2_l3_speedup.png"), Inches(0.35), Inches(1.15), width=Inches(12.63))
add_card(s9, 0.55, 5.65, 12.23, 1.22, "全量 emu-finals-v7 统一实测：对称 4 路强 RVV + 8 行 GEMV 消融 + 端到端 W8A8 Transformer 解码层", [
    "• L2 K=1024 新增对称 4 路强 RVV (586 拍)，vdot16.acc (366 拍) 仍领先 1.60×（vs 1 路强 RVV 1.91× / vs 标量 5.70×）；L3 GEMV 8 行消融达 1,407 拍（2.60× RVV / 11.34× 标量）。",
    "• 端到端 W8A8 Transformer 解码层（QKV+KV-Cache+Attn+Wo+SwiGLU+LMHead+Argmax，11,264 MACs+全套非MAC）实测 6,027 拍，领先 4 行强 RVV 1.87× / 标量 3.85×，Next-Token (tok=11) 逐比特一致！"
], accent=CORAL, body_size=9.8)
add_notes(s9, "全部基准统一在emu-finals-v7实测，L2补齐了对称4路强RVV基线，L3不仅GEMV 8行消融达2.60倍/11.34倍，端到端完整Transformer解码层也实现1.87倍/3.85倍实测加速且Next-Token逐比特一致。")

# SLIDE 10: L2 & L3 Table
s10 = prs.slides.add_slide(BLANK)
add_header(s10, "L2 & L3 全量 v7 实测明细：含对称 4 路强 RVV 与端到端 Transformer 层", "100% 实测自 emu-finals-v7，全部经独立标量参考逐元素/逐比特校验 (OK)", 10)
add_table(s10, 0.55, 1.22, 12.23, 4.45,
    ["基准算子", "实现方案 (100% emu-finals-v7)", "周期数 (cyc)", "提交指令数", "有效算力 (MAC/拍)", "相对标量", "相对最优强 RVV"],
    [
        ["L2: K=1024 长内积", "Scalar / 1路强RVV / e16,m2 RVV", "2,085 / 699 / 842", "7,177 / 595 / 489", "0.49 / 1.46 / 1.22", "1.00× / 2.98× / 2.48×", "0.28× / 0.84× / 0.70×"],
        ["L2: K=1024 长内积", "对称 4 路强 RVV (最优 RVV)", "586", "456", "1.75", "3.56×", "1.00×"],
        ["L2: K=1024 长内积", "Ext vdot16.acc (4 路展开)", "366", "360", "2.80", "5.70×", "1.60×"],
        ["L3: LLM GEMV (32×256)", "Scalar RV64I", "15,961", "57,608", "0.51", "1.00×", "0.23×"],
        ["L3: LLM GEMV (32×256)", "4行强 RVV (最优) / e16,m2 RVV", "3,654 / 5,231", "2,952 / 2,832", "2.24 / 1.57", "4.37× / 3.05×", "1.00× / 0.70×"],
        ["L3: LLM GEMV (32×256)", "Ext vdot16.acc (4行 / 8行消融)", "1,623 / 1,407", "2,146 / 1,953", "5.05 / 5.82", "9.83× / 11.34×", "2.25× / 2.60×"],
        ["L3: Attention (32×128)", "4行强 RVV → 4行 / 8行 vdot16.acc", "2,065 → 964 / 838", "1,608 → 1,186 / 1,085", "1.98 → 4.25 / 4.89", "8.69× / 10.00×", "2.14× / 2.46×"],
        ["L3: W8A8 Transformer层", "Scalar → 4行强 RVV (11,264 MACs+非MAC)", "23,178 → 11,287", "91,880 → 16,616", "端到端整层", "1.00× → 2.05×", "0.49× → 1.00×"],
        ["L3: W8A8 Transformer层", "Ext vdot16.acc (8行, tok=11 OK)", "6,027", "14,732", "端到端整层", "3.85×", "1.87×"],
    ],
    col_widths=[2.30, 2.90, 1.70, 1.55, 1.53, 1.15, 1.10], font_size=9.0
)
add_card(s10, 0.55, 5.82, 12.23, 1.03, "指令压缩与整层 Transformer 端到端闭环收益", [
    "• W8A8 GEMV 上 8 行分块将指令数从标量 57,608 条压缩至 1,953 条（29.5×），较 4 行强 RVV 再降 33.8%；完整 Transformer 解码层计入 KV-Cache/Attention/SwiGLU/LMHead/Argmax 后仍达 1.87× RVV / 3.85× 标量。"
], accent=TEAL, body_size=10.3)
add_notes(s10, "表中汇总了emu-finals-v6全量统一实测明细，vdot16.acc 8行分块在GEMV上达5.82 MAC/拍，动态指令相对标量压缩29.5倍、相对强RVV减少33.8%。")

# SLIDE 11: Honest Roofline & 4-row -> 8-row Ablation
s11 = prs.slides.add_slide(BLANK)
add_header(s11, "微架构性能建模：Roofline、RAW 上界与 4→8 行分块消融分析", "4 行实测 5.05 低于 9.14 RAW 上界；8 行消融借 X_vec 摊薄与循环减负升至 5.82 MAC/拍 (+15.4%)", 11)
s11.shapes.add_picture(str(CHARTS / "fig3_roofline_raw.png"), Inches(0.45), Inches(1.22), width=Inches(12.43))
add_card(s11, 0.55, 5.82, 12.23, 1.05, "Roofline 瓶颈假设（L1 热 Cache 计算侧上限，未含片外 DRAM 带宽约束）", [
    "• 4 行实测 5.05 MAC/拍明显低于 4 路 RAW 上界 (9.14)，说明非单纯 RAW 受限；扩至 8 行后周期降 13.3% 主要来自 X_vec 复用摊薄与循环控制开销削减，8 行内层约 17 条向量指令/22 拍 (≈0.77 条/拍)，推测受限于后端向量发射/访存派发节奏。"
], accent=NAVY, body_size=9.9)
add_notes(s11, "右图标出了4路RAW上界9.14 MAC/拍。由于4行实测5.05低于9.14，主导瓶颈并非单纯RAW；8行消融通过X_vec复用摊薄与减少外层循环将吞吐提到5.82 MAC/拍，剩余差距推测来自后端向量发射与访存派发节奏。")

# SLIDE 12: Extensibility
s12 = prs.slides.add_slide(BLANK)
add_header(s12, "扩展应用潜力：更高 SEW、更高 VLEN 与 RVV 标准草案对比", "直击创新性评审要点：其他向量指令 + 更高 SEW + 更高 VLEN 三维落地", 12)
add_card(s12, 0.55, 1.25, 3.88, 5.55, "1. 更高 SEW 与混合精度 AI 场景", [
    "• AI 场景驱动：LLM 激活离群点敏感层（原生单指令 W16A16，配合 vsext.vf2 支持 W8A16）与端侧语音 ASR（Whisper）/ 音频 DSP 需 16-bit 动态范围（受控定点缩放防 int32 溢出）。",
    "• 硬件零新增乘法器：方案 A 隔离赛题 vdot.vv (SEW=8)，vdot16/vdot16.acc 原生多态支持 SEW=16（8×int16→int32），复用同一套主 CSA 树。",
    "• 实测闭环：110 项 SEW=16 专项 difftest（含 -32768*-32768、vl=0/4、tu/mu、8 连 RAW）0 失配通过。"
], accent=TEAL, body_size=10.6)
add_card(s12, 4.72, 1.25, 3.88, 5.55, "2. 更高 VLEN 实验性综合与边界", [
    "• AI 场景梯度：VLEN=128（16 MAC/拍）端侧 → VLEN=256（32 MAC/拍）车载/AI PC → VLEN=512（64 MAC/拍）服务器。",
    "• VLEN=256 综合评估（patches/vlen256-experimental.diff，仅综合未仿真，归约元素随 VLEN 缩放，NEMU 现固定 128b）：面积 129,994 → 139,819 µm² (+7.56% FU，0 新增 DFF)，ltp 58→60 (+2 级)，延迟 1.704 ns (+15.2 ps)。"
], accent=BLUE, body_size=10.1)
add_card(s12, 8.89, 1.25, 3.88, 5.55, "3. 与 RVV Zvdot4a8i / IME 对比", [
    "• 对比 IME：IME 2D Tile 在边缘 batch=1 Decode (M=1) 下利用率跌至 1/M (12.5%–25%)，1D vdot16.acc 保持 100% 满载且零矩阵状态。",
    "• 对比 Zvdot4a8i：行主序 .vv 每行尾需 vredsum（短维 Attention 开销大）；.vx 消尾归约则需 4B VNNI 重排（不适合在线动态 KV-Cache）。vdot16.acc 兼得零重排与零尾归约。",
    "• 编码避让与共存：全家族避让 Zvdot4a8i 槽位（vdot2=0x15），vdot2.vv 验证了同底座仅改路由即可共存。"
], accent=AMBER, body_size=10.4)
add_notes(s12, "针对评审表扩展应用潜力，我们从更高SEW（已硬件通过110项SEW=16 difftest）、更高VLEN参数化CSA扩展、以及与Zvdot4a8i草案的架构定位对比三个维度给出完整落地。")

# SLIDE 13: Reproducibility
s13 = prs.slides.add_slide(BLANK)
add_header(s13, "工程化沉淀与一键可复现开源交付", "非侵入式补丁 + 编译期双开关 + 全流程自动化验证脚本", 13)
add_card(s13, 0.55, 1.25, 5.95, 5.55, "代码补丁与工程规范", [
    "• 香山 RTL 补丁：仅修改 5 个既有文件 + 新增 VdotOpcode.scala + yunsuan 4 行引出 vdFull。",
    "• 编译期双开关（Parameters.scala）：",
    "    - hasVdot=false：零面积开销、译码表自动回落非法指令；",
    "    - hasVdot=true, hasVdotExt=false：纯赛题最小复用版；",
    "    - hasVdot=true, hasVdotExt=true：总决赛 5 指令 + SEW=16 全家族。",
    "• NEMU 补丁：vdot 家族指令 + difftest_load_flash_v2，可直接编译生成参考模型动态库。"
], accent=NAVY, body_size=11.5)
add_card(s13, 6.80, 1.25, 5.98, 5.55, "端到端可复现工具链与证据链", [
    "• 静态检查：scripts/check-decode-disjoint.py（471 条 110,685 对 0 冲突）。",
    "• 功能回归：test_vdot_family_diff_v7 (370 项含 CSA/借位/三源别名) + test_sew16_diff_v5 (110 项) + test_vdot_traps_clean_v5 (16 项)。",
    "• 性能与工具链：L1/L2/L3（含端到端 Transformer 层 bench_l3_llm_block）+ GNU binutils 2.42 原生汇编/反汇编补丁。",
    "• PPA 与翻转率：run_ppa5_buffered.sh（Nangate 45nm 四点演化 + VLEN=256 实测）+ Verilator 操作数隔离翻转率测试台。",
    "• 开源作品仓：github.com/longneonlight / cie2026-niKeZhiWoLengNuan-xiangshan-vdot"
], accent=TEAL, body_size=11.0)
add_notes(s13, "全部补丁、验证套件、L1-L3基准和45nm PPA脚本均已规范化沉淀，并具备hasVdot和hasVdotExt双参数开关，便于香山社区复用。")

# SLIDE 14: Summary
s14 = prs.slides.add_slide(BLANK)
bg14 = s14.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg14.fill.solid(); bg14.fill.fore_color.rgb = NAVY; bg14.line.fill.background()
bar14 = s14.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(5.65), Inches(13.333), Inches(0.08))
bar14.fill.solid(); bar14.fill.fore_color.rgb = TEAL; bar14.line.fill.background()

tb14 = s14.shapes.add_textbox(Inches(0.9), Inches(1.15), Inches(11.5), Inches(0.9))
r14 = tb14.text_frame.paragraphs[0].add_run(); r14.text = "总结：以极简硬件复用，释放边缘 AI 大模型推理潜能"
set_font(r14, size=30, bold=True, color=WHITE)

bullets14 = [
    "1. 微架构极简复用（finals_v7）：零新增乘法器、0 新增 DFF，ltp=58 (+0)、单 FU 仅 +6.19%（Fmax -10.2%）；Verilator 实测 vdot 内部无效翻转 100% 消除（混合 -81.60%）。",
    "2. 验证与工具链闭环：核内 2 套程序 lock-step difftest（88,204 指令 0 失配，480 断言）+ 105 万次 RTL 单元随机 0 失配 + GNU binutils 2.42 原生汇编/反汇编。",
    "3. 边缘 LLM 计算侧实测：GEMV 同 4 行 2.25× / 8 行消融 2.60× 强 RVV；端到端 W8A8 Transformer 解码层 1.87× RVV / 3.85× 标量（L1 热 Cache 上限，逐比特一致）。",
    "4. 面向未来可扩展：方案 A 兼容赛题 vdot.vv，已落地 SEW=16 仿真闭环、VLEN=256 实验性 45nm 综合验证（+7.56% FU）及 (funct6,funct3) 无冲突编码。"
]
tb14b = s14.shapes.add_textbox(Inches(0.95), Inches(2.25), Inches(11.4), Inches(3.1))
tb14b.text_frame.word_wrap = True
for idx, line in enumerate(bullets14):
    p = tb14b.text_frame.paragraphs[0] if idx == 0 else tb14b.text_frame.add_paragraph()
    p.space_before = Pt(10)
    r = p.add_run(); r.text = line
    set_font(r, size=15.5, color=RGBColor(0xE2, 0xE8, 0xF0))

tb14c = s14.shapes.add_textbox(Inches(0.9), Inches(6.05), Inches(11.5), Inches(0.9))
r14c = tb14c.text_frame.paragraphs[0].add_run(); r14c.text = "感谢各位评委老师聆听！敬请批评指正    ｜    团队：你可知我冷暖（陈炯、周振杨）"
set_font(r14c, size=18, bold=True, color=RGBColor(0x7F, 0xDB, 0xCA))
add_notes(s14, "感谢各位评委老师聆听，欢迎提问！")

prs.save(str(OUT_PPTX))
print("Saved finals deck:", OUT_PPTX)
