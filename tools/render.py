"""바이트 구간을 1/2/4bpp 격자 이미지로 그려 눈으로 확인한다.
사용: python tools/render.py <파일> <오프셋hex> <bpp> <셀w> <셀h> <가로셀수> <세로셀수> <출력png>
"""
import sys
from PIL import Image

path, off, bpp, cw, ch, nx, ny, out = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]), \
    int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7]), sys.argv[8]
d = open(path, "rb").read()
rowb = (cw * bpp + 7) // 8
cell = rowb * ch
img = Image.new("L", (nx * (cw + 1), ny * (ch + 1)), 64)
px = img.load()
maxv = (1 << bpp) - 1
for i in range(nx * ny):
    base = off + i * cell
    if base + cell > len(d):
        break
    gx, gy = (i % nx) * (cw + 1), (i // nx) * (ch + 1)
    for y in range(ch):
        row = d[base + y * rowb: base + (y + 1) * rowb]
        for x in range(cw):
            bit = x * bpp
            b = row[bit // 8]
            v = (b >> (8 - bpp - (bit % 8))) & maxv
            px[gx + x, gy + y] = 255 * v // maxv
img.save(out)
print("%s  %s @%X %dbpp %dx%d %dx%d칸" % (out, path, off, bpp, cw, ch, nx, ny))
