# -*- coding: utf-8 -*-
r"""글꼴 시트 판독표 마무리 (2026-12-11) — 눈 판독 한글(<편>_sheet_read.txt) + 전각 ASCII(칸 0~94 = ASCII−32)
  + 기호 95~175(시트 그림 판독) + «흐» 뒤 칸(VRAM 에서 지워짐 → 글 문맥으로 확정) → work/series/<편>_sheet_fix.tsv
  python tools/sc23_sheet_fill.py <편> [한글 시작칸 기준 이동(3편 등)]"""
import io, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYM = '※…ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ○●◎△▲▽▼♪αβγδεζηθικλμνξοπρστυφχψω□■×◇◆☆★“ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ・↑↓←→'
TAIL = '흑흔흘흙흠흡흥흩희히힌힐힘힙'          # 1275~ (흑=순흑남풍·흔적·흘러·흙·흠이다·흡수·흥미·흩어·희미·히트·입힌·힐트·힘·입힙니다)


def main():
    tag = sys.argv[1]
    M = {}
    for l in io.open(os.path.join(ROOT, 'work', 'series', '%s_sheet_read.txt' % tag), encoding='utf-8').read().splitlines():
        if not l or l[0] == '#': continue
        p = l.split(); s = int(p[0])
        for k, ch in enumerate(p[1:]): M[s + k] = ch
    for k in range(95): M[k] = chr(0x20 + k)
    assert 95 + len(SYM) == 176, len(SYM)
    for k, ch in enumerate(SYM): M[95 + k] = ch
    last = max(c for c, ch in M.items() if '가' <= ch <= '힣')
    if tag == 'sc2':
        for k, ch in enumerate(TAIL): M[last + 1 + k] = ch
        for c, ch in ((1293, '「'), (1294, '」'), (1295, '『'), (1296, '』')): M[c] = ch
    with io.open(os.path.join(ROOT, 'work', 'series', '%s_sheet_fix.tsv' % tag), 'w', encoding='utf-8') as f:
        for c in sorted(M): f.write('%d\t%s\n' % (c, M[c]))
    print(tag, '판독 칸', len(M))


if __name__ == '__main__':
    main()
