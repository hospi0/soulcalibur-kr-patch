"""빌드 결과를 «게임과 같은 경로»로 되읽어 확인한다.

포인터 → 문자열 → SJIS→JIS→인덱스 → 폰트 글리프 → 그림.
우리 TSV 를 보지 않고 **빌드된 바이트만** 쓴다.
"""
import io, os, struct, sys, glob
from PIL import Image

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from sclz import decompress
from krmap import sjis2jis, jis2idx
from font import FONT_OFF, GLYPH, CELL_W, CELL_H, ROWB, NGLYPH
from extract_text import is_lead, is_trail

BASE = 0x8C010000
B = "work/build"


def load_font():
    cinit = open(os.path.join(B, "CINIT.DAT"), "rb").read()
    f, _ = decompress(cinit, FONT_OFF)
    return f


def glyphs(bs):
    out, i = [], 0
    while i < len(bs):
        b = bs[i]
        if b == 0x0A:
            out.append("NL"); i += 1
        elif b == 0x0D:
            i += 1
        elif is_lead(b) and i + 1 < len(bs) and is_trail(bs[i + 1]):
            out.append(jis2idx(sjis2jis(b, bs[i + 1]))); i += 2
        else:
            out.append(None); i += 1
    return out


def draw(font, lines, path, z=2):
    w = max(len(l) for l in lines) or 1
    img = Image.new("L", (w * 18 * z, len(lines) * 18 * z), 0)
    px = img.load()
    for r, line in enumerate(lines):
        for c, g in enumerate(line):
            if not isinstance(g, int) or not (0 <= g < NGLYPH):
                continue
            b = g * GLYPH
            for y in range(CELL_H):
                for x in range(18):
                    if (font[b + y * ROWB + x // 8] >> (7 - (x % 8))) & 1:
                        for dy in range(z):
                            for dx in range(z):
                                px[c * 18 * z + x * z + dx, r * 18 * z + y * z + dy] = 255
    img.save(path)


def museum_doc(data, font, doc_index, path):
    """뮤지엄 포인터 표를 따라 «문서» 하나를 그대로 그린다."""
    off, end = 0x12875C, 0x12875C
    while True:
        v = struct.unpack_from("<I", data, end)[0]
        if v == 0 or (BASE + 0x0F3C00 <= v < BASE + 0x124000):
            end += 4
        else:
            break
    docs, cur = [], []
    for i in range(off, end, 4):
        v = struct.unpack_from("<I", data, i)[0]
        if v == 0:
            if cur:
                docs.append(cur); cur = []
        else:
            cur.append(v - BASE)
    if cur:
        docs.append(cur)
    lines = []
    for fo in docs[doc_index]:
        s = data[fo:data.find(b"\x00", fo)]
        lines.append(glyphs(s))
    draw(font, lines, path)
    return len(docs)


def entry(data, off, font, path, base=BASE):
    s = data[off:data.find(b"\x00", off)]
    lines, cur = [], []
    for g in glyphs(s):
        if g == "NL":
            lines.append(cur); cur = []
        else:
            cur.append(g)
    lines.append(cur)
    draw(font, lines, path)


if __name__ == "__main__":
    font = load_font()
    d1 = open(os.path.join(B, "1ST_READ.BIN"), "rb").read()
    km = open(os.path.join(B, "KMISSION.DAT"), "rb").read()
    n = museum_doc(d1, font, 38, "work/vb_museum38.png")
    museum_doc(d1, font, 9, "work/vb_museum09.png")
    print("뮤지엄 문서 %d개 — work/vb_museum38.png, vb_museum09.png" % n)
    # 기술명 표 한 덩어리
    lines = []
    off = 0x10EE0C
    for _ in range(16):
        s = d1[off:d1.find(b"\x00", off)]
        lines.append(glyphs(s))
        off = d1.find(b"\x00", off) + 1
        while d1[off] == 0:
            off += 1
    draw(font, lines, "work/vb_moves.png")
    print("기술명 → work/vb_moves.png")
