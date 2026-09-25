# -*- coding: utf-8 -*-
"""자막 타일(2048 B = 16384 픽셀)의 «비트 배치»를 전수 탐색한다.

⛔추측 금지. 인덱스 14비트 각각을 x축/y축 어디에 붙일지 C(14,7)=3432 가지를
전부 만들어 보고, «폰트 비트맵답게 매끄러운» 배치를 고른다.

점수 = 이웃 픽셀(상하좌우)이 같은 값인 비율.
   글자 비트맵은 획이 이어져 있어 이웃 일치율이 매우 높다.
   배치가 틀리면 픽셀이 흩어져 일치율이 떨어진다.
"""
import itertools, sys, os
import numpy as np

TILE_PIX = 16384


def build(xbits, ybits, w, h):
    """index → (x, y) 표. xbits/ybits 는 인덱스 비트 위치 목록(낮은 자리부터)."""
    idx = np.arange(TILE_PIX, dtype=np.int32)
    x = np.zeros(TILE_PIX, dtype=np.int32)
    y = np.zeros(TILE_PIX, dtype=np.int32)
    for k, b in enumerate(xbits):
        x |= ((idx >> b) & 1) << k
    for k, b in enumerate(ybits):
        y |= ((idx >> b) & 1) << k
    return x, y


def decode(bits, x, y, w, h):
    im = np.zeros((h, w), dtype=np.uint8)
    im[y, x] = bits
    return im


def smooth(im):
    a = im.astype(np.int8)
    same = 0
    same += (a[:, :-1] == a[:, 1:]).sum()
    same += (a[:-1, :] == a[1:, :]).sum()
    tot = a[:, :-1].size + a[:-1, :].size
    return same / tot


def main():
    data = open(sys.argv[1], 'rb').read()
    off = int(sys.argv[2], 0)
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 4      # 검사할 타일 수
    raw = np.frombuffer(data[off:off + 2048 * n], dtype=np.uint8)
    bits = np.unpackbits(raw.reshape(n, 2048), axis=1)     # MSB first
    best = []
    for wexp in range(3, 12):                              # 가로 8~2048 전부
        w, h = 1 << wexp, TILE_PIX >> wexp
        for xb in itertools.combinations(range(14), wexp):
            yb = tuple(b for b in range(14) if b not in xb)
            x, y = build(xb, yb, w, h)
            s = 0.0
            for t in range(n):
                s += smooth(decode(bits[t], x, y, w, h))
            best.append((s / n, xb, yb, w, h))
    best.sort(reverse=True)
    print('상위 8개 (이웃 일치율)')
    for s, xb, yb, w, h in best[:8]:
        print('  %.4f  x비트 %s  y비트 %s  (%dx%d)' % (s, xb, yb, w, h))
    from PIL import Image
    s0, xb, yb, w, h = best[0]
    x, y = build(xb, yb, w, h)
    sh = Image.new('L', (w, h * n))
    for t in range(n):
        sh.paste(Image.fromarray(decode(bits[t], x, y, w, h) * 255), (0, t * h))
    sh.save('work/_twiddle_best.png')
    print('최고 배치 렌더 → work/_twiddle_best.png  (%dx%d x%d)' % (w, h, n))


if __name__ == '__main__':
    main()
