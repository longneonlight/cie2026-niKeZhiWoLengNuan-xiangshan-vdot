#!/usr/bin/env python3
"""把 CIRCT 生成的 Mgu.sv 里的多维 net 声明拍平，让 Yosys 0.9 能解析。

背景：firtool 会生成 `wire [7:0][15:0] _GEN_15 = {...};` 这种"8 个 16 位元素"的
unpacked/packed 混合声明，Yosys 0.9 在声明处直接报语法错。等价改写成单条向量：
  wire [7:0][15:0]  X   ->  wire [127:0] X
  X[IDX][k]             ->  X[IDX*16 + k]
  X[IDX]   （16 位用法） ->  X[IDX*16 +: 16]
只改声明与索引写法，语义不变。仅用于综合实验，不回写设计。
"""
import re
import sys

DECL = re.compile(r'^(\s*)(wire|reg|logic)\s*\[(\d+):0\]\s*\[(\d+):0\](\s+)(\w+)(\s*=)')
IDX2 = re.compile(r'(\b_GEN_\d+)\[(\w+)\]\[(\d+)\]')


def main(src, dst):
    text = open(src, encoding='utf-8').read()
    widths = {}      # name -> element width
    lines = text.splitlines(keepends=True)
    out = []
    for ln in lines:
        m = DECL.match(ln)
        if m:
            indent, kind, a, b, sp, name, eq = m.groups()
            elems, width = int(a) + 1, int(b) + 1
            widths[name] = width
            ln = f"{indent}{kind} [{elems * width - 1}:0]{sp}{name}{eq}" + ln[m.end():]
        out.append(ln)
    text = ''.join(out)

    # X[IDX][k] -> X[IDX*W + k]
    def two(m):
        name, idx, bit = m.group(1), m.group(2), m.group(3)
        return f"{name}[{idx}*{widths[name]} + {bit}]"
    text = IDX2.sub(two, text)

    # 剩余 X[IDX]（后面不是 '['）-> X[IDX*W +: W]
    def one(m):
        name, idx = m.group(1), m.group(2)
        return f"{name}[{idx}*{widths[name]} +: {widths[name]}]"
    for name, w in widths.items():
        text = re.sub(rf'(\b{name})\[(\w+)\](?!\[)', one, text)

    open(dst, 'w', encoding='utf-8').write(text)
    print(f"flattened {len(widths)} declarations -> {dst}")
    for n, w in widths.items():
        print(f"  {n}: element width {w}")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
