"""아직 «비어 있는» 행을 번역완료 폴더의 번역으로 채운다.

1ST_READ 는 run 재배치를 하므로 **개별 예산 검사를 걸지 않는다**
(대신 빌더가 run·자리 부족을 보고한다). 나머지 검사는 그대로 건다.
이미 채워진 행은 손대지 않는다 — 앞서 손질한 미션 브리핑을 되돌리지 않기 위해.
"""
import io, os, re, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from fill_tsv import ncells, nbytes, split_lines
from validate_tsv import rejected, colors, BLANK, MAXCELL
from check_chars import font_ink, classify, ESC

CTL = re.compile(r"\\x([0-9A-Fa-f]{2})")


def main(apply_it=False):
    ink = font_ink()
    rej = rejected()
    filled, skipped = 0, []
    files = sorted(glob.glob(os.path.join("my files", "sc_*.tsv")))
    data = {}
    for p in files:
        data[p] = [l.rstrip("\n").split("\t") for l in io.open(p, encoding="utf-8")]
    for p in files:
        for c in data[p][1:]:
            rid = int(c[0])
            if c[7] != "" or rid not in rej:
                continue
            kr, orig, bud, grp, fn = rej[rid], c[6], int(c[4]), c[5], c[1]
            if fn != "1ST_READ.BIN" and nbytes(kr) > bud:
                skipped.append((rid, "예산 초과 %d > %d" % (nbytes(kr), bud))); continue
            miss = [ch for ch in ESC.sub("", kr)
                    if classify(ch, ink)[0] in ("noglyph", "nocp932")]
            if miss:
                skipped.append((rid, "글리프 없음 %r" % sorted(set(miss))[:3])); continue
            if colors(kr) != colors(orig):
                skipped.append((rid, "제어코드 색 순서")); continue
            if grp == "미션-브리핑":
                if any(ncells(x) > MAXCELL for x, _ in split_lines(kr)):
                    skipped.append((rid, "22칸 초과")); continue
            c[7] = kr
            filled += 1
    print("채움 %d / 못 채움 %d" % (filled, len(skipped)))
    for x in skipped[:15]:
        print("   id %d — %s" % x)
    if not apply_it:
        print("\n드라이런 — 쓰지 않았다. 적용하려면 --apply")
        return
    for p in files:
        io.open(p, "w", encoding="utf-8", newline="\n").writelines(
            ["\t".join(r) + "\n" for r in data[p]])
    print("적용 완료")


if __name__ == "__main__":
    main("--apply" in sys.argv)
