"""BDF 픽셀 폰트 직독 (TTF 래스터라이즈 금지 — [[feedback_pixel_font_use_bdf_not_ttf]])."""
import io


def load(path):
    """{codepoint: (w, h, xoff, yoff, [rowbits...])}  rowbits = 정수(MSB=왼쪽)"""
    glyphs = {}
    enc = None; bbx = None; rows = None; inbm = False
    for line in io.open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n").rstrip("\r")
        if line.startswith("ENCODING "):
            enc = int(line.split()[1])
        elif line.startswith("BBX "):
            p = line.split(); bbx = (int(p[1]), int(p[2]), int(p[3]), int(p[4]))
        elif line == "BITMAP":
            inbm = True; rows = []
        elif line == "ENDCHAR":
            if inbm and enc is not None and enc >= 0 and bbx:
                glyphs[enc] = (bbx[0], bbx[1], bbx[2], bbx[3], rows)
            inbm = False; enc = None; bbx = None; rows = None
        elif inbm:
            nbits = len(line) * 4
            v = int(line, 16)
            rows.append(v >> (nbits - bbx[0]) if nbits > bbx[0] else v)
    return glyphs
