"""추출기가 놓쳤던 «화면에 나오는» 문자열을 표에 추가한다.

`tools/find_missed.py` 가 찾은 것 중 사용자에게 보이는 것만 고른다
(I_Kanji… 같은 디버그 문자열과 한 글자짜리 조각은 뺀다).
⛔id 425 는 `0F5FDC` 문자열의 «잘린 꼬리»였다 — 진짜 문자열을 넣고 그 행은 지운다.
"""
import io, os, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from extract_text import esc

NEW = [
    # (offset, group, kr)
    (0x0F5FDC, "시스템메시지", "소울칼리버 파일을 만들고 있습니다"),
    (0x10B144, "UI-메뉴", "No.%03d「？？？」  %dPts.→구입"),
    (0x10B628, "UI-메뉴", "EXHIBITION THEATER（ＭＵＳＥＵＭ내）\\n"),
    (0x10B650, "UI-메뉴", "CHARACTER PROFILES（ＭＵＳＥＵＭ내）\\n"),
    (0x10B678, "UI-메뉴", "OPENING DIRECTION （ＭＵＳＥＵＭ내）\\n"),
    (0x10BAF3, "UI-메뉴", "배틀 시작→PRESS   BUTTON"),
    (0x11B10C, "기술명", "채찍상태            달리는중"),
    (0x11CD9C, "UI-모드설명", "홀드 입력　　  방향버튼 뉴트럴"),
]
DROP = {425}          # 0F5FDC 의 꼬리였던 가짜 항목


def main(apply_it=False):
    d = open(os.path.join("work", "orig", "1ST_READ.BIN"), "rb").read()
    files = sorted(glob.glob(os.path.join("my files", "sc_*.tsv")))
    rows = {}
    for p in files:
        rows[p] = [l.rstrip("\n").split("\t") for l in io.open(p, encoding="utf-8")]
    have = set()
    for p in files:
        for c in rows[p][1:]:
            have.add(int(c[2], 16) if c[1] == "1ST_READ.BIN" else -1)

    out = []
    for off, grp, kr in NEW:
        if off in have:
            print("이미 있음 %06X" % off); continue
        e = d.find(b"\x00", off)
        raw = d[off:e]
        pad = 0
        p = e
        while d[p] == 0:
            pad += 1; p += 1
        out.append([str(9000 + len(out) + 1), "1ST_READ.BIN", "%06X" % off,
                    str(len(raw)), str(len(raw) + pad - 1), grp, esc(raw), kr])
    for r in out:
        print("추가 id%s %s len=%s bud=%s | %r → %r" % (r[0], r[2], r[3], r[4], r[6][:40], r[7][:40]))
    print("삭제할 가짜 항목: %s" % sorted(DROP))
    if not apply_it:
        print("\n드라이런 — 쓰지 않았다. 적용하려면 --apply")
        return
    for p in files:
        keep = [rows[p][0]] + [c for c in rows[p][1:] if int(c[0]) not in DROP]
        if len(keep) != len(rows[p]):
            io.open(p, "w", encoding="utf-8", newline="\n").writelines(
                ["\t".join(c) + "\n" for c in keep])
            print("가짜 항목 삭제 →", p)
    np = os.path.join("my files", "sc_18.tsv")
    io.open(np, "w", encoding="utf-8", newline="\n").writelines(
        ["id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n"] +
        ["\t".join(r) + "\n" for r in out])
    print("→ %s (%d행)" % (np, len(out)))


if __name__ == "__main__":
    main("--apply" in sys.argv)
