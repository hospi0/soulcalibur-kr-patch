# -*- coding: utf-8 -*-
r"""소울칼리버 II·III 글꼴 시트(VRAM) → 윈도우 한국어 OCR 판독 (2026-12-11)
  prep : 시트 줄마다 글자를 배율 S 로 키워 흰 바탕 검은 글씨, 칸 간격 P 로 늘어놓은 그림 → work/series/ocr/img_<배율>_<줄>.png
  vote : OCR 결과(.txt)의 글자를 가로 위치로 칸에 짚어 다수결 → 가나다순(유니코드 증가) 조건으로 DP 정렬
         → work/series/sc23_sheet.tsv (칸 · 판정 · 득표 · 후보들)
  python tools/sc23_ocr.py prep <p2s 폴더> ; powershell -File tools/winocr.ps1 -Dir work/series/ocr ; python tools/sc23_ocr.py vote"""
import os, sys, io, re, glob, collections
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sc23_font as F
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'work', 'series', 'ocr')
VARIANTS = [(3, 1.6, 0), (4, 1.6, 0), (5, 1.6, 0), (3, 1.0, 0), (4, 1.0, 0), (4, 1.15, 1), (3, 1.3, 1), (6, 1.0, 0), (2, 1.2, 0)]   # (배율, 간격, 굵게)
ROWS = 200
HANG = (176, 25 * 51 - 1)          # 한글 칸 범위(3행 23열 «가» ~ 24행 끝) — 시트 눈 확인 2026-12-11


def name(v, r):
    return 'img_%d_%02d_%d_%03d.png' % (v[0], int(v[1] * 10), v[2], r)


def prep(folder):
    os.makedirs(OUT, exist_ok=True)
    a = F.sheet(folder, F.CH * ROWS)
    np.save(os.path.join(ROOT, 'work', 'series', 'sc23_sheet.npy'), a)
    C = F.cells(a)
    for v in VARIANTS:
        s, gap, bold = v
        P = int(F.CW * s * gap)
        for r in range(ROWS):
            img = np.full((F.CH * s + 40, P * F.NC + 40), 255, np.uint8)
            for c in range(F.NC):
                g = C[r * F.NC + c]
                if g.max() == 0: continue
                g = g / 15.0
                if bold: g = np.maximum(g, np.roll(g, 1, 1))
                big = np.kron(g, np.ones((s, s)))
                x0 = 20 + c * P
                img[20:20 + F.CH * s, x0:x0 + F.CW * s] = np.minimum(img[20:20 + F.CH * s, x0:x0 + F.CW * s], (255 - np.clip(big, 0, 1) * 255).astype(np.uint8))
            Image.fromarray(img).save(os.path.join(OUT, name(v, r)))
    print('그림', len(VARIANTS) * ROWS, '장 →', OUT)


def vote():
    sys.stdout.reconfigure(encoding='utf-8')
    V = collections.defaultdict(collections.Counter)
    for p in glob.glob(os.path.join(OUT, 'img_*.txt')):
        s, g10, bold, r = map(int, re.findall(r'img_(\d+)_(\d+)_(\d)_(\d+)', p)[0])
        P = int(F.CW * s * g10 / 10)
        for l in io.open(p, encoding='utf-8-sig').read().splitlines():
            t = l.split('\t')
            if len(t) < 5: continue
            w, x, y, ww, hh = t[0], float(t[1]), float(t[2]), float(t[3]), float(t[4])
            n = len(w)
            for k, ch in enumerate(w):
                cx = x + ww * (k + 0.5) / n
                c = int((cx - 20) // P)
                if 0 <= c < F.NC: V[r * F.NC + c][ch] += 1
    first, last = HANG
    seq = list(range(first, last + 1))
    # 가중 최장 증가 수열: (칸, 음절) 쌍을 칸·음절 모두 증가하게 골라 득표 합 최대
    NS = 11172
    tree = [(0, None)] * (NS + 1)                      # 펜윅: 음절 번호 j 이하 최대 (점수, 노드)

    def q(j):
        best = (0, None); j += 1
        while j > 0:
            if tree[j][0] > best[0]: best = tree[j]
            j -= j & -j
        return best

    def upd(j, val):
        j += 1
        while j <= NS:
            if val[0] > tree[j][0]: tree[j] = val
            j += j & -j
    for i in seq:
        cs = [(ord(ch) - 0xAC00, v) for ch, v in V[i].items() if '가' <= ch <= '힣']
        res = []
        for j, v in cs:
            b = q(j - 1)
            res.append((j, (b[0] + v, (i, j, b[1]))))
        for j, val in res: upd(j, val)
    node = q(NS - 1)[1]
    pick = {}
    while node: pick[node[0]] = node[1]; node = node[2]
    with io.open(os.path.join(ROOT, 'work', 'series', 'sc23_sheet.tsv'), 'w', encoding='utf-8') as f:
        f.write('칸\t판정\t득표\t후보\n')
        for i in seq:
            ch = chr(0xAC00 + pick[i]) if i in pick else ''
            f.write('%d\t%s\t%d\t%s\n' % (i, ch, V[i][ch] if ch else 0, ' '.join('%s%d' % kv for kv in V[i].most_common(4))))
    print('한글 구간', first, '~', last, '(', len(seq), '칸) · 판정', len(pick), '· 빈칸', len(seq) - len(pick))


if __name__ == '__main__':
    if sys.argv[1] == 'prep': prep(sys.argv[2])
    else: vote()
