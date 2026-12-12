# -*- coding: utf-8 -*-
r"""소울칼리버 II·III 정식 한글판 글 풀기 (2026-12-11)
  글자 코드 = 0x8007 + 8 × (VRAM 글꼴 시트 칸 번호), 빅엔디언 2바이트(첫 바이트 ≥ 0x80). 나머지는 ASCII.
  시트 판독 = work/series/<편>_sheet.tsv (sc23_ocr.py vote) — 한글 칸만 판정, 그 밖 칸은 시트 OCR 1등(기호·영문).
  decode(bytes) → 문자열(모르는 칸은 ⟨칸번호⟩).
  python tools/sc23_decode.py <편 sc2|sc3> <파일> [시작 끝]"""
import os, sys, io
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_sheet(tag):
    M = {}
    for l in io.open(os.path.join(ROOT, 'work', 'series', '%s_sheet.tsv' % tag), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if c[1]: M[int(c[0])] = c[1]
    p = os.path.join(ROOT, 'work', 'series', '%s_sheet_fix.tsv' % tag)       # 손 판독(빈칸·오판 고침)
    if os.path.exists(p):
        for l in io.open(p, encoding='utf-8').read().splitlines():
            c = l.split('\t')
            if len(c) >= 2 and c[0].isdigit(): M[int(c[0])] = c[1]
    return M


BASE = {'sc2': 0x8007, 'sc3': 0x9757}      # 글자 코드 = BASE + 8 × 칸(빅엔디언) — 3편은 스테이트 «단변·딜레이»로 확정(2026-12-11)


def decode(b, M, unknown='⟨%d⟩', base=0x8007):
    out = []; i = 0
    while i < len(b):
        x = b[i]
        if x >= 0x80 and i + 1 < len(b):
            v = (x << 8) | b[i + 1]
            if v >= base and (v - base) % 8 == 0:
                cell = (v - base) // 8
                out.append(M.get(cell, unknown % cell)); i += 2; continue
            out.append('\\x%02X%02X' % (x, b[i + 1])); i += 2; continue
        out.append(chr(x) if 32 <= x < 127 or x in (10,) else ('\0' if x == 0 else '\\x%02X' % x)); i += 1
    return ''.join(out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    M = load_sheet(sys.argv[1]); B = BASE[sys.argv[1]]
    d = open(sys.argv[2], 'rb').read()
    a = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0
    e = int(sys.argv[4], 16) if len(sys.argv) > 4 else len(d)
    for s in decode(d[a:e], M, base=B).split('\0'):
        if s.strip(): print(s)
