#!/usr/bin/env python3
"""从 Verilator VCD 逐拍统计 VIMacU 的 in_valid / out_valid / outIsVdot。

用法: python vcd_burst.py <wave.vcd.gz> <out.txt>
只关心 Vimac 相关 scope 里的三个 1 bit 信号, 因此先扫 header 拿 id,
再扫 body 只处理这三个 id, 不建全量信号表。
"""
import gzip, sys, re
from collections import Counter

src, dst = sys.argv[1], sys.argv[2]

# ---------- pass 1: header ----------
scope_stack = []
want = {}          # id -> full path name
scope_count = 0
var_count = 0
text_head = []
with gzip.open(src, 'rt', encoding='latin-1') as f:
    for line in f:
        s = line.strip()
        if s.startswith('$scope'):
            scope_count += 1
            scope_stack.append(s.split()[2] if len(s.split()) > 2 else '?')
        elif s.startswith('$upscope'):
            if scope_stack:
                scope_stack.pop()
        elif s.startswith('$var'):
            var_count += 1
            t = s.split()
            if len(t) >= 5:
                _var, _type, _w, _id, _name = t[0], t[1], t[2], t[3], t[4]
                path = '.'.join(scope_stack + [_name])
                # 只看 VIMacU 这个 FU 包装层 (`...exus.Vimac`), 不进 `Vimac.vimacs_0` 之类的子模块
                if scope_stack and scope_stack[-1] == 'Vimac':
                    want[_id] = path
        elif s.startswith('$enddefinitions'):
            break

by_name = {v.split('.')[-1]: k for k, v in want.items()}
targets = {}
for nm in ('clock', 'io_in_valid', 'io_out_valid', 'outIsVdot'):
    if nm in by_name:
        targets[by_name[nm]] = nm

print('scopes=%d vars=%d vimac-signals=%d matched=%s'
      % (scope_count, var_count, len(want), sorted(targets.values())))

# ---------- pass 2: body ----------
cur = {nm: '0' for nm in targets.values()}
cyc = 0
samples = []           # (cyc, in_valid, out_valid, outIsVdot)
rising = []
tid = set(targets)
with gzip.open(src, 'rt', encoding='latin-1') as f:
    started = False
    for line in f:
        if not started:
            if line.startswith('$enddefinitions'):
                started = True
            continue
        c = line[0]
        if c == '#':
            cyc += 1
            samples.append((cyc, cur.get('io_in_valid', '0'), cur.get('io_out_valid', '0'), cur.get('outIsVdot', '0')))
        elif c in '01xzXZ':
            i = line[1:].strip()
            if i in tid:
                prev = cur[targets[i]]
                cur[targets[i]] = c
                if targets[i] == 'outIsVdot' and c == '1' and prev == '0':
                    rising.append(cyc)
        elif c in 'bB':
            p = line.split()
            if len(p) >= 2 and p[1] in tid:
                cur[targets[p[1]]] = '1' if p[0][1:].strip('0') else '0'

n = len(samples)
in_hi = sum(1 for s in samples if s[1] == '1')
out_hi = sum(1 for s in samples if s[2] == '1')
vdot_hi = sum(1 for s in samples if s[3] == '1')

# out_valid 高电平的连续段
seg, segs = 0, []
for s in samples:
    if s[2] == '1':
        seg += 1
    elif seg:
        segs.append(seg); seg = 0
if seg:
    segs.append(seg)

out = []
out.append('# VIMacU 逐拍统计 (由 VCD 直接读出, 非估算)')
out.append('# 源文件      : %s' % src.split('\\')[-1].split('/')[-1])
out.append('# 统计脚本    : rtl/wave_burst.py')
out.append('# 信号        : %s' % ', '.join(sorted(targets.values())))
out.append('#')
out.append('采样拍数            : %d' % n)
out.append('in_valid=1  的拍数  : %d  (%.1f%%)' % (in_hi, 100.0 * in_hi / max(n, 1)))
out.append('out_valid=1 的拍数  : %d  (%.1f%%)' % (out_hi, 100.0 * out_hi / max(n, 1)))
out.append('outIsVdot=1 的拍数  : %d  (%.1f%%)' % (vdot_hi, 100.0 * vdot_hi / max(n, 1)))
out.append('outIsVdot 上升沿数  : %d' % len(rising))
if segs:
    out.append('out_valid 连续段     : %s' % (segs[:20],))
    out.append('out_valid 最长连续段 : %d 拍' % max(segs))
out.append('')
out.append('判据: in_valid 全高 => 每拍吃进一条 vdot (吞吐 1 条/拍);')
out.append('      out_valid 连续段长度 = 背靠背发射的条数。')

with open(dst, 'w', encoding='utf-8') as o:
    o.write('\n'.join(out) + '\n')
print('\n'.join(out))
