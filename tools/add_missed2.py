"""2차 추가 — 한 글자 기술명 23개.

기술명 표기는 번역자의 방식(한자 음독)을 따른다: 惑刃→혹인, 宿→숙.
⛔`凩` `雫` `柊` 는 일본 국자라 한국 한자음이 없다 → 일본어 훈독을 한글로.
예산은 2바이트뿐이지만 **포인터 참조가 있어 재배치로 옮길 수 있으므로** 길어도 된다.
"""
import io, os, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from extract_text import esc

KANJI = {
    0x10DF54: ("掛", "괘"),
    0x10DFA4: ("綴", "철"),
    0x10E10C: ("刈", "예"),
    0x10E200: ("拝", "배"),
    0x10E3E0: ("燻", "훈"),
    0x10E524: ("蹴", "축"),
    0x10E564: ("弾", "탄"),
    0x10E64C: ("霞", "하"),
    0x1101F4: ("烈", "열"),
    0x1102AC: ("幽", "유"),
    0x110360: ("蛍", "형"),
    0x110504: ("印", "인"),
    0x1107AC: ("徹", "철"),
    0x110940: ("誅", "주"),
    0x110CDC: ("宿", "숙"),
    0x11B4D4: ("葵", "규"),
    0x11B6AC: ("惑", "혹"),
    0x11BAD8: ("薊", "계"),
    0x11BB84: ("凩", "코가라시"),
    0x11BBCC: ("雹", "박"),
    0x11BC84: ("霙", "영"),
    0x11BC90: ("雫", "시즈쿠"),
    0x11C004: ("柊", "히이라기"),
}

# 원문과 «칸 수»를 맞춰야 하는 줄 — 아이콘이 고정 위치에 그려진다
ALIGN = {
    "4876": "홀드　입력　　　　슬라이드입력",
    "9008": "홀드　입력　　  방향버튼 뉴트럴",
}


def main(apply_it=False):
    d = open(os.path.join("work", "orig", "1ST_READ.BIN"), "rb").read()
    files = sorted(glob.glob(os.path.join("my files", "sc_*.tsv")))
    rows = {p: [l.rstrip("\n").split("\t") for l in io.open(p, encoding="utf-8")]
            for p in files}
    have = set()
    for p in files:
        for c in rows[p][1:]:
            if c[1] == "1ST_READ.BIN":
                have.add(int(c[2], 16))

    out = []
    for off, (jp, kr) in sorted(KANJI.items()):
        if off in have:
            continue
        e = d.find(b"\x00", off)
        raw = d[off:e]
        assert raw.decode("cp932") == jp, (hex(off), raw)
        pad = 0
        p = e
        while d[p] == 0:
            pad += 1; p += 1
        out.append([str(9100 + len(out) + 1), "1ST_READ.BIN", "%06X" % off,
                    str(len(raw)), str(len(raw) + pad - 1), "기술명", esc(raw), kr])
    print("한 글자 기술명 추가 %d개: %s" % (
        len(out), " ".join("%s→%s" % (r[6], r[7]) for r in out)))

    changed = 0
    for p in files:
        for c in rows[p][1:]:
            if c[0] in ALIGN and c[7] != ALIGN[c[0]]:
                print("정렬 교정 id%s : %r → %r" % (c[0], c[7], ALIGN[c[0]]))
                c[7] = ALIGN[c[0]]; changed += 1
    if not apply_it:
        print("\n드라이런 — 쓰지 않았다. 적용하려면 --apply")
        return
    for p in files:
        io.open(p, "w", encoding="utf-8", newline="\n").writelines(
            ["\t".join(c) + "\n" for c in rows[p]])
    np = os.path.join("my files", "sc_19.tsv")
    io.open(np, "w", encoding="utf-8", newline="\n").writelines(
        ["id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n"] +
        ["\t".join(r) + "\n" for r in out])
    print("→ %s (%d행), 정렬 교정 %d행" % (np, len(out), changed))


if __name__ == "__main__":
    main("--apply" in sys.argv)
