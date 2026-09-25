"""미션 브리핑(KMISSION) 번역을 예산·조판 안으로 «압축»한다.

단계를 순서대로 적용하고, 매 단계마다 통과하는지 확인한다. 통과하면 거기서 멈춘다.
  1) 줄 끝 공백 제거 · 이중 공백 정리
  2) 문장부호 뒤 공백 제거 (부호 자체는 남긴다 — [[feedback_no_space_after_punct]])
  3) 문단 들여쓰기 전각공백(　) 제거     ← 2바이트씩 준다
  4) 22칸 재조판 (제어코드 묶음 단위)

여기서도 안 되면 «문장을 줄여야 하는 것»으로 보고한다.
"""
import io, os, re, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from fill_tsv import ncells, nbytes, split_lines
from fix_pending import reflow, LEADCTL

MAXCELL = 22
PUNCT = ",.!?、。！？…"


def stage1(kr):
    out = []
    for l, s in split_lines(kr):
        m = LEADCTL.match(l)
        t = re.sub(r"[ ]{2,}", " ", m.group(2)).rstrip(" ")
        out.append(m.group(1) + t + s)
    return "".join(out)


def stage2(kr):
    out = []
    for l, s in split_lines(kr):
        m = LEADCTL.match(l)
        t = re.sub(r"(?<=[%s]) (?=\S)" % re.escape(PUNCT), "", m.group(2))
        out.append(m.group(1) + t + s)
    return "".join(out)


def stage3(kr):
    out = []
    for l, s in split_lines(kr):
        m = LEADCTL.match(l)
        t = m.group(2)
        if t.startswith("　"):
            t = t[1:]
        out.append(m.group(1) + t + s)
    return "".join(out)


def ok(kr, bud, orig):
    if nbytes(kr) > bud:
        return False
    if any(ncells(l) > MAXCELL for l, _ in split_lines(kr)):
        return False
    if bud == 127 and len(split_lines(kr)) > len(split_lines(orig)):
        return False
    return True


def squeeze(kr, bud, orig):
    cap = len(split_lines(orig)) if bud == 127 else None
    cands = [kr]
    for f in (stage1, stage2, stage3):
        cands.append(f(cands[-1]))
    for c in cands:
        for v in (c, reflow(c, cap) or c):
            if ok(v, bud, orig):
                return v
    return None


def main(apply_it=False):
    rows, order = {}, {}
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))):
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            rows[int(c[0])] = c
            order[int(c[0])] = p
    pend = [l.rstrip("\n").split("\t")
            for l in list(io.open(os.path.join("my files", "문제_미병합.tsv"),
                                  encoding="utf-8"))[1:]]
    fixed, stuck = {}, []
    for r in pend:
        if r[1] != "미션-브리핑" or not r[5].strip():
            continue
        rid, bud, orig, kr = int(r[0]), int(r[2]), r[4], r[5]
        got = squeeze(kr, bud, orig)
        if got is None:
            stuck.append((rid, r[3]))
        else:
            fixed[rid] = got
    print("압축으로 해결 %d / 남는 것 %d" % (len(fixed), len(stuck)))
    for rid, why in stuck:
        print("   id %d — %s" % (rid, why))
    if not apply_it:
        print("\n드라이런 — 쓰지 않았다. 적용하려면 --apply")
        return
    for rid, kr in fixed.items():
        rows[rid][7] = kr
    hdr = "id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n"
    for p in sorted(set(order.values())):
        ids = [int(l.split("\t")[0]) for l in list(io.open(p, encoding="utf-8"))[1:]]
        io.open(p, "w", encoding="utf-8", newline="\n").writelines(
            [hdr] + ["\t".join(rows[i]) + "\n" for i in ids])
    print("적용 완료 — %d행" % len(fixed))


if __name__ == "__main__":
    main("--apply" in sys.argv)
