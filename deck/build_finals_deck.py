#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build 15-slide CIE 2026 Finals Design-Thinking PPTX (微软雅黑 + Consolas, clean white style)."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

REPO_ROOT = Path(__file__).resolve().parent.parent
CHARTS = REPO_ROOT / "charts"
OUT_PPTX = REPO_ROOT / "deck" / "CIE2026-vdot-你可知我冷暖-总决赛答辩.pptx"
OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)

# Original 15-slide clean academic palette
NAVY    = RGBColor(0x1F, 0x38, 0x64)
ROYAL   = RGBColor(0x2E, 0x53, 0x95)
GREEN   = RGBColor(0x1E, 0x6B, 0x34)
AMBER   = RGBColor(0xB4, 0x53, 0x09)
CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)
INK     = RGBColor(0x26, 0x26, 0x26)
BODY    = RGBColor(0x33, 0x33, 0x33)
MUTED   = RGBColor(0x59, 0x59, 0x59)
LINE    = RGBColor(0xD6, 0xDF, 0xEC)
TINT    = RGBColor(0xF4, 0xF7, 0xFB)
TINT_GN = RGBColor(0xF0, 0xF9, 0xF4)
TINT_RD = RGBColor(0xFD, 0xF2, 0xF2)
TINT_AM = RGBColor(0xFF, 0xFB, 0xEB)
WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
CODE_BG = RGBColor(0xF6, 0xF8, 0xFA)

FONT_CN   = "微软雅黑"
FONT_CODE = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def set_run(r, size=14, bold=False, color=BODY, name=FONT_CN):
    r.font.name = name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text.strip()


def add_chrome(slide, title, page_num, subtitle=None):
    """Clean white header with subtle top accent rule and bottom footer."""
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    top_bar.fill.solid(); top_bar.fill.fore_color.rgb = NAVY
    top_bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.32), Inches(11.2), Inches(0.55))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run(); r.text = title
    set_run(r, size=24, bold=True, color=NAVY)

    if subtitle:
        ts = slide.shapes.add_textbox(Inches(0.65), Inches(0.86), Inches(11.8), Inches(0.32))
        ps = ts.text_frame.paragraphs[0]
        rs = ps.add_run(); rs.text = subtitle
        set_run(rs, size=12.5, color=MUTED)
        rule_y = 1.24
    else:
        rule_y = 0.96

    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(rule_y), Inches(12.03), Inches(0.02))
    rule.fill.solid(); rule.fill.fore_color.rgb = LINE
    rule.line.fill.background()

    # Footer
    fline = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(7.02), Inches(12.03), Inches(0.015))
    fline.fill.solid(); fline.fill.fore_color.rgb = LINE
    fline.line.fill.background()

    ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.08), Inches(10.0), Inches(0.30))
    pf = ft.text_frame.paragraphs[0]
    rf = pf.add_run(); rf.text = "CIE-2026 · 自定义 vdot 指令设计与实现    你可知我冷暖队"
    set_run(rf, size=10, color=MUTED)

    fp = slide.shapes.add_textbox(Inches(11.8), Inches(7.08), Inches(0.88), Inches(0.30))
    pp = fp.text_frame.paragraphs[0]; pp.alignment = PP_ALIGN.RIGHT
    rp = pp.add_run(); rp.text = f"{page_num:02d}"
    set_run(rp, size=11, bold=True, color=NAVY, name=FONT_CODE)


def add_section_slide(part_label, main_title, sub_line, notes):
    s = prs.slides.add_slide(BLANK)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(2.35), Inches(0.14), Inches(2.45))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()

    t1 = s.shapes.add_textbox(Inches(1.35), Inches(2.40), Inches(10.5), Inches(0.55))
    r1 = t1.text_frame.paragraphs[0].add_run(); r1.text = part_label
    set_run(r1, size=18, bold=True, color=ROYAL)

    t2 = s.shapes.add_textbox(Inches(1.35), Inches(3.05), Inches(10.8), Inches(0.95))
    r2 = t2.text_frame.paragraphs[0].add_run(); r2.text = main_title
    set_run(r2, size=34, bold=True, color=NAVY)

    t3 = s.shapes.add_textbox(Inches(1.35), Inches(4.15), Inches(10.5), Inches(0.65))
    tf3 = t3.text_frame; tf3.word_wrap = True
    r3 = tf3.paragraphs[0].add_run(); r3.text = sub_line
    set_run(r3, size=15, color=MUTED)

    add_notes(s, notes)
    return s


