"""Soulcalibur 한자 폰트 — 추출 / 인덱스 계산 / 시트 렌더.

폰트는 `CINIT.DAT` 오프셋 0x4D16CC 에 LZSS 로 들어 있다(233,747 B → 390,204 B).
글리프 7,226개, 셀 24px×18행(행 3바이트) = 54 B, 실제 잉크 상자는 16×16.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from sclz import decompress, compress

FONT_OFF = 0x4D16CC          # CINIT.DAT 안의 압축 폰트 시작
FONT_CSIZE = 233747          # 원본 압축 길이
GLYPH = 54
CELL_W, CELL_H, ROWB = 24, 18, 3
NGLYPH = 7226
KANJI_BASE = 690             # JIS 0x3021 = idx 690


def jis_to_index(jis):
    """게임 코드(1ST_READ 0x07D052~0x07D084)와 동일한 식."""
    hi, lo = jis >> 8, jis & 0xFF
    if jis < 0x3021:
        d = jis - 0x2121
    else:
        d = jis - 0x3021
        return KANJI_BASE + (d >> 8) * 94 + (d & 0xFF)
    return (d >> 8) * 94 + (d & 0xFF)


def sjis_to_jis(b0, b1):
    """1ST_READ 0x07CCA0 의 변환을 그대로."""
    hi = b0 - (0xE0 if b0 >= 0xA0 else 0x81)
    lo = b1
    if lo > 0x7F:
        lo -= 1
    if b1 >= 0x9F:
        jhi = hi * 2 + (0x22 if b0 >= 0xA0 else 0x22)
        jlo = lo - 0x7E
    else:
        jhi = hi * 2 + 0x21
        jlo = lo - 0x1F
    if b0 >= 0xA0:
        jhi += 0x5F - 0x21 if False else 0
    return (jhi << 8) | jlo


def extract(cinit_path="work/orig/CINIT.DAT"):
    d = open(cinit_path, "rb").read()
    font, end = decompress(d, FONT_OFF)
    assert end - FONT_OFF == FONT_CSIZE, (end - FONT_OFF, FONT_CSIZE)
    assert len(font) == NGLYPH * GLYPH, len(font)
    return font


def glyph_bits(font, idx):
    b = idx * GLYPH
    return [[(font[b + y * ROWB + x // 8] >> (7 - (x % 8))) & 1
             for x in range(CELL_W)] for y in range(CELL_H)]


def sheet(font, start, n, path, nx=16, z=2):
    from PIL import Image
    ny = (n + nx - 1) // nx
    img = Image.new("L", (nx * (CELL_W + 2) * z, ny * (CELL_H + 2) * z), 96)
    px = img.load()
    for i in range(n):
        g = glyph_bits(font, start + i)
        gx, gy = (i % nx) * (CELL_W + 2) * z, (i // nx) * (CELL_H + 2) * z
        for y in range(CELL_H):
            for x in range(CELL_W):
                if g[y][x]:
                    for dy in range(z):
                        for dx in range(z):
                            px[gx + x * z + dx, gy + y * z + dy] = 255
    img.save(path)


if __name__ == "__main__":
    f = extract()
    open("work/font_orig.bin", "wb").write(f)
    print("폰트 %d B, %d 글리프 → work/font_orig.bin" % (len(f), len(f) // GLYPH))
    # 잉크 상자 실측
    lo_x, hi_x, lo_y, hi_y = 99, -1, 99, -1
    for i in range(NGLYPH):
        g = glyph_bits(f, i)
        for y in range(CELL_H):
            for x in range(CELL_W):
                if g[y][x]:
                    lo_x = min(lo_x, x); hi_x = max(hi_x, x)
                    lo_y = min(lo_y, y); hi_y = max(hi_y, y)
    print("전 글리프 잉크 범위: 열 %d..%d, 행 %d..%d" % (lo_x, hi_x, lo_y, hi_y))
