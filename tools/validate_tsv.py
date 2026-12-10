"""`my files/sc_*.tsv` (병합된 현재 상태)를 검사하고 남은 문제를 표로 낸다.

여기가 **단일 기준**이다. 병합·수정을 한 뒤에는 항상 이걸 돌린다.

검사
  A. 예산(byte) — 한글은 전각과 같은 2바이트
  B. 글리프 도달 — 한글 아닌 글자는 «게임 경로»로 폰트에 닿고 잉크가 있어야 한다
  C. 제어코드 — 연속 중복을 접은 «색 순서»가 원문과 같아야 한다
  D. 미션-브리핑 한 줄 22칸
  E. 지도 목표 문구(예산 127)는 원문이 1~2줄뿐이라 줄 수를 늘리면 잘릴 수 있다
  F. 빈 kr = 미번역 (그 줄에 원문 일본어가 남는다)
"""
import io, os, re, sys, glob, collections

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from fill_tsv import ncells, nbytes, split_lines
from check_chars import font_ink, classify, ESC

LEADCTL = re.compile(r"^((?:\\x[0-9A-Fa-f]{2})*)(.*)$", re.S)
MAXCELL = 22
BLANK = "<빈줄>"
NORMALIZE = [("·", "・"), ("–", "―"), ("—", "―")]


def colors(esc):
    out = []
    for l, _ in split_lines(esc):
        m = LEADCTL.match(l)
        if m.group(2).strip() == "":
            continue
        if not out or out[-1] != m.group(1):
            out.append(m.group(1))
    return out


def rejected():
    """번역완료 폴더에 있으나 검사에 걸려 못 넣은 번역 (id -> kr)."""
    out = {}
    for p in sorted(glob.glob(os.path.join("my files", "번역완료", "*.tsv"))):
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            if len(c) >= 8 and c[7].strip():
                kr = c[7]
                if c[6].count("\\") and c[6].replace("\\\\", "\\") != c[6]:
                    kr = kr.replace("\\\\", "\\")
                for a, b in NORMALIZE:
                    kr = kr.replace(a, b)
                out[int(c[0])] = kr
    return out


def main():
    ink = font_ink()
    rej = rejected()
    probs = []
    cnt = collections.Counter()
    total = done = 0
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))) + sorted(glob.glob(os.path.join("work", "tr_extra", "sc_*.tsv"))):  # 12-10: 내가 추가한 표는 work/tr_extra(my files 는 사용자 폴더)
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            total += 1
            rid, bud, grp, orig, kr = int(c[0]), int(c[4]), c[5], c[6], c[7]
            if kr == "":
                r = rej.get(rid, "")
                if r:
                    nb = nbytes(r)
                    why = ("예산 초과 %d > %d (%+d B)" % (nb, bud, nb - bud)
                           if nb > bud else "조판 불가(폭/줄수)")
                else:
                    why = "미번역"
                cnt[why.split()[0]] += 1
                probs.append((rid, grp, bud, why, orig, r))
                continue
            done += 1
            if kr == BLANK:
                continue

            def bad(why):
                cnt[why.split()[0]] += 1
                probs.append((rid, grp, bud, why, orig, kr))

            nb = nbytes(kr)
            if nb > bud:
                bad("예산 초과 %d > %d (%+d B)" % (nb, bud, nb - bud)); continue
            miss = [ch for ch in ESC.sub("", kr)
                    if classify(ch, ink)[0] in ("noglyph", "nocp932")]
            if miss:
                bad("글리프 없음 %r" % (sorted(set(miss))[:4],)); continue
            if colors(kr) != colors(orig):
                bad("제어코드 색 순서 %s -> %s" % (colors(orig), colors(kr))); continue
            if grp == "미션-브리핑":
                over = [(k, ncells(x)) for k, (x, _) in enumerate(split_lines(kr))
                        if ncells(x) > MAXCELL]
                if over:
                    bad("%d번째 줄 %d칸 (상한 22)" % over[0]); continue
                if bud == 127 and len(split_lines(kr)) > len(split_lines(orig)):
                    bad("목표 문구가 %d줄 (원문 %d줄) - 잘릴 수 있다"
                        % (len(split_lines(kr)), len(split_lines(orig)))); continue
    print("전체 %d행 / 번역 %d행 (%.1f%%) / 문제 %d행"
          % (total, done, 100.0 * done / total, len(probs)))
    for k, v in cnt.most_common():
        print("   %-14s %d" % (k, v))
    rep = os.path.join("work", "문제_미병합.tsv")   # 12-10: my files 는 사용자 폴더
    with io.open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write("id\tgroup\tbudget\t사유\torig\tkr_거부됨\n")
        for r in probs:
            f.write("%d\t%s\t%d\t%s\t%s\t%s\n" % r)
    print("→ %s" % rep)


if __name__ == "__main__":
    main()