def add_box(slide, x, y, w, h, title, bullets, accent=NAVY, bg=TINT, title_sz=15, body_sz=13, code_lines=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = bg
    shp.line.color.rgb = LINE; shp.line.width = Pt(1)

    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.12), Inches(0.08), Inches(h - 0.24))
    stripe.fill.solid(); stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.22), Inches(y + 0.14), Inches(w - 0.34), Inches(h - 0.24))
    tf = tb.text_frame; tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run(); r0.text = title
    set_run(r0, size=title_sz, bold=True, color=accent)

    for b in bullets:
        p = tf.add_paragraph(); p.space_before = Pt(6)
        r = p.add_run(); r.text = b
        set_run(r, size=body_sz, color=BODY)

    if code_lines:
        for cl in code_lines:
            p = tf.add_paragraph(); p.space_before = Pt(4)
            r = p.add_run(); r.text = cl
            set_run(r, size=11.5, color=INK, name=FONT_CODE)


def add_code_panel(slide, x, y, w, h, title, lines, accent=ROYAL):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = CODE_BG
    shp.line.color.rgb = LINE; shp.line.width = Pt(1)

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.12), Inches(w - 0.36), Inches(h - 0.22))
    tf = tb.text_frame; tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run(); r0.text = title
    set_run(r0, size=12.5, bold=True, color=accent)
    for ln in lines:
        p = tf.add_paragraph(); p.space_before = Pt(3)
        r = p.add_run(); r.text = ln
        set_run(r, size=11.5, color=INK, name=FONT_CODE)


def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_sz=11.5):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(cw)
    for j, htxt in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = htxt
        set_run(r, size=font_sz, bold=True, color=WHITE)
    for i, row in enumerate(rows):
        is_hl = (i == len(rows) - 1 and any("finals_v8" in str(c) or "v8" in str(c) for c in row))
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = TINT_GN if is_hl else (TINT if i % 2 == 1 else WHITE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run(); r.text = str(val)
            set_run(r, size=font_sz, bold=is_hl or j == 0, color=GREEN if is_hl else BODY)


# ==============================================================================
# P01: Cover
# ==============================================================================
s1 = prs.slides.add_slide(BLANK)
top = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
top.fill.solid(); top.fill.fore_color.rgb = NAVY; top.line.fill.background()

left = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(1.85), Inches(0.12), Inches(3.55))
left.fill.solid(); left.fill.fore_color.rgb = ROYAL; left.line.fill.background()

tb = s1.shapes.add_textbox(Inches(1.35), Inches(1.88), Inches(10.8), Inches(0.45))
r = tb.text_frame.paragraphs[0].add_run()
r.text = "2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 香山社区赛道总决赛"
set_run(r, size=16, bold=True, color=ROYAL)

tb2 = s1.shapes.add_textbox(Inches(1.35), Inches(2.50), Inches(11.0), Inches(1.30))
tf2 = tb2.text_frame; tf2.word_wrap = True
r2 = tf2.paragraphs[0].add_run(); r2.text = "自定义 vdot 指令设计与实现"
set_run(r2, size=40, bold=True, color=NAVY)
p2b = tf2.add_paragraph(); p2b.space_before = Pt(10)
r2b = p2b.add_run(); r2b.text = "基于“香山”昆明湖 V2 处理器架构的零新乘法器复用与总决赛演进"
set_run(r2b, size=18, color=MUTED)

tb3 = s1.shapes.add_textbox(Inches(1.35), Inches(4.55), Inches(10.5), Inches(1.05))
tf3 = tb3.text_frame; tf3.word_wrap = True
r3a = tf3.paragraphs[0].add_run(); r3a.text = "参赛团队：你可知我冷暖（武汉大学）"
set_run(r3a, size=16, bold=True, color=INK)
p3b = tf3.add_paragraph(); p3b.space_before = Pt(6)
r3b = p3b.add_run(); r3b.text = "团队成员：陈炯、周振杨    ｜    交付版本：finals-v9.0-final"
set_run(r3b, size=14, color=MUTED)

add_notes(s1, """
各位评委老师好，我们是武汉大学「你可知我冷暖」队。今天向大家汇报我们在香山昆明湖 V2 上设计并实现自定义 vdot 指令的完整解题思路：从最初怎么拆题定编码，到第一版走过的弯路和踩过的真实工程大坑，再到最后如何不加一颗乘法器、不加一个触发器完成复用架构与总决赛优化。
""")

# ==============================================================================
# P02: Part 1 Divider
# ==============================================================================
add_section_slide(
    "第一部分",
    "理解题意，定语义和编码",
    "先搞清赛题给了哪些硬约束、留了哪些设计空间，再决定指令长什么样、落进香山的哪条流水线。",
    "第一部分我们先讲怎么拆解题意，定清楚指令语义、非法条件和编码权衡。"
)

# ==============================================================================
# P03: Understand the Problem
# ==============================================================================
s3 = prs.slides.add_slide(BLANK)
add_chrome(s3, "理解题意：把赛题伪代码拆成硬件硬约束", 3,
           "核心目标：复用香山昆明湖 V2 现有向量实现，在 OP-V / OPMVV 下扩展 vdot.vv")

