"""PoC 빌드 — 미션 「검성의 석굴 １」 브리핑 화면.

입력  : work/poc_kr.txt · work/orig/{CINIT.DAT,KMISSION.DAT} · Galmuri14.bdf
출력  : work/build/{CINIT.DAT,KMISSION.DAT} + work/charmap.json + work/font_kr_sheet.png
디스크는 건드리지 않는다.
"""
import io, os, re, sys, json

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
import bdf
from sclz import decompress, compress
from krmap import assign, jis2idx
from font import FONT_OFF, FONT_CSIZE, GLYPH, CELL_W, CELL_H, ROWB, NGLYPH

BDF = r"C:\claude\utils\font\Galmuri-v2.40.3\Galmuri14.bdf"
TITLE_OFF, TITLE_BUD = 0x0F73C0, 14
BODY_OFF,  BODY_BUD = 0x0F73CF, 1720
CELL_X0, CELL_Y0 = 3, 1          # 24x18 셀 안에서 14x14 글리프를 놓을 좌상단
ESC = re.compile(r"\\x([0-9A-Fa-f]{2})")


def load_text():
    raw = io.open(os.path.join("work", "poc_kr.txt"), encoding="utf-8").read()
    lines = raw.split("\n")
    assert lines[0].startswith("#TITLE\t"), "첫 줄은 #TITLE 이어야 한다"
    title = lines[0].split("\t", 1)[1]
    body = lines[1:]
    return title, body


def cells(s):
    """화면 칸 수 — 제어 이스케이프는 0칸, 나머지는 1칸(보수적)."""
    return len(ESC.sub("", s))


def encode(s, cmap):
    """번역문 → 게임 바이트열"""
    out = bytearray()
    i, n = 0, len(s)
    while i < n:
        m = ESC.match(s, i)
        if m:
            out.append(int(m.group(1), 16)); i = m.end(); continue
        ch = s[i]; i += 1
        if ch in cmap:
            out += bytes.fromhex(cmap[ch]["sjis"])
        else:
            b = ch.encode("cp932")          # 원문에 있던 전각기호·ASCII 는 그대로
            out += b
    return bytes(out)


def build_font(cmap):
    cinit = open(os.path.join("work", "orig", "CINIT.DAT"), "rb").read()
    font, end = decompress(cinit, FONT_OFF)
    assert end - FONT_OFF == FONT_CSIZE and len(font) == NGLYPH * GLYPH
    f = bytearray(font)
    g = bdf.load(BDF)
    miss = []
    for ch, info in sorted(cmap.items()):
        cp = ord(ch)
        if cp not in g:
            miss.append(ch); continue
        w, h, xo, yo, rows = g[cp]
        b = info["idx"] * GLYPH
        for y in range(CELL_H):                       # 셀을 비운다
            f[b + y * ROWB: b + y * ROWB + ROWB] = b"\0" * ROWB
        for ry, bits in enumerate(rows):
            cy = CELL_Y0 + ry
            if not (0 <= cy < CELL_H):
                continue
            for rx in range(w):
                if (bits >> (w - 1 - rx)) & 1:
                    cx = CELL_X0 + rx
                    if 0 <= cx < CELL_W:
                        f[b + cy * ROWB + cx // 8] |= 0x80 >> (cx % 8)
    if miss:
        raise SystemExit("BDF 에 없는 글자: %s" % "".join(miss))
    return cinit, bytes(f)


def sheet(font, cmap, path):
    from PIL import Image
    items = sorted(cmap.items())
    nx, z = 16, 3
    ny = (len(items) + nx - 1) // nx
    img = Image.new("L", (nx * (CELL_W + 2) * z, ny * (CELL_H + 2) * z), 96)
    px = img.load()
    for i, (ch, info) in enumerate(items):
        b = info["idx"] * GLYPH
        gx, gy = (i % nx) * (CELL_W + 2) * z, (i // nx) * (CELL_H + 2) * z
        for y in range(CELL_H):
            for x in range(CELL_W):
                if (font[b + y * ROWB + x // 8] >> (7 - (x % 8))) & 1:
                    for dy in range(z):
                        for dx in range(z):
                            px[gx + x * z + dx, gy + y * z + dy] = 255
    img.save(path)


def main():
    title, body = load_text()
    orig_lines = 60
    print("제목 %r (%d칸)" % (title, cells(title)))
    print("본문 줄 %d (원문 %d)" % (len(body), orig_lines))
    over = [(i, cells(l), l) for i, l in enumerate(body) if cells(l) > 22]
    for i, w, l in over:
        print("  ⚠️%2d줄 %d칸 초과: %s" % (i, w, l))
    if len(body) != orig_lines:
        print("  ⚠️줄 수가 원문과 다르다 — 페이지 나눔이 어긋날 수 있다")

    syl = sorted(set(c for c in title + "\n".join(body) if "\uac00" <= c <= "\ud7a3"))
    cmap = assign(syl)
    print("한글 %d종 → 빈 슬롯 배정 (work/charmap.json)" % len(syl))

    tb = encode(title, cmap)
    bb = encode("\n".join(body), cmap)
    print("제목 %d B / 예산 %d %s" % (len(tb), TITLE_BUD, "OK" if len(tb) <= TITLE_BUD else "초과!"))
    print("본문 %d B / 예산 %d %s" % (len(bb), BODY_BUD, "OK" if len(bb) <= BODY_BUD else "초과!"))
    if len(tb) > TITLE_BUD or len(bb) > BODY_BUD:
        raise SystemExit("예산 초과 — 중단")

    cinit, font_kr = build_font(cmap)
    enc = compress(font_kr)
    print("폰트 재압축 %d B / 원본 %d B (여유 1217) %s" % (
        len(enc), FONT_CSIZE, "OK" if len(enc) <= FONT_CSIZE + 1217 else "초과!"))
    chk, _ = decompress(enc, 0)
    assert chk == font_kr, "재압축 왕복 실패"
    if len(enc) > FONT_CSIZE + 1217:
        raise SystemExit("압축 폰트가 CINIT 여유를 넘는다 — 중단")

    os.makedirs(os.path.join("work", "build"), exist_ok=True)
    nc = bytearray(cinit)
    nc[FONT_OFF:FONT_OFF + len(enc)] = enc
    if len(enc) < FONT_CSIZE:                      # 남는 자리는 원본 그대로 두지 말고 0 으로
        nc[FONT_OFF + len(enc):FONT_OFF + FONT_CSIZE] = b"\0" * (FONT_CSIZE - len(enc))
    assert len(nc) == len(cinit)
    open(os.path.join("work", "build", "CINIT.DAT"), "wb").write(bytes(nc))

    km = bytearray(open(os.path.join("work", "orig", "KMISSION.DAT"), "rb").read())
    for off, data, bud in ((TITLE_OFF, tb, TITLE_BUD), (BODY_OFF, bb, BODY_BUD)):
        km[off:off + bud + 1] = data + b"\0" * (bud + 1 - len(data))
    open(os.path.join("work", "build", "KMISSION.DAT"), "wb").write(bytes(km))

    sheet(font_kr, cmap, os.path.join("work", "font_kr_sheet.png"))
    print("→ work/build/CINIT.DAT · work/build/KMISSION.DAT · work/font_kr_sheet.png")


if __name__ == "__main__":
    main()
