"""`my files/번역완료/*.tsv` 를 검증하고 `my files/` 로 병합한다.

⚠️남이 채워 온 표를 그대로 믿지 않는다. 검사에 걸린 행은 **병합하지 않고 보고**한다
([[feedback_builder_silently_drops_unmatched_rows]] — 조용히 버리지도 않는다).

검사
 1. id·file·offset·len·budget·group·orig 가 **ROM 에서 새로 뽑은 것과 동일**한가
 2. `kr` 이 비어 있지 않은가
 3. 제어코드(`\\xNN`)의 **개수와 순서**가 원문과 같은가
 4. 줄 수(`\\n`)가 원문과 같은가
 5. `budget` 바이트를 넘지 않는가
 6. 인코딩 불가 문자가 없는가
 7. (미션-브리핑) 한 줄 22칸을 넘지 않는가 — 상자 폭이 실측된 화면만
"""
import io, os, re, sys, glob, shutil

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
import extract_text as EX
from fill_tsv import ncells, nbytes, split_lines

SRC = os.path.join("my files", "번역완료")
DST = "my files"
CTL = re.compile(r"\\x([0-9A-Fa-f]{2})")
WIDTH_CHECKED = {"미션-브리핑": 22}
_pending = []
# 게임 폰트(JIS X 0208)에 없는 문자 → 같은 뜻의 JIS 문자
NORMALIZE = [
    ("·", "・"),   # · 가운뎃점 → ・
    ("–", "―"),   # – → ―
    ("—", "―"),   # — → ―
    ("‘", "‘"),
]
import collections as _c
normalized = _c.Counter()


def reference():
    """ROM 에서 다시 뽑은 기준 표 (id -> 열 0~6)."""
    cache, rows = {}, []
    for fname, a, b, group in EX.REGIONS:
        if fname not in cache:
            cache[fname] = open(os.path.join("work", "orig", fname), "rb").read()
        rows += EX.scan(cache[fname], a, b, group, fname)
    ref = {}
    for i, r in enumerate(rows, 1):
        ref[i] = [str(i), r["file"], "%06X" % r["off"], str(r["len"]),
                  str(r["budget"]), r["group"], r["orig"]]
    return ref