add_box(s3, 0.65, 1.48, 6.25, 5.25, "赛题 vdot.vv 语义的 5 条硬约束", [
    "1. 固定 8 组 int8 输入：取 vs1、vs2 低 64 位（8 字节），按有符号 8 位补码解释，不看 vl / vta / vma。",
    "2. 精确 16 位乘积再扩 32 位：8 路 int8×int8 得 16 位精确补码，再符号扩展到 32 位求和，与“先扩 32 位再乘”数值等价但硬件省得多。",
    "3. 结果写低 32 位、高 96 位清零：整寄存器写回 vd[31:0]，vd[127:32] 强制清零；模 2³² 回绕、不饱和（vxsat=0）。",
    "4. 四条非法配置直接报异常：vm=0、vsew≠e8、vlmul≠m1、vstart≠0 必须触发非法指令（mcause=2）。",
    "5. 落点选择：阶段一拆过 vadd.vv（OPIVV → VIAluFix，1 拍）；点积是乘加，天然归 OPMVV（funct3=010）→ 复用 VIMacU（2 拍）。",
], accent=NAVY, bg=TINT, body_sz=13)

add_code_panel(s3, 7.15, 1.48, 5.53, 2.55, "赛题语义模型（SEW=8, VLEN=128）", [
    "a[i] = int8(vs1.byte[i])       // i = 0..7",
    "b[i] = int8(vs2.byte[i])       // signed 8-bit",
    "p[i] = a[i] * b[i]             // exact int16 [-16256, 16384]",
    "acc  = sum_{i=0..7} sext32(p[i])",
    "vd[31:0]   = acc               // mod 2^32, vxsat = 0",
    "vd[127:32] = 0                 // upper 96 bits zeroed",
], accent=ROYAL)

add_box(s3, 7.15, 4.25, 5.53, 2.48, "和 RVV 0.7.1 同名指令的区别（防踩概念坑）", [
    "• RVV 0.7.1 的 vdot.vv 是逐元素 EDIV 子元素归约、支持掩码和 vstart，RVV 1.0 已移除。",
    "• 本题是整寄存器 8→1 归约、只写 vd[0]、高位清零、禁用掩码与 vstart，更贴近边缘 AI 点积内核。",
], accent=AMBER, bg=TINT_AM, body_sz=12.5)

add_notes(s3, """
拆题时我们先把伪代码拆成 5 条硬约束：固定 8 组 int8、16 位精确乘积再符号扩展累加、写低 32 位且高 96 位清零、4 条非法条件必须报异常。结合阶段一分析 vadd.vv 的经验，我们确定它应该落在 OPMVV 子类、进入 VIMacU 执行，而不是走 VIAluFix。
""")

# ==============================================================================
# P04: Design Trade-off — SEW & Element Count & VLEN
# ==============================================================================
s4 = prs.slides.add_slide(BLANK)
add_chrome(s4, "设计权衡：SEW、元素数与 VLEN 要不要扩展？", 4,
           "从预赛“锁死 8 组保复用”，演进到总决赛“双开关隔离 + 零新乘法器五指令家族”")

add_box(s4, 0.65, 1.48, 5.85, 5.25, "预赛阶段：为什么先严格锁死 SEW=8、8 组？", [
    "• 刚开始我们专门讨论过：要不要让 SEW 可变、元素数从 8 组扩成 16 组？",
    "• 当时的判断是：先严格按赛题伪代码锁死 SEW=8 / 固定 8 组，因为盲目扩展会打乱对香山现有 VIMac64b 阵列的复用，增加译码、异常和回归风险。",
    "• 这个克制让我们在第一阶段、第二阶段快速跑通了最小复用闭环，守住了“不加乘法器”的底线。",
], accent=ROYAL, bg=TINT, body_sz=13)

add_box(s4, 6.80, 1.48, 5.88, 5.25, "总决赛阶段：如何不破坏复用、把算力吃满？", [
    "• 回头看 VIMacU（2 颗 VIMac64b）：128 位一拍能算 16 路 int8 或 8 路 int16，只算 8 路等于闲置了一半乘法器；而且长内积每次都要外部 vadd 累加。",
    "• 解法：用编译期双开关 hasVdot / hasVdotExt 严格隔离——标准 vdot.vv 保持 100% 原语义，打开扩展后在同一套复用阵列上长出 5 条家族指令：",
    "  – vdot.acc.vv：省掉外部累加；vdot16 / vdot16.acc：吃满 16×int8 或 8×int16（SEW=16 适配 Attention/残差）；vdot2.vv：一拍出两路独立点积。",
    "• 同时把树宽参数化为 hiW = 16 + log₂(nLow)，向下到 VLEN=64（1 颗 VIMac64b 满载 8×int8）、向上到 VLEN=256（4 颗阵列）都能直接出真 RTL。",
], accent=GREEN, bg=TINT_GN, body_sz=12.5)

