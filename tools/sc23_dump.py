# -*- coding: utf-8 -*-
r"""소울칼리버 II·III ROOT.OLK 의 모든 잎에서 한글 글(코드 0x8007+8×칸) 조각을 뽑는다 (2026-12-11)
  → work/series/<편>_text.tsv (잎 · 오프셋 · 풀린 글)  + 칸별 사용 횟수·문맥 work/series/<편>_cells.tsv
  python tools/sc23_dump.py <편> <ROOT.OLK>"""
import os, sys, io, struct, mmap, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sc23_decode as D
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def leaves(path):
    f = open(path, 'rb'); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    out = []

    def walk(base, size, name):
        if size >= 16 and m[base + 4:base + 8] == b'olnk':
            cnt, _, hdr, x = struct.unpack_from('<I4sII', m, base)
            for i in range(cnt):
                off, sz, st, z = struct.unpack_from('<IIII', m, base + 0x10 + 16 * i)
                if sz: walk(base + hdr + off, sz, name + '/%d' % i)
        else:
            out.append((name, base, size))
    cnt, _, hdr, x = struct.unpack_from('<I4sII', m, 0)
    for i in range(1, cnt):
        off, sz, st, z = struct.unpack_from('<IIII', m, 0x10 + 16 * i)
        if sz: walk(hdr + off, sz, '/%d' % i)
    return m, out


# 한글 글 조각: 코드 2바이트(0x8007+8k, 첫 바이트 0x80~0xBF) 가 2개 이상 들어 있는 NUL 사이 문자열
SEG = re.compile(rb'[^\x00]{2,}')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    tag, path = sys.argv[1], sys.argv[2]
    M = D.load_sheet(tag); B = D.BASE[tag]
    m, L = leaves(path)
    use = collections.Counter(); ctx = collections.defaultdict(list)
    n = 0
    with io.open(os.path.join(ROOT, 'work', 'series', '%s_text.tsv' % tag), 'w', encoding='utf-8') as f:
        f.write('잎\t오프셋\t글\n')
        for name, base, size in L:
            buf = bytes(m[base:base + size])
            for s in SEG.finditer(buf):
                b = s.group(0)
                # 2바이트 코드 개수
                codes = []; i = 0; bad = 0
                while i < len(b):
                    if b[i] >= 0x80 and i + 1 < len(b):
                        v = (b[i] << 8) | b[i + 1]
                        if v >= B and (v - B) % 8 == 0 and v < 0xD800: codes.append((v - B) // 8)
                        else: bad += 1
                        i += 2
                    else:
                        if not (32 <= b[i] < 127 or b[i] == 10): bad += 1
                        i += 1
                if len(codes) < 2 or bad > len(codes) // 4: continue
                t = D.decode(b, M, base=B)
                f.write('%s\t%X\t%s\n' % (name, s.start(), t.replace('\n', '\\n').replace('\t', ' ')))
                n += 1
                for c in codes:
                    use[c] += 1
                    if len(ctx[c]) < 4: ctx[c].append(t.replace('\n', ' ')[:40])
    with io.open(os.path.join(ROOT, 'work', 'series', '%s_cells.tsv' % tag), 'w', encoding='utf-8') as f:
        f.write('칸\t판정\t사용\t문맥\n')
        for c, k in sorted(use.items()):
            f.write('%d\t%s\t%d\t%s\n' % (c, M.get(c, ''), k, ' ‖ '.join(ctx[c])))
    unk = [c for c in use if c not in M]
    print('글 조각', n, '· 쓰인 칸', len(use), '· 판정 없는 칸', len(unk), '(사용', sum(use[c] for c in unk), '회)')


if __name__ == '__main__':
    main()
