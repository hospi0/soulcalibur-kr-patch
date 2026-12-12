# -*- coding: utf-8 -*-
r"""글꼴 시트 판정 검수 그림 (2026-12-11) — 칸마다 게임 글자(4배)와 판정 글자(빨강, 없으면 ?)·칸 번호
  python tools/sc23_review.py <편> <시작칸> <끝칸> <출력.png> [줄당 칸=26]"""
import os, sys, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sc23_decode as D
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    tag, a, b, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    per = int(sys.argv[5]) if len(sys.argv) > 5 else 26
    sheet = np.load(os.path.join(ROOT, 'work', 'series', '%s_sheet.npy' % tag))
    M = D.load_sheet(tag)
    f = ImageFont.truetype(r'C:\Windows\Fonts\malgun.ttf', 34)
    fs = ImageFont.truetype(r'C:\Windows\Fonts\malgun.ttf', 13)
    S = 3; cw = 20 * S + 8; lh = 20 * S + 62
    n = b - a + 1; rows = (n + per - 1) // per
    im = Image.new('RGB', (per * cw + 10, rows * lh + 10), 'white'); d = ImageDraw.Draw(im)
    for k in range(n):
        c = a + k; r, q = divmod(c, 51)
        g = sheet[r * 20:(r + 1) * 20, q * 20:(q + 1) * 20]
        x = 5 + (k % per) * cw; y = 5 + (k // per) * lh
        gi = Image.fromarray((255 - np.clip(np.kron(g, np.ones((S, S))) * 17, 0, 255)).astype(np.uint8))
        im.paste(gi.convert('RGB'), (x, y))
        d.text((x + 8, y + 20 * S), M.get(c, '?'), fill=(200, 0, 0) if c in M else (0, 0, 255), font=f)
        d.text((x, y + 20 * S + 42), str(c), fill=(120, 120, 120), font=fs)
    im.save(out)


if __name__ == '__main__':
    main()
