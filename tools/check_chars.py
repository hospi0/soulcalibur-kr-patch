"""번역문의 «글자 하나하나»가 실제로 그려지는지 본다.

- 한글: 새 슬롯을 배정할 것이므로 무조건 OK
- 그 밖: cp932 로 인코딩되고, 그 SJIS 가 게임 경로(SJIS→JIS→인덱스)로 폰트에 닿았을 때
  **그 칸에 잉크가 있어야** 한다. cp932 는 게임 폰트(JIS X 0208)보다 넓으므로
  「cp932 로 되니까 된다」는 근거가 못 된다.
"""
import io, os, re, sys, glob, collections

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from sclz import decompress
from krmap import sjis2jis, jis2idx
from font import FONT_OFF, GLYPH, NGLYPH

ESC = re.compile(r"\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\")


def font_ink():
    cinit = open(os.path.join("work", "orig", "CINIT.DAT"), "rb").read()
    font, _ = decompress(cinit, FONT_OFF)
    return [any(font[i * GLYPH:(i + 1) * GLYPH]) for i in range(NGLYPH)]


def classify(ch, ink):
    """('ok'|'noglyph'|'nocp932'|'ascii', 설명)"""
    if "가" <= ch <= "힣":
        return "ok", ""
    if 0x20 <= ord(ch) <= 0x7E:
        return "ascii", ""
    try:
        b = ch.encode("cp932")
    except UnicodeEncodeError:
        return "nocp932", ""
    if len(b) != 2:
        return "ascii", ""
    jis = sjis2jis(b[0], b[1])
    idx = jis2idx(jis)
    if idx == 0:
        return "ok", ""          # 전각 공백 — 빈 칸이 정상이다
    if not (0 <= idx < NGLYPH) or not ink[idx]:
        return "noglyph", "SJIS %s JIS %04X idx %d" % (b.hex(), jis, idx)
    return "ok", ""


if __name__ == "__main__":
    ink = font_ink()
    bad = collections.Counter()
    why = {}
    rows = 0
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))) + sorted(glob.glob(os.path.join("work", "tr_extra", "sc_*.tsv"))):  # 12-10: 내가 추가한 표는 work/tr_extra(my files 는 사용자 폴더)
        for line in list(io.open(p, encoding="utf-8"))[1:]:
            c = line.rstrip("\n").split("\t")
            if len(c) < 8 or not c[7].strip():
                continue
            rows += 1
            for ch in ESC.sub("", c[7]):
                k, w = classify(ch, ink)
                if k in ("noglyph", "nocp932"):
                    bad[ch] += 1
                    why[ch] = (k, w)
    print("병합된 %d행 검사" % rows)
    print("그려지지 않는 문자 %d종:" % len(bad))
    for ch, n in bad.most_common(40):
        print("   %r ×%-5d %s %s" % (ch, n, why[ch][0], why[ch][1]))
