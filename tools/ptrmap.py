"""문자열 → 그것을 가리키는 포인터를 전수 찾는다 (참조 완전성 조사).

재배치를 하려면 **모든 참조를 빠짐없이** 알아야 한다. 하나라도 놓치면
그 참조는 옛 자리를 가리켜 «다른 문장»이 나온다.

- 1ST_READ.BIN: 포인터는 절대주소 `0x8C010000 + 파일오프셋`
- KMISSION/KGALLERY: 파일이 동적 주소에 올라가므로 참조는 **파일 안의 상대 오프셋**일 것이다
  (u32 리틀엔디언으로 훑어 확인한다)
"""
import io, os, struct, sys, glob, collections

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)

BASE = 0x8C010000


def entries():
    """id -> (file, offset, len, group)"""
    out = {}
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))):
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            out[int(c[0])] = (c[1], int(c[2], 16), int(c[3]), c[5])
    return out


def index_u32(data):
    """값 -> [그 값이 나오는 오프셋들] (4바이트 정렬만)"""
    idx = collections.defaultdict(list)
    for i in range(0, len(data) - 3, 4):
        idx[struct.unpack_from("<I", data, i)[0]].append(i)
    return idx


def main():
    ent = entries()
    files = {}
    for f in set(v[0] for v in ent.values()):
        files[f] = open(os.path.join("work", "orig", f), "rb").read()
    idx = {f: index_u32(d) for f, d in files.items()}

    stat = collections.defaultdict(lambda: [0, 0, 0])   # group -> [전체, 참조있음, 참조수합]
    norefs = collections.defaultdict(list)
    refs = {}
    for rid, (f, off, ln, grp) in sorted(ent.items()):
        if f == "1ST_READ.BIN":
            cand = idx[f].get(BASE + off, [])
        else:
            cand = idx[f].get(off, [])
        refs[rid] = cand
        s = stat[grp]
        s[0] += 1
        if cand:
            s[1] += 1; s[2] += len(cand)
        else:
            norefs[grp].append(rid)
    print("%-14s %6s %8s %8s %s" % ("그룹", "항목", "참조있음", "참조수", "비율"))
    for g, (n, r, t) in sorted(stat.items(), key=lambda x: -x[1][0]):
        print("%-14s %6d %8d %8d %5.1f%%" % (g, n, r, t, 100.0 * r / n))
    print()
    for g, lst in sorted(norefs.items(), key=lambda x: -len(x[1])):
        print("참조 못 찾은 %-12s %4d개  예: %s" % (g, len(lst), lst[:12]))
    return refs


if __name__ == "__main__":
    main()