add_notes(s4, """
这一页讲我们的核心设计权衡。预赛时我们很克制，先锁死 SEW=8 和 8 组元素，优先保住对 VIMacU 的复用。到了总决赛，我们发现 VLEN=128 下两颗 VIMac64b 有一半算力闲着，于是用 hasVdot 和 hasVdotExt 两个编译期开关严格隔离：不改赛题 vdot.vv 一丁点语义，却在同一套乘法阵列上扩展出了累加、满载 16 路、SEW=16 以及双路点积，还把 VLEN 做成了 64/128/256 参数化。
""")

# ==============================================================================
# P05: Part 2 Divider
# ==============================================================================
add_section_slide(
    "第二部分",
    "第一版弯路与踩过的真实大坑",
    "硬件设计很少一次做对：先讲我们为什么推翻了第一版独立单元，再讲编码、协同仿真和乱序计时的三个真实排错。",
    "第二部分讲我们在工程实现里走过的弯路和踩过的三个大坑，每一处坑都直接推动了后面架构的定型。"
)

# ==============================================================================
# P06: V1 Detour
# ==============================================================================
s6 = prs.slides.add_slide(BLANK)
add_chrome(s6, "第一版弯路：不复用主通路，另写一个独立单元", 6,
           "最早为了“逻辑干净、不碰旧代码”，单独写了一个 VDotU；跑完之后果断推翻重做")

add_box(s6, 0.65, 1.50, 5.80, 4.95, "当时为什么这么写？", [
    "• 刚接触香山庞大的向量后端，怕改 VIMacU 影响既有 466 条标准 RVV 指令。",
    "• 自己写一个独立模块最省心：8 个 8×8 乘法器 + 一棵加法树，输入 vs1/vs2，输出 vd。",
    "• 功能确实很快调通了，但冷静一对照赛题和芯片开销，发现走歪了。",
], accent=AMBER, bg=TINT_AM, body_sz=13.5)

add_box(s6, 6.80, 1.50, 5.88, 4.95, "为什么必须推翻重做？", [
    "1. 重复造乘法器：香山 VIMacU 里本来就躺着两颗现成的 Booth-Radix4 + Wallace 乘法阵列，另写一份纯属面积浪费。",
    "2. 后端接口膨胀：独立单元意味着要改发射队列、写回仲裁、旁路网络，侵入面反而比复用 VIMacU 更大。",
    "3. 偏离赛题核心要求：赛题明确要求“复用香山昆明湖 V2 现有的向量实现”，高水平做法应当是用极小增量撬动既有数据通路。",
    "→ 结论：放弃独立单元，彻底转向 VIMacU 复用路线。",
], accent=CRIMSON, bg=TINT_RD, body_sz=13)

add_notes(s6, """
我们的第一版其实走了弯路：当时怕改坏香山原有指令，自己另写了一个独立单元。虽然很快出结果，但一算账发现多造了乘法器、还要动发射和写回仲裁，也违背了赛题“复用现有向量实现”的核心要求。所以我们果断推翻第一版，全面转向 VIMacU 复用。
""")

# ==============================================================================
# P07: Pitfall 1 — Encoding Conflict
# ==============================================================================
s7 = prs.slides.add_slide(BLANK)
add_chrome(s7, "踩坑 1：编码重复（0xC220A1D7 撞上 vwaddu.vv）", 7,
           "只搜译码表符号名看不出冲突；最终靠“反汇编 + 471 条 110,685 对穷举证明”彻底锁死")

add_box(s7, 0.65, 1.48, 5.85, 5.25, "怎么踩进去的？", [
    "• 第一版选了 funct6 = 110000（0xC220A1D7），因为我们在 VecDecoder.scala 里搜 110000 没搜到，就以为空着。",
    "• 实际上 VecDecoder 只写符号名 VWADDU_VV，真正的 32 位位串藏在 rocket-chip/Instructions.scala 里。",
    "• 强行把 VDOT_VV 插在前面后，译码走 vdot，但加宽指令的 vd 偶数对齐检查仍按 vwaddu.vv 触发——测试用 vd=v3 直接报 mcause=2 非法指令！",
], accent=CRIMSON, bg=TINT_RD, body_sz=13)

add_code_panel(s7, 6.80, 1.48, 5.88, 2.35, "反汇编器一照就现形", [
    "0xC220A1D7  -->  vwaddu.vv v3, v2, v1   # 已被 RVV 1.0 占用！",
    "0xFA20A1D7  -->  (无助记符)             # 空槽，选为 vdot.vv",
    "",
    "# 备注：vwmaccus.vx 同为 funct6=111110，但 funct3=110 ≠ 010，不冲突",
], accent=NAVY)

add_box(s7, 6.80, 4.05, 5.88, 2.68, "根治办法：自动化互斥证明", [
    "• 制定三重硬约束：反汇编为空 + 香山译码表为空 + NEMU vopmvv 表为空。",
    "• 编写 scripts/check-decode-disjoint.py，自动对 VecDecoder 全部 471 条指令（110,685 对）做逐位互斥检查 → 0 冲突。",
    "• 同步与未批准草案 Zvdot4a8i v0.7（0x28/0x2A/0x2C）交叉核验 → 0 重叠。",
], accent=GREEN, bg=TINT_GN, body_sz=12.5)

