#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从整颗芯片的 VCD 里只抽出 VIMacU 的三根信号，生成一个小 VCD。

用法: python3 extract_signals.py <in.vcd[.gz]> <out.vcd> [起始拍]

输出文件里只有 Vimac.io_in_valid / io_out_valid / outIsVdot 三根线，
时间从 0 开始，打开就是整段窗口，不用再翻层次、不用手动拖。
"""
import sys, gzip, re

src, dst = sys.argv[1], sys.argv[2]
t0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
t1 = int(sys.argv[4]) if len(sys.argv) > 4 else 10**12

WANT = ("io_in_valid", "io_out_valid", "outIsVdot")


def open_text(p):
    return gzip.open(p, "rt", encoding="latin-1") if p.endswith(".gz") else open(p, "rt", encoding="latin-1")


# ---- 头：找到三个信号的 id ----
stack, ids = [], {}
with open_text(src) as f:
    for line in f:
        s = line.strip()
        if s.startswith("$scope"):
            stack.append(s.split()[2])
        elif s.startswith("$upscope"):
            stack and stack.pop()
        elif s.startswith("$var"):
            t = s.split()
            if len(t) >= 5 and stack and stack[-1] == "Vimac" and t[4] in WANT:
                ids[t[3]] = t[4]
        elif s.startswith("$enddefinitions"):
            break

missing = [w for w in WANT if w not in ids.values()]
if missing:
    sys.exit("没找到信号: %s" % ", ".join(missing))

# 反转：name -> id
by_name = {v: k for k, v in ids.items()}

# ---- 写新头 ----
out = open(dst, "w", encoding="latin-1", newline="\n")
out.write("$timescale 1ps $end\n")
out.write("$scope module Vimac $end\n")
for nm in WANT:
    out.write("$var wire 1 %s %s $end\n" % (by_name[nm], nm))
out.write("$upscope $end\n$enddefinitions $end\n")

# ---- 体：只保留这三个 id ----
cur_t = None
first = True
last_val = {}
with open_text(src) as f:
    started = False
    for line in f:
        if not started:
            if line.startswith("$enddefinitions"):
                started = True
            continue
        c = line[0]
        if c == "#":
            t = int(line[1:].strip()) - t0
            if t < 0 or t > (t1 - t0):
                cur_t = None
                continue
            cur_t = t
            out.write("#%d\n" % t)          # 每拍都落一个时间戳，恒定电平也有时间轴
            if first:
                out.write("$dumpvars\n")
                for nm in WANT:
                    i = by_name[nm]
                    v = last_val.get(i, "0")
                    out.write(("%s%s\n" % (v, i)) if v in "01xzXZ" else ("b%s %s\n" % (v, i)))
                first = False
            continue
        if cur_t is None or cur_t < 0:
            continue
        if c in "01xzXZ":
            i = line[1:].strip()
            if i in ids:
                last_val[i] = c
                out.write("%s%s\n" % (c, i))
        elif c in "bB":
            p = line.split()
            if len(p) >= 2 and p[1] in ids:
                last_val[p[1]] = p[0][1:]
                out.write("%s %s\n" % (p[0], p[1]))
        elif c == "#":
            pass
        if len(line) and line[0] == "$" and line.strip() == "$end":
            continue

out.close()
print("写出 %s（%d 字节）" % (dst, __import__("os").path.getsize(dst)))
