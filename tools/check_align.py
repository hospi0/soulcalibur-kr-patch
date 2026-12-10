"""«칸 맞춤» 줄을 찾아 원문과 칸 수가 달라진 것을 보고한다.

아이콘·하이라이트가 고정 위치에 그려지는 줄이 있다. 그런 줄은 전각 공백으로 칸을 맞춰
놓았는데, 번역이 칸 수를 바꾸면 **뒤 토막이 밀려 아이콘을 덮거나 하이라이트와 어긋난다.**
  예) `ホールド入力　　　　スライド入力`(6+4+6) → `홀드 입력…`(5.5+4+7) 이면 경계가 밀린다
      `Ａ　Ｂ　Ｋ　走　投　特`(11칸) → `A　B　K　달리기　잡기　특수`(15칸) 이면 탭이 어긋난다

지문 = 원문에 **전각 공백이 2개 이상**이거나 반각 공백이 3개 이상인 줄.
"""
import io, os, re, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from fill_tsv import ncells, split_lines

BLANK = "<빈줄>"


def main():
    hits = []
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))) + sorted(glob.glob(os.path.join("work", "tr_extra", "sc_*.tsv"))):  # 12-10: 내가 추가한 표는 work/tr_extra(my files 는 사용자 폴더)
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            orig, kr = c[6], c[7]
            if not kr or kr == BLANK:
                continue
            if c[5] in ("미션-브리핑", "뮤지엄-해설", "대사-지명"):
                continue                      # 흐르는 산문 — 칸 수가 달라도 무해
            body = orig.lstrip("　 ")
            if "　　" not in body and "   " not in body:
                continue                      # 표·범례 지문(안쪽에 칸 맞춤 공백)이 아니다
            for k, ((a, _), (b, _)) in enumerate(zip(split_lines(orig), split_lines(kr))):
                if ncells(a) != ncells(b):
                    hits.append((c[0], c[5], k, ncells(a), ncells(b), a[:40], b[:40]))
                    break
    print("칸 맞춤 줄 중 «칸 수가 달라진» 항목 %d개" % len(hits))
    for rid, grp, k, ca, cb, a, b in hits[:40]:
        print("  id%-5s %-12s %d칸→%d칸 | %s | %s" % (rid, grp, ca, cb, a, b))
    if len(hits) > 40:
        print("   … 외 %d개" % (len(hits) - 40))


if __name__ == "__main__":
    main()