add_notes(s7, """
第一个真实大坑是编码冲突。最初只搜 VecDecoder 没搜到 110000，结果 0xC220A1D7 撞上了标准指令 vwaddu.vv，导致 vd=v3 莫名触发加宽偶数寄存器检查。后来我们改用反汇编器加自动化脚本，把香山 471 条指令两两组合 110,685 对全部做完互斥证明，并与 Zvdot4a8i 草案交叉校验，才把 5 条指令的编码彻底定死。
""")

# ==============================================================================
# P08: Pitfall 2 — Co-sim & OoO Hazards
# ==============================================================================
s8 = prs.slides.add_slide(BLANK)
add_chrome(s8, "踩坑 2：协同仿真跑不起来 & 乱序核重命名暗坑", 8,
           "这三个坑不在算术公式里，全藏在香山 + NEMU 的系统集成与乱序后端细节里")

add_box(s8, 0.65, 1.50, 3.82, 5.20, "坑 A：启动即 DiffTest 失配", [
    "• 现象：还没跑到 vdot，刚启动就报 PC/寄存器失配。",
    "• 根因：香山仿真器优先调用 difftest_load_flash_v2 传内存字节，原版 NEMU 只有 v1（传文件路径），拿不到文件就退回默认预设 Flash。",
    "• 修法：给 NEMU 补齐 difftest_load_flash_v2（flash.c +22 行、ref.c +12 行）并保留 v1 回退。",
], accent=ROYAL, bg=TINT, body_sz=12.5)

add_box(s8, 4.75, 1.50, 3.82, 5.20, "坑 B：非法陷阱同步差异", [
    "• 现象：测 vm=0 等非法指令时，RTL 正确进 mcause=2，但 DiffTest 报错退出。",
    "• 根因：香山与 NEMU 在异常陷入时对 mcause/mepc/mtval 及部分自定义 CSR（如 mnstatus）存在框架级同步差异（普通 ecall 亦然）。",
    "• 修法：正常路径 100% 走严格锁步 DiffTest（88,199 条指令 0 错）；16 项非法陷阱在纯净 RTL 下独立自检 mcause=2 全通过。",
], accent=AMBER, bg=TINT_AM, body_sz=12.5)

add_box(s8, 8.85, 1.50, 3.82, 5.20, "坑 C：累加指令丢旧 vd", [
    "• 现象：扩展 vdot.acc.vv 时，只在 VecDecoder 把 vdRen 设成 T，结果乱序执行下旧 vd 偶尔读错。",
    "• 根因：昆明湖乱序重命名不仅看 vdRen，还要求在 DecodeUnit.isDependOldVd 注册该指令类型，否则不会建立旧物理寄存器依赖！",
    "• 修法：非累加指令置 vdRen=F 消除假依赖；累加指令双处注册，8 连 RAW 与三源别名（vd==vs1==vs2）全过。",
], accent=CRIMSON, bg=TINT_RD, body_sz=12.5)

add_notes(s8, """
第二个大坑是系统集成和乱序核细节。我们在三个地方卡过：第一是 NEMU 缺 difftest_load_flash_v2 导致两边启动内容就不一样；第二是异常陷入时 DiffTest 框架本身的 CSR 同步差异，我们把正常路径锁步和 16 项陷阱自检分清口径；第三是最隐蔽的乱序重命名坑——vdot.acc 只设 vdRen=T 还不够，必须在 DecodeUnit.isDependOldVd 里同步注册，否则旧 vd 会丢。
""")

# ==============================================================================
# P09: Pitfall 3 — mcycle on OoO CPU
# ==============================================================================
s9 = prs.slides.add_slide(BLANK)
add_chrome(s9, "踩坑 3：乱序处理器上的 mcycle 表现与正确测法", 9,
           "在昆明湖乱序核上，“两条 csrr 夹一条指令”测出的数字不可信")

add_box(s9, 0.65, 1.48, 5.85, 5.22, "早期误区 vs 正确测法（多点斜率法）", [
    "• 早期用两条 csrr mcycle 夹住单条指令，测出 baseline 11 拍、vdot 1 拍——这组数我们自己推翻了，因为乱序核上 csrr 夹不住前序向量发射与排空。",
    "• 改用“前后 fence rw,rw + 展开 N = 0 / 200 / 400 / 800”三点线性回归：",
    "  – 不能减空块（N=0 仅 ~93 拍，而拟合截距 ~150 拍，差值 ~60 拍是尾部排空钱）；",
    "  – 取 (200, 400, 800) 斜率作为稳态每轮周期，实测两侧 R² = 1.000000：",
    "    • Baseline（4 指令参考环）：4.000 拍/轮",
    "    • vdot.vv（单指令）：1.000 拍/轮 → 精确 4.00×",
    "• 同时用 800 条连续突发波形交叉印证：io_in_valid 高 800 拍、io_out_valid 高 800 拍、收发恒差 2 拍。",
], accent=NAVY, bg=TINT, body_sz=12.5)

