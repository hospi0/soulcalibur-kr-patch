"""미병합 행 중 «예산 초과가 아닌» 것들을 일괄 처리한다.

1. 미번역(빈 kr) — 앞줄에 내용이 흡수된 «의도적 빈 줄»이면 명시적 빈 문자열로 채운다.
   그냥 비워 두면 그 줄에 **원문 일본어가 그대로 남는다.**
2. 22칸 초과 / 줄 수 불일치 — 제어코드(색) 묶음마다 다시 흘려 22칸에 맞춘다.
   ★같은 제어코드를 가진 «연속 줄»을 한 묶음으로 보고, 나뉜 줄에도 그 코드를 붙인다
     (원문 색을 잃지 않게).
   ★지도 목표 문구(예산 127)는 원문이 전부 1~2줄이므로 **줄 수를 늘리지 않는다**.
3. 제어코드 변경 — 2 의 재조판으로 자연히 «묶음 단위»로 복원된다.

고칠 수 없는 행(줄여야 하는 것)은 그대로 두고 보고한다.
"""
import io, os, re, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from fill_tsv import ncells, nbytes, split_lines

LEADCTL = re.compile(r"^((?:\\x[0-9A-Fa-f]{2})*)(.*)$", re.S)
MAXCELL = 22

# 앞줄에 내용이 흡수돼 «비워야 하는» 뮤지엄 해설 줄
EMPTY_ON_PURPOSE = [655, 668, 711, 712, 728, 729, 740, 782, 783, 784,
                    842, 862, 863, 864, 881, 889, 892, 928, 929, 949]


def indent_of(s):
    i = 0
    while i < len(s) and s[i] in ("　", " "):
        i += 1
    return s[:i]


def reflow(kr, cap=None):
    """제어코드 묶음마다 22칸으로 다시 흘린다. cap 이 있으면 총 줄 수를 넘기지 않는다."""
    pairs = split_lines(kr)
    sep_last = pairs[-1][1]
    items = [(LEADCTL.match(l).group(1), LEADCTL.match(l).group(2), s) for l, s in pairs]
    out = []
    i, n = 0, len(items)
    while i < n:
        pre, txt, sep = items[i]
        if txt.strip() == "":
            out.append((pre, txt, sep)); i += 1; continue
        j = i
        while j < n and items[j][0] == pre and items[j][1].strip() != "":
            j += 1
        run = items[i:j]
        head = indent_of(run[0][1])
        cont = indent_of(run[1][1]) if len(run) > 1 else ""
        # 한국어 줄바꿈은 «띄어쓰기 자리»에서 일어났으므로 이어 붙일 때 공백을 되살린다.
        # 다만 닫는 부호로 시작하는 줄 앞에는 넣지 않는다.
        parts = [run[0][1][len(head):]]
        for r in run[1:]:
            t = r[1][len(indent_of(r[1])):]
            if t and (t[0] in "」』）。、，,.!！?？…" or parts[-1].endswith(" ")):
                parts.append(t)
            else:
                parts.append(" " + t)
        body = "".join(parts)
        lines, cur, empty = [], head, True
        for t in body.split(" "):
            cand = cur + t if empty else cur + " " + t
            if empty or ncells(cand) <= MAXCELL:
                cur, empty = cand, False
            else:
                lines.append(cur); cur, empty = cont + t, False
        lines.append(cur)
        sep_run = run[-1][2]
        for k, l in enumerate(lines):
            out.append((pre, l, run[k][2] if k < len(run) else sep_run))
        i = j
    if cap is not None and len(out) > cap:
        return None
    return "".join(p + t + s for p, t, s in out[:-1]) + \
           out[-1][0] + out[-1][1] + sep_last


def main(apply_it=False):
    rows = {}
    order = {}
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))):
        for k, l in enumerate(list(io.open(p, encoding="utf-8"))[1:]):
            c = l.rstrip("\n").split("\t")
            rows[int(c[0])] = c
            order[int(c[0])] = p

    pend = [l.rstrip("\n").split("\t")
            for l in list(io.open(os.path.join("my files", "문제_미병합.tsv"), encoding="utf-8"))[1:]]
    fixed, stuck = {}, []
    for r in pend:
        rid, why, orig, kr = int(r[0]), r[6], r[7], r[8]
        if why.startswith("예산"):
            continue
        if why == "미번역":
            if rid in EMPTY_ON_PURPOSE:
                fixed[rid] = "<빈줄>"     # 명시적 «빈 줄» (빌더가 길이 0 으로 넣는다)
            else:
                stuck.append((rid, why, "번역이 없다"))
            continue
        cap = len(split_lines(orig)) if int(r[4]) == 127 else None
        got = reflow(kr, cap)
        if got is None:
            stuck.append((rid, why, "%d줄 안에 못 담는다 — 문장을 줄여야 한다" % cap)); continue
        bad = [ncells(l) for l, _ in split_lines(got) if ncells(l) > MAXCELL]
        if bad:
            stuck.append((rid, why, "재조판해도 %d칸 — 문장을 줄여야 한다" % max(bad))); continue
        nb = nbytes(got)
        if nb > int(r[4]):
            stuck.append((rid, why, "재조판 후 예산 초과 %d > %s" % (nb, r[4]))); continue
        fixed[rid] = got

    print("고칠 수 있는 행 %d / 남는 행 %d" % (len(fixed), len(stuck)))
    for rid, why, msg in stuck[:20]:
        print("   id %d (%s) — %s" % (rid, why, msg))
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