def main(apply_it=False):
    ref = reference()
    print("기준 표 %d행 (ROM 재추출)" % len(ref))
    problems, merged, empty = [], {}, 0
    unescaped = set()
    seen = set()
    for p in sorted(glob.glob(os.path.join(SRC, "*.tsv"))):
        name = os.path.basename(p)
        lines = [l.rstrip("\n") for l in io.open(p, encoding="utf-8")]
        for ln, line in enumerate(lines[1:], 2):
            c = line.split("\t")
            if len(c) < 8:
                problems.append("%s:%d 열이 %d개" % (name, ln, len(c))); continue
            rid = int(c[0])
            if rid in seen:
                problems.append("%s:%d id %d 중복" % (name, ln, rid)); continue
            seen.add(rid)
            if rid not in ref:
                problems.append("%s:%d 기준에 없는 id %d" % (name, ln, rid)); continue
            if c[:7] != ref[rid] and c[6].replace("\\\\", "\\") == ref[rid][6]:
                # 저장 과정에서 역슬래시가 두 번씩 들어간 파일 — orig·kr 을 같이 되돌린다
                c[6] = c[6].replace("\\\\", "\\")
                c[7] = c[7].replace("\\\\", "\\")
                unescaped.add(name)
            if c[:7] != ref[rid]:
                for k, (a, b) in enumerate(zip(c[:7], ref[rid])):
                    if a != b:
                        problems.append("%s:%d id %d 열%d 가 기준과 다르다 %r ≠ %r"
                                        % (name, ln, rid, k, a[:30], b[:30]))
                        break
                continue
            # 게임 폰트에 없는 «한국어 조판 문자»를 같은 뜻의 JIS 문자로 바꾼다
            for a, b in NORMALIZE:
                if a in c[7]:
                    c[7] = c[7].replace(a, b)
                    normalized[a] += 1
            kr, orig = c[7], c[6]

            def fail(why):
                problems.append("%s:%d id %d %s" % (name, ln, rid, why))
                _pending.append("\t".join(ref[rid][:6]) + "\t" + why + "\t" + orig + "\t" + kr + "\n")

            if kr.strip() == "":
                empty += 1
                _pending.append("\t".join(ref[rid][:6]) + "\t미번역\t" + orig + "\t\n")
                continue
            if CTL.findall(kr) != CTL.findall(orig):
                fail("제어코드가 %s → %s 로 바뀌었다" % (CTL.findall(orig), CTL.findall(kr))); continue
            if len(split_lines(kr)) != len(split_lines(orig)):
                fail("줄 수 %d ≠ 원문 %d" % (len(split_lines(kr)), len(split_lines(orig)))); continue
            nb, bud = nbytes(kr), int(c[4])
            if nb > bud:
                fail("예산 초과 %d > %d (%+d B)" % (nb, bud, nb - bud)); continue
            bad = [ch for ch in CTL.sub("", kr).replace("\\r", "").replace("\\n", "")
                   if not ("가" <= ch <= "힣") and not _ok(ch)]
            if bad:
                fail("인코딩 불가 문자 %r" % (bad[:4],)); continue
            lim = WIDTH_CHECKED.get(c[5])
            if lim:
                over = [(k, ncells(l)) for k, (l, _) in enumerate(split_lines(kr))
                        if ncells(l) > lim]
                if over:
                    fail("%d번째 줄이 %d칸 (상한 %d)" % (over[0][0], over[0][1], lim)); continue
            merged[rid] = kr

    if normalized:
        print("문자 정규화: %s" % ", ".join("%r x%d" % (k, v) for k, v in normalized.items()))
    if unescaped:
        print("⚠️역슬래시가 두 번 들어간 파일(자동 복구): %s" % ", ".join(sorted(unescaped)))
    print("검증 통과 %d행 / 빈 kr %d행 / 문제 %d건" % (len(merged), empty, len(problems)))
    for x in problems[:40]:
        print("  ", x)
    if len(problems) > 40:
        print("   … 외 %d건" % (len(problems) - 40))
    if not apply_it:
        print("\n드라이런 — 병합하지 않았다. 적용하려면 --apply")
        return

    # 기준 표를 그대로 다시 쓰고 kr 만 채운다 (열 훼손 원천 차단)
    os.makedirs("work/backup_tsv", exist_ok=True)
    for p in sorted(glob.glob(os.path.join(DST, "sc_*.tsv"))):
        shutil.copy2(p, os.path.join("work/backup_tsv", os.path.basename(p)))
    keep = {}
    for p in sorted(glob.glob(os.path.join(DST, "sc_*.tsv"))):
        for line in list(io.open(p, encoding="utf-8"))[1:]:
            c = line.rstrip("\n").split("\t")
            if len(c) >= 8 and c[7].strip():
                keep[int(c[0])] = c[7]
    keep.update(merged)                     # 새로 받은 번역이 우선
    hdr = "id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n"
    # 파일별 «어느 id 가 들어 있었는지»는 그대로 둔다(파일 이름의 의미를 지킨다).
    nfile = 0
    for p in sorted(glob.glob(os.path.join(DST, "sc_*.tsv"))):
        ids = [int(l.split("\t")[0]) for l in list(io.open(p, encoding="utf-8"))[1:]]
        io.open(p, "w", encoding="utf-8", newline="\n").writelines(
            [hdr] + ["\t".join(ref[i]) + "\t" + keep.get(i, "") + "\n" for i in ids])
        nfile += 1
    print("\n병합 완료 — TSV %d개, 번역된 행 %d / %d (%.1f%%)"
          % (nfile, len(keep), len(ref), 100.0 * len(keep) / len(ref)))
    print("원본 백업: work/backup_tsv/")

    # 못 넘긴 행을 «따로 표»로 남긴다 — 조용히 버리지 않는다
    rep = os.path.join(DST, "문제_미병합.tsv")
    with io.open(rep, "w", encoding="utf-8", newline="\n") as f:
        f.write("id\tfile\toffset\tlen\tbudget\tgroup\t사유\torig\tkr\n")
        for line in _pending:
            f.write(line)
    print("미병합 %d행 → %s" % (len(_pending), rep))


def _ok(ch):
    try:
        ch.encode("cp932"); return True
    except UnicodeEncodeError:
        return False


if __name__ == "__main__":
    main("--apply" in sys.argv)