fig4 = CHARTS / "fig4_waveform_burst.png"
if fig4.exists():
    s9.shapes.add_picture(str(fig4), Inches(6.75), Inches(1.52), width=Inches(5.93))
    cap = s9.shapes.add_textbox(Inches(6.75), Inches(6.18), Inches(5.93), Inches(0.55))
    tfc = cap.text_frame; tfc.word_wrap = True
    rc = tfc.paragraphs[0].add_run()
    rc.text = "图：800 条连续 vdot.vv 突发波形实测（evidence/wave-vdot-full-burst.txt）：吞吐严格 1.000 条/拍，延迟严格 2 拍。"
    set_run(rc, size=10.5, color=MUTED)

add_notes(s9, """
第三个大坑是怎么在乱序核上诚实测性能。早期用两条 csrr 夹一条指令测出 11 拍比 1 拍，后来发现那是乱序排空造成的假象，果断弃用。我们改用 fence 夹住 200、400、800 次展开做线性回归，R 平方达到 1.000000，算出稳态 4.000 拍对比 1.000 拍；同时抓了 800 条连续突发波形，验证 io_in_valid 到 io_out_valid 严格 2 拍延迟、1 条每拍吞吐。
""")

# ==============================================================================
# P10: Part 3 Divider
# ==============================================================================
add_section_slide(
    "第三部分",
    "复用架构与总决赛最终优化（v2 → v7 → v8）",
    "零新乘法器 + Baugh-Wooley 19b 偏置 CSA + OpenSTA 驱动的 vdFull 直出旁路，以及最终验证与实测收口。",
    "第三部分讲我们最终的复用微架构，尤其是总决赛阶段怎么用 OpenSTA 找出一处隐藏的时序瓶颈并一刀切掉，最后给出验证和实测闭环。"
)

# ==============================================================================
# P11: Reuse Microarchitecture
# ==============================================================================
s11 = prs.slides.add_slide(BLANK)
add_chrome(s11, "复用后的核心设计思路：三零复用 + 偏置 CSA + 操作数隔离", 11,
           "新增 0 颗乘法器、0 个触发器、0 级流水，复用 VIMacU 既有 2 颗 VIMac64b 阵列")

add_box(s11, 0.65, 1.48, 5.55, 5.25, "四项关键数据通路设计", [
    "1. 复用既有 Booth + Wallace 阵列：通过 VdotOpcode 低 3 位空闲编码 111 让 VIMac64b 走普通乘法分支，S0/S1 零改动，保持 2 拍固定延迟。",
    "2. 共享主 32b 3:2 CSA 树：低半区 8×16b 与 SEW=16 8×32b 复用同一棵主树，oldVd 直接并入首轮压缩（9→6），不增加主路径级数。",
    "3. Baugh-Wooley 19b 偏置高半区：高半区乘积翻转符号位（等价 +2¹⁵），8 项最大和 393,216 < 2¹⁹ 零溢出；省去高 13 位符号树，−2¹⁸ 常数偏置由并行 14b 减法器 accHiDec 折叠。",
    "4. 操作数隔离门控：常规 RVV 下归约树输入清零，100% 消除无效翻转，10% vdot 混合流量净降 78.82%（OUT_DIFF=0）。",
], accent=NAVY, bg=TINT, body_sz=12.2)

fig1 = CHARTS / "fig1_vimacu_arch.png"
if fig1.exists():
    s11.shapes.add_picture(str(fig1), Inches(6.40), Inches(1.52), width=Inches(6.28))

add_notes(s11, """
这一页是最终复用架构的核心。我们在 S0 和 S1 阶段完全复用两颗 VIMac64b，只靠 VdotOpcode 低三位空闲编码 111 走普通乘法；在 S2 阶段用一棵共享主 32 位 CSA 树处理低半区和 SEW=16，高半区用 Baugh-Wooley 符号翻转做成 19 位无符号偏置树，省掉 13 位符号扩展；所有归约树入口都加了操作数隔离，常规 RVV 下翻转归零。
""")

# ==============================================================================
# P12: Critical Cut — vdFull(63,0) Bypass
# ==============================================================================
s12 = prs.slides.add_slide(BLANK)
add_chrome(s12, "总决赛关键一刀：OpenSTA 定位 S2 瓶颈与 vdFull 直出", 12,
           "用静态时序分析揪出“看不见的串行舍入链”，4 行只读引出让 S2 延迟直降 24.7%")

