"""패치된 «바깥» 디스크에서 직접 되읽어 PoC 를 검증한다.

빌드 산출물이 아니라 **디스크에서 뽑은 바이트**로만 판정한다.
1) CINIT.DAT 의 압축 폰트를 해제해 배정된 슬롯에 한글 글리프가 있는지
2) KMISSION.DAT 의 문자열을 게임과 «같은 경로»(SJIS→JIS→인덱스)로 풀어
   글자마다 폰트에서 글리프를 꺼내 화면 그대로 그린다
"""
import io, json, os, sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from gdrom import Disc, walk
from sclz import decompress
from krmap import sjis2jis, jis2idx
from font import FONT_OFF, GLYPH, CELL_W, CELL_H, ROWB
from extract_text import is_lead, is_trail

OUTER = r"C:\claude\project\soulcalibur-kr-patch\work\disc\Soulcalibur (Japan) (Track 3).bin"
BODY_OFF, BODY_LEN = 0x0F73CF, 1720
TITLE_OFF, TITLE_LEN = 0x0F73C0, 14


class Outer(Disc):
    def __init__(self):
        super().__init__()
        self.tracks[-1][2] = OUTER


def main():
    d = Outer()
    idx = {}
    for st, n, p, _ in d.tracks:
        try:
            vol, pl, files = walk(d, st)
        except Exception:
            continue
        if len(files) > 10:
            for f, ext, size in files:
                idx[f.lstrip("/")] = (ext, size)

    lba, size = idx["CINIT.DAT"]
    cinit = d.read(lba, size)
    font, end = decompress(cinit, FONT_OFF)
    print("디스크 CINIT → 폰트 %d B (%d 글리프), 압축 %d B" % (len(font), len(font) // GLYPH, end - FONT_OFF))

    cmap = json.load(io.open("work/charmap.json", encoding="utf-8"))
    empty = [ch for ch, v in cmap.items()
             if not any(font[v["idx"] * GLYPH: (v["idx"] + 1) * GLYPH])]
    print("배정 한글 %d종, 그중 글리프가 빈 것 %d종 %s" % (len(cmap), len(empty), empty[:10]))

    lba, size = idx["KMISSION.DAT"]
    km = d.read(lba, size)
    raw = km[BODY_OFF:BODY_OFF + BODY_LEN]
    raw = raw[:raw.find(b"\x00")] if b"\x00" in raw else raw
    tit = km[TITLE_OFF:TITLE_OFF + TITLE_LEN]
    tit = tit[:tit.find(b"\x00")] if b"\x00" in tit else tit

    rev = {v["idx"]: ch for ch, v in cmap.items()}

    def render(bs, maxlines=None):
        lines, cur = [], []
        i = 0
        while i < len(bs):
            b = bs[i]
            if b == 0x0A:
                lines.append(cur); cur = []; i += 1; continue
            if b == 0x0D:
                i += 1; continue
            if is_lead(b) and i + 1 < len(bs) and is_trail(bs[i + 1]):
                gi = jis2idx(sjis2jis(b, bs[i + 1])); i += 2
                cur.append(gi)
            else:
                cur.append(None); i += 1
        lines.append(cur)
        return lines[:maxlines] if maxlines else lines

    def draw(lines, path):
        from PIL import Image
        w = max(len(l) for l in lines)
        z = 2
        img = Image.new("L", (w * 18 * z, len(lines) * 18 * z), 0)
        px = img.load()
        for r, line in enumerate(lines):
            for c, gi in enumerate(line):
                if gi is None or not (0 <= gi < len(font) // GLYPH):
                    continue
                b = gi * GLYPH
                for y in range(CELL_H):
                    for x in range(CELL_W):
                        if x >= 18:
                            continue
                        if (font[b + y * ROWB + x // 8] >> (7 - (x % 8))) & 1:
                            for dy in range(z):
                                for dx in range(z):
                                    px[c * 18 * z + x * z + dx, r * 18 * z + y * z + dy] = 255
        img.save(path)

    tl = render(tit)
    bl = render(raw, 10)
    draw(tl + bl, "work/verify_screen.png")
    txt = "".join(rev.get(g, "·") for g in tl[0])
    print("제목 되읽기: %s" % txt)
    print("→ work/verify_screen.png (제목 + 본문 첫 10줄을 폰트로 실제 렌더)")


if __name__ == "__main__":
    main()
