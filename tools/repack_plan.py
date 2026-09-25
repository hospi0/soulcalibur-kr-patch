"""«연속 항목 묶음(run)» 단위 재배치가 예산 문제를 얼마나 푸는지 계산한다.

- run = 사이에 **NUL 말고 다른 데이터가 없는** 연속 항목들.
  run 안에서는 문자열을 다시 촘촘히 깔고 포인터만 갱신하면 되므로
  «run 전체 바이트»만 지키면 개별 항목 길이는 자유롭다.
- run 을 넘어서는 이동은 다른 데이터를 밟으므로 하지 않는다.
"""
import io, os, sys, glob, collections

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from ptrmap import entries
from fill_tsv import nbytes

BLANK = "<빈줄>"


def krmap():
    out = {}
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))):
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            out[int(c[0])] = c[7]
    return out


def rejected():
    out = {}
    for p in sorted(glob.glob(os.path.join("my files", "번역완료", "*.tsv"))):
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            if len(c) >= 8 and c[7].strip():
                kr = c[7]
                if c[6].replace("\\\\", "\\") != c[6]:
                    kr = kr.replace("\\\\", "\\")
                for a, b in (("·", "・"), ("–", "―"), ("—", "―")):
                    kr = kr.replace(a, b)
                out[int(c[0])] = kr
    return out


def runs(fname, lo, hi, ent, data):
    es = sorted([(o, l, rid) for rid, (f, o, l, g) in ent.items()
                 if f == fname and lo <= o < hi])
    out, cur, prev_end = [], [], None
    for o, l, rid in es:
        if cur is not None and prev_end is not None:
            gap = data[prev_end:o]
            if any(gap):                      # 다른 데이터가 끼면 run 을 끊는다
                out.append((cur, prev_end)); cur = []
        cur.append((o, l, rid))
        prev_end = o + l + 1
    if cur:
        out.append((cur, prev_end))
    # run 의 «쓸 수 있는 총 바이트» = 마지막 항목 뒤 NUL 패딩까지
    res = []
    for items, end in out:
        e = end
        while e < hi and data[e] == 0:
            e += 1
        res.append((items, items[0][0], e))
    return res


def main():
    ent = entries()
    kr = krmap()
    rej = rejected()
    data = open(os.path.join("work", "orig", "1ST_READ.BIN"), "rb").read()
    REG = [(0x0F3C00, 0x100000), (0x10A000, 0x124000)]
    tot_run = fit = nofit = 0
    fixed = collections.Counter()
    still = []
    for lo, hi in REG:
        for items, s, e in runs("1ST_READ.BIN", lo, hi, ent, data):
            tot_run += 1
            avail = e - s
            need = 0
            probs = []
            for o, l, rid in items:
                t = kr.get(rid) or rej.get(rid) or ""
                if t == BLANK:
                    t = ""
                need += (nbytes(t) if t else l) + 1
                if t and nbytes(t) > int(l):
                    probs.append(rid)
            if need <= avail:
                fit += 1
                for rid in probs:
                    fixed[ent[rid][3]] += 1
            else:
                nofit += 1
                still += probs
    print("run %d개  —  한글이 들어가는 run %d / 넘치는 run %d" % (tot_run, fit, nofit))
    print("run 재배치로 풀리는 예산 문제: %d건" % sum(fixed.values()))
    for g, n in fixed.most_common():
        print("   %-12s %d" % (g, n))
    print("여전히 넘치는 항목: %d건" % len(still))


if __name__ == "__main__":
    main()