add_box(s12, 0.65, 1.48, 5.85, 5.25, "v7 的隐藏瓶颈：为什么 Fmax 掉了 10.2%？", [
    "• 在 v7 版里，通用逻辑深度明明还是 58 级，但 45nm ABC 综合后延迟多了 11.4%，跑 OpenSTA 2.0.17 一查，S2 关键路径竟然高达 3.034 ns（落在 res[31]）！",
    "• 追着网表往回找，发现了根因：低半区我们原本从 VIMac64b.io.vd 取乘积——io.vd 后面串了一整条定点数舍入/饱和进位链（Adder_chain_rnd / vdFixP），而 vdot 根本不需要舍入！",
    "• 之前我们只在 VIMacU 外面做优化，没看到乘积在进入 CSA 之前就已经多绕了一圈。",
], accent=CRIMSON, bg=TINT_RD, body_sz=13)

add_box(s12, 6.80, 1.48, 5.88, 2.75, "v8 的最小外科手术（YunSuan 仅 +4 行）", [
    "• 在 YunSuan/VIMac64b.scala 只读引出 S2 寄存器 io.vdFull := walOut（完全不改既有乘法与舍入逻辑）。",
    "• VIMacU 低半区直接从 io.vdFull(63,0) 抽头，彻底绕开舍入进位链。",
], accent=GREEN, bg=TINT_GN, body_sz=13)

add_table(s12, 6.80, 4.42, 5.88, 2.30,
          ["指标（单 VIMacU，45nm）", "finals_v7（旧 io.vd）", "finals_v8（vdFull 直出）", "变化"],
          [
              ["OpenSTA S2 关键路径", "3.034 ns (res[31])", "2.286 ns (res[63])", "-24.7%"],
              ["ABC 综合延迟", "1.689 ns (+11.4%)", "1.569 ns (+3.44%)", "-7.1%"],
              ["45nm 单元面积", "86,364.6 µm² (+6.19%)", "85,082.8 µm² (+4.62%)", "-1,282 µm²"],
          ],
          col_widths=[1.85, 1.55, 1.63, 0.85], font_sz=10.5)

add_notes(s12, """
这是总决赛阶段最有工程含金量的一刀。v7 版虽然逻辑深度没加，但 OpenSTA 报出 S2 路径高达 3.034 纳秒。追进网表发现低半区从 io.vd 抽头，意外经过了定点舍入进位链。我们在 YunSuan 里只加了 4 行只读引出 io.vdFull := walOut 绕开舍入链，OpenSTA 延迟直接降了 24.7% 回到与原版同位的 res[63]，面积反而还省了 1,282 平方微米。
""")

# ==============================================================================
# P13: Evolution & Cost Accounting
# ==============================================================================
s13 = prs.slides.add_slide(BLANK)
add_chrome(s13, "架构演进与代价核算：从独立单元到 finals_v8", 13,
           "同口径 Nangate 45nm 单 VIMacU 综合（perfVec 裁剪，1,840 时序单元，非后端签核）")

add_table(s13, 0.65, 1.50, 6.15, 2.55,
          ["版本演进", "新增乘法器/DFF", "45nm 面积增量", "ltp", "OpenSTA S2"],
          [
              ["V1 独立单元（已弃）", "+8 乘法器", "重复阵列（高）", "—", "—"],
              ["Baseline（原版）", "0 / 0", "基准 (81,328 µm²)", "58", "2.157 ns"],
              ["Contest-Min (仅 vdot)", "0 / 0", "+1.46%", "58", "2.875 ns"],
              ["finals_v7 (旧 io.vd)", "0 / 0", "+6.19%", "58", "3.034 ns"],
              ["finals_v8 (vdFull 直出)", "0 / 0", "+4.62%", "58", "2.286 ns"],
          ],
          col_widths=[1.95, 1.15, 1.45, 0.55, 1.05], font_sz=10.5)

add_box(s13, 0.65, 4.28, 6.15, 2.45, "为什么这笔硬件账划算？", [
    "• 核心赛题最小配置仅 +1.46% 单 FU 面积；升级到完整 5 指令家族 + SEW=16 后，finals_v8 总增量仅 +4.62%（约 +3,755 µm²）。",
    "• 0 新增乘法器、0 新增触发器、通用深度恒为 58 级，不改变香山向量执行单元的 2 拍固定流水节拍。",
], accent=NAVY, bg=TINT, body_sz=12.5)

fig5 = CHARTS / "fig5_ppa_45nm.png"
if fig5.exists():
    s13.shapes.add_picture(str(fig5), Inches(7.00), Inches(1.50), width=Inches(5.68))

add_notes(s13, """
回顾四个版本的演进账本：从最初另写乘法器的独立单元，到最小复用加 1.46% 面积，再到五指令家族 v7 和最终 vdFull 直出的 v8，总面积增量收敛在单 VIMacU 的 +4.62%，0 新增乘法器、0 新增触发器、58 级逻辑深度不变，而 OpenSTA 时序几乎追平了原版。
""")

