# -*- coding: utf-8 -*-
"""트위들(모튼 순서) 텍스처를 펴서 PNG 로 본다.

드림캐스트 그림이 «노이즈»로 보이면 압축이 아니라 배치(트위들)를 먼저 의심한다.
"""
import sys
from PIL import Image


def morton(x, y):
    v = 0
    for i in range(16):
        v |= ((x >> i) & 1) << (2 * i)
        v |= ((y >> i) & 1) << (2 * i + 1)
    return v


def render(data, w, h, bpp, twiddle=True):
    im = Image.new('L', (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            idx = morton(x, y) if twiddle else (y * w + x)
            if bpp == 1:
                b = data[idx >> 3]
                v = (b >> (7 - (idx & 7))) & 1
                px[x, y] = 255 * v
            elif bpp == 4:
                b = data[idx >> 1]
                v = (b >> 4) if (idx & 1) else (b & 15)
                px[x, y] = v * 17
            elif bpp == 8:
                px[x, y] = data[idx]
    return im


if __name__ == '__main__':
    path, off, w, h, bpp, out = sys.argv[1], int(sys.argv[2], 0), int(sys.argv[3]), \
        int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
    tw = (len(sys.argv) < 8 or sys.argv[7] != 'linear')
    d = open(path, 'rb').read()[off:]
    render(d, w, h, bpp, tw).save(out)
    print('%s  %dx%d %dbpp %s' % (out, w, h, bpp, 'twiddled' if tw else 'linear'))