# ==============================================================================
# P14: Verification & Real-Workload Evidence (Concise Wrap-up)
# ==============================================================================
s14 = prs.slides.add_slide(BLANK)
add_chrome(s14, "核心验证闭环与端到端实测佐证", 14,
           "用完整 DefaultConfig 全核仿真、形式化证明与三档 VLEN 实测，为上述设计思路兜底")

add_box(s14, 0.65, 1.48, 5.88, 2.45, "1. 四层验证闭环（0 失配）", [
    "• 静态译码：471 条（110,685 对）互斥 0 冲突 + Zvdot4a8i 0 重叠。",
    "• 形式化：Z3 算术数据通路模型 12/12 UNSAT + 2/2 故障注入 SAT。",
    "• 全核锁步：DefaultConfig 下 88,199 条提交指令（480 断言）0 失配 + 16/16 非法陷阱通过。",
], accent=NAVY, bg=TINT, body_sz=12)

add_box(s14, 6.80, 1.48, 5.88, 2.45, "2. 多级算子与访存墙实测", [
    "• L1 峰值：4.00×（1.000 vs 4.000 拍/轮）；7 拍 RAW 由 4 路交错藏至 1.750 拍。",
    "• L2 长内积（K=1024）：vs 对称 4 路强 RVV 提速 1.60×（vs 标量 5.70×）。",
    "• GEMV 4KB→128KB：2.12× → 2.66×（跨 64KB L1D 后 4 行分块反超 8 行）。",
], accent=ROYAL, bg=TINT, body_sz=12)

add_box(s14, 0.65, 4.18, 5.88, 2.52, "3. 真实 5 层边缘 LLM（stories260K）", [
    "• 预训练 Llama2 架构（dim=64, 5 层, W8A8 量化），真实权重整网推理生成 “ Once upon”。",
    "• 相对强 4 路 RVV 基线：同 4 行分块 1.77×（562,401 → 317,060 拍），8 行 2.02×。",
    "• 末步 512 维 logits 与黄金参考逐比特一致（注：验证用小型整网，非生产级大模型）。",
], accent=GREEN, bg=TINT_GN, body_sz=12)

add_box(s14, 6.80, 4.18, 5.88, 2.52, "4. VLEN=64 / 128 / 256 双向实测缩放", [
    "• 同一套参数化 RTL 生成 VLEN=64（1 阵列下界）/ 128（2 阵列）/ 256（4 阵列）真硬件。",
    "• 三档各跑 105 万次 Verilator 随机（合计 315 万次）→ 全部 0 失配。",
    "• 45nm 面积增量稳定在 +4.01% / +4.62% / +4.15%，通用逻辑深度恒为 58 级（+0 级）。",
], accent=AMBER, bg=TINT_AM, body_sz=12)

add_notes(s14, """
最后用一页收口我们的验证和实测证据：译码互斥、Z3 形式化、全核 8.8 万条锁步 DiffTest 和 16 项陷阱全部通过；性能上从 L1 的 4 倍、L2 强 RVV 的 1.6 倍、跨 128KB 访存墙的 2.66 倍，一直做到真实 5 层 stories260K 整网的 1.77 到 2.02 倍且 logits 逐比特一致；同时实测打通了 VLEN 64、128、256 三档，315 万次随机 0 错，面积增量都稳在 4% 到 4.6%。
""")

# ==============================================================================
# P15: Thank You
# ==============================================================================
s15 = prs.slides.add_slide(BLANK)
top15 = s15.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
top15.fill.solid(); top15.fill.fore_color.rgb = NAVY; top15.line.fill.background()

tb15 = s15.shapes.add_textbox(Inches(1.0), Inches(2.55), Inches(11.333), Inches(1.2))
p15 = tb15.text_frame.paragraphs[0]; p15.alignment = PP_ALIGN.CENTER
r15 = p15.add_run(); r15.text = "谢谢各位评委老师！"
set_run(r15, size=40, bold=True, color=NAVY)

tb15b = s15.shapes.add_textbox(Inches(1.0), Inches(3.85), Inches(11.333), Inches(1.2))
tf15b = tb15b.text_frame
p15b = tf15b.paragraphs[0]; p15b.alignment = PP_ALIGN.CENTER
r15b = p15b.add_run(); r15b.text = "敬请批评指正 · 欢迎交流提问"
set_run(r15b, size=18, color=ROYAL)

p15c = tf15b.add_paragraph(); p15c.alignment = PP_ALIGN.CENTER; p15c.space_before = Pt(18)
r15c = p15c.add_run(); r15c.text = "团队：你可知我冷暖（武汉大学 · 陈炯、周振杨）  ｜  github.com/longneonlight/cie2026-niKeZhiWoLengNuan-xiangshan-vdot"
set_run(r15c, size=12, color=MUTED, name=FONT_CN)

add_notes(s15, "以上是我们的全部汇报，谢谢各位评委老师，欢迎提问！")

prs.save(str(OUT_PPTX))
print(f"Saved 15-slide PPTX -> {OUT_PPTX} ({OUT_PPTX.stat().st_size} bytes)")
