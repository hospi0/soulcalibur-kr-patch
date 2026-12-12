"""전체 빌드 — 폰트 + 텍스트(1ST_READ 재배치 포함).

## 1ST_READ 재배치
개별 문자열 예산에 눌리지 않도록 **run 단위로 다시 깐다**.
  - run = 사이에 NUL 말고 다른 데이터가 없는 연속 항목들. run 안은 통째로 다시 써도 안전하다.
  - run 에 안 들어가는 문자열은 **다른 run 의 남는 자리**로 옮긴다.
  - 문자열이 움직이므로 **그것을 가리키는 모든 u32 포인터를 갱신**한다.
    ⚠️참조를 하나라도 놓치면 그 자리에 «다른 문장»이 나온다 → 참조 완전성을 먼저 확인한다.

## KMISSION / KGALLERY
예산 안에 들어가므로 **제자리 교체**만 한다(주소가 안 바뀌니 포인터도 손대지 않는다).

출력: work/build/{1ST_READ.BIN, CINIT.DAT, KMISSION.DAT, KGALLERY.DAT} + work/charmap.json
"""
import io, os, re, sys, glob, struct, collections

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
import bdf
from sclz import decompress, compress
from krmap import assign, jis2idx, sjis2jis
from font import FONT_OFF, FONT_CSIZE, GLYPH, CELL_W, CELL_H, ROWB, NGLYPH
from check_chars import ESC

BASE = 0x8C010000
BDF_PATH = r"C:\claude\utils\font\Galmuri-v2.40.3\Galmuri14.bdf"
CELL_X0, CELL_Y0 = 3, 1
BLANK = "<빈줄>"
WARN = []   # 치명적이지 않은 경고(빌드는 계속한다)
REGIONS = {"1ST_READ.BIN": [(0x0F3C00, 0x100000), (0x10A000, 0x124000)]}
ESCSEQ = re.compile(r"\\x([0-9A-Fa-f]{2})|\\r|\\n|\\t|\\\\")


# ---------- 입력 ----------
EXCLUDE = set()          # 12-11: 덮어쓰기 표를 다시 계산할 때 그 표 자체는 빼고 읽음(tools/series_apply.py)

# 전프로젝트 규칙(12-11 점검에서 빠진 것 발견): 문장부호 바로 뒤 공백 1칸(반각·전각) 삭제. 2칸 이상 채움 공백은 둠.
# 제어 이스케이프(\xNN·\r·\n)로 쪼갠 조각마다. 예외: 원문에도 «그 부호 + 공백»이 있으면 그 부호는 둠(원문 배치·값 칸).
PUNCT = ',.!?:;)]}\'"~、。，．！？：；）］｝」』】〉》”’…‥・·～〜♪♥'
_PR = re.compile('([' + re.escape(PUNCT) + '])[ 　](?![ 　])')
_PSPLIT = re.compile(r'(\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\)')


def squeeze(kr, orig=''):
    keep = {ch for ch in PUNCT if (ch + ' ') in orig or (ch + '　') in orig}
    def sub(m): return m.group(0) if m.group(1) in keep else m.group(1)
    return ''.join(p if _PSPLIT.fullmatch(p) else _PR.sub(sub, p) for p in _PSPLIT.split(kr))


def load_rows(raw=False):
    rows = []
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))) + sorted(glob.glob(os.path.join("work", "tr_extra", "sc_*.tsv"))):  # 12-10: 내가 추가한 표는 work/tr_extra(my files 는 사용자 폴더)
        if os.path.basename(p) in EXCLUDE: continue
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            rows.append({"id": int(c[0]), "file": c[1], "off": int(c[2], 16),
                         "len": int(c[3]), "bud": int(c[4]), "group": c[5],
                         "orig": c[6], "kr": c[7] if raw else squeeze(c[7], c[6])})
    # 12-11: 같은 id 가 다시 나오면 «나중 표»(work/tr_extra 덮어쓰기 표)가 이김 — my files 는 사용자 폴더라 못 고침
    last = {}
    for i, r in enumerate(rows): last[r["id"]] = i
    return [r for i, r in enumerate(rows) if last[r["id"]] == i]


def encode(esc, cmap):
    out = bytearray()
    i, n = 0, len(esc)
    while i < n:
        m = ESCSEQ.match(esc, i)
        if m:
            g = m.group(0)
            out.append(int(m.group(1), 16) if m.group(1) else
                       {"\\r": 0x0D, "\\n": 0x0A, "\\t": 0x09, "\\\\": 0x5C}[g])
            i = m.end(); continue
        ch = esc[i]; i += 1
        if ch in cmap:
            out += bytes.fromhex(cmap[ch]["sjis"])
        else:
            out += ch.encode("cp932")
    return bytes(out)


# ---------- 폰트 ----------
def build_font(cmap):
    cinit = open(os.path.join("work", "orig", "CINIT.DAT"), "rb").read()
    font, end = decompress(cinit, FONT_OFF)
    assert end - FONT_OFF == FONT_CSIZE and len(font) == NGLYPH * GLYPH
    f = bytearray(font)
    g = bdf.load(BDF_PATH)
    miss = [ch for ch in cmap if ord(ch) not in g]
    if miss:
        raise SystemExit("BDF 에 없는 글자: %s" % "".join(miss[:20]))
    for ch, info in sorted(cmap.items()):
        w, h, xo, yo, rows = g[ord(ch)]
        b = info["idx"] * GLYPH
        for y in range(CELL_H):
            f[b + y * ROWB: b + y * ROWB + ROWB] = b"\0" * ROWB
        for ry, bits in enumerate(rows):
            cy = CELL_Y0 + ry
            if not (0 <= cy < CELL_H):
                continue
            for rx in range(w):
                if (bits >> (w - 1 - rx)) & 1:
                    cx = CELL_X0 + rx
                    if 0 <= cx < CELL_W:
                        f[b + cy * ROWB + cx // 8] |= 0x80 >> (cx % 8)
    return cinit, bytes(f)


# ---------- 포인터 ----------
def pointer_index(data):
    idx = collections.defaultdict(list)
    for i in range(0, len(data) - 3, 4):
        idx[struct.unpack_from("<I", data, i)[0]].append(i)
    return idx


def make_runs(items, data, lo, hi):
    """★참조가 없는 항목은 «고정»이다 — 옮기면 그것을 읽는 다른 경로가 깨진다.
    고정 항목에서 run 을 끊어 그 자리를 아무도 밟지 않게 한다."""
    es = sorted(items, key=lambda r: r["off"])
    out, cur, prev_end = [], [], None
    for r in es:
        brk = (cur and prev_end is not None and any(data[prev_end:r["off"]]))
        if brk or (cur and (r["pin"] or cur[-1]["pin"])):
            out.append((cur, prev_end)); cur = []
        cur.append(r)
        prev_end = r["off"] + r["len"] + 1
    if cur:
        out.append((cur, prev_end))
    res = []
    for its, end in out:
        e = end
        while e < hi and data[e] == 0:
            e += 1
        res.append({"items": its, "start": its[0]["off"], "end": e})
    return res


def build_1st_read(rows, cmap, report):
    data = bytearray(open(os.path.join("work", "orig", "1ST_READ.BIN"), "rb").read())
    orig = bytes(data)
    pidx = pointer_index(orig)
    mine = [r for r in rows if r["file"] == "1ST_READ.BIN"]
    for r in mine:
        t = "" if r["kr"] == BLANK else r["kr"]
        r["bytes"] = encode(t, cmap) if r["kr"] else orig[r["off"]:r["off"] + r["len"]]
        r["refs"] = pidx.get(BASE + r["off"], [])
        r["pin"] = not r["refs"]          # 참조를 못 찾은 것은 옮기지 않는다

    # ★문자열 «중간»을 가리키는 포인터가 있으면 그 항목의 시작이 틀린 것이다 — 중단
    starts = {r["off"]: r for r in mine}
    spans = sorted((r["off"], r["off"] + r["len"], r["id"]) for r in mine)
    for lo, hi in REGIONS["1ST_READ.BIN"]:
        for v, ps in pidx.items():
            if not (BASE + lo <= v < BASE + hi):
                continue
            off = v - BASE
            if off in starts:
                continue
            for a, b, rid in spans:
                if a < off <= b:
                    report.append("id %d 의 «중간» %06X 을 가리키는 포인터가 있다 "
                                  "— 항목 시작이 틀렸다" % (rid, off))
                    break

    runs = []
    for lo, hi in REGIONS["1ST_READ.BIN"]:
        runs += make_runs([r for r in mine if lo <= r["off"] < hi], orig, lo, hi)

    # 1차: run 안에 순서대로 깐다. 넘치면 큰 것부터 뺀다.
    placed, evicted, holes = {}, [], []
    for run in runs:
        need = sum(len(r["bytes"]) + 1 for r in run["items"])
        avail = run["end"] - run["start"]
        keep = list(run["items"])
        out = []
        while need > avail and any(not r["pin"] for r in keep):
            k = max([r for r in keep if not r["pin"]], key=lambda r: len(r["bytes"]))
            keep.remove(k); out.append(k); need -= len(k["bytes"]) + 1
        if need > avail:
            # 고정 항목만 남아 더 뺄 수 없다 → 그 항목은 «원문 그대로» 둔다
            for r in keep:
                if r["pin"] and len(r["bytes"]) + 1 > r["len"] + 1:
                    WARN.append("id %d 는 고정인데 번역이 더 길다 (%d > %d) — 원문 유지"
                                % (r["id"], len(r["bytes"]), r["len"]))
                    need -= len(r["bytes"]) + 1
                    r["bytes"] = orig[r["off"]:r["off"] + r["len"]]
                    need += len(r["bytes"]) + 1
        p = run["start"]
        for r in run["items"]:
            if r in keep:
                placed[r["id"]] = p
                p += len(r["bytes"]) + 1
        evicted += out
        if p < run["end"]:
            holes.append([p, run["end"]])
    global HOLES
    HOLES = holes                      # 12-11: 자막 이식 덩이를 둘 빈칸(2차 배치 뒤 남은 것)
    # 2차: 쫓겨난 것을 남는 자리에 (큰 것부터 first-fit)
    holes.sort(key=lambda h: -(h[1] - h[0]))
    for r in sorted(evicted, key=lambda r: -len(r["bytes"])):
        n = len(r["bytes"]) + 1
        for h in holes:
            if h[1] - h[0] >= n:
                placed[r["id"]] = h[0]; h[0] += n
                break
        else:
            report.append("id %d 를 놓을 자리가 없다 (%d B)" % (r["id"], n))
    # 쓰기: run 범위를 0 으로 지우고 새로 깐다
    for run in runs:
        data[run["start"]:run["end"]] = b"\0" * (run["end"] - run["start"])
    for r in mine:
        p = placed.get(r["id"])
        if p is None:
            continue
        data[p:p + len(r["bytes"])] = r["bytes"]
        data[p + len(r["bytes"])] = 0
    # 포인터 갱신
    moved = 0
    for r in mine:
        p = placed.get(r["id"])
        if p is None or p == r["off"]:
            continue
        moved += 1
        for q in r["refs"]:
            struct.pack_into("<I", data, q, BASE + p)
    return bytes(data), orig, placed, moved, runs


def patch_inplace(fname, rows, cmap, report):
    data = bytearray(open(os.path.join("work", "orig", fname), "rb").read())
    for r in rows:
        if r["file"] != fname or not r["kr"]:
            continue
        b = encode("" if r["kr"] == BLANK else r["kr"], cmap)
        if len(b) > r["bud"]:
            report.append("%s id %d 예산 초과 %d > %d" % (fname, r["id"], len(b), r["bud"]))
            continue
        data[r["off"]:r["off"] + r["bud"] + 1] = b + b"\0" * (r["bud"] + 1 - len(b))
    return bytes(data)


def main():
    rows = load_rows()
    syl = set()
    for r in rows:
        if r["kr"] and r["kr"] != BLANK:
            syl |= {ch for ch in ESC.sub("", r["kr"]) if "가" <= ch <= "힣"}
    import subs_jp                     # 12-11: 북미판 승리·등장 대사 자막 이식 — 자막 음절도 글자표에
    syl |= subs_jp.syllables()
    cmap = assign(sorted(syl))
    print("한글 %d종 배정 → work/charmap.json" % len(cmap))

    report = []
    cinit, font_kr = build_font(cmap)
    enc = compress(font_kr)
    assert decompress(enc, 0)[0] == font_kr, "폰트 재압축 왕복 실패"
    if len(enc) > FONT_CSIZE + 1217:
        raise SystemExit("압축 폰트가 CINIT 여유를 넘는다: %d" % len(enc))
    nc = bytearray(cinit)
    nc[FONT_OFF:FONT_OFF + FONT_CSIZE] = enc + b"\0" * (FONT_CSIZE - len(enc))
    print("폰트 재압축 %d B / 원본 %d B" % (len(enc), FONT_CSIZE))

    new1, orig1, placed, moved, runs = build_1st_read(rows, cmap, report)
    print("1ST_READ 재배치: run %d개, 옮긴 문자열 %d개" % (len(runs), moved))
    new1 = bytearray(new1)
    sub_exempt, sub_info = subs_jp.build(new1, cmap, encode, HOLES)
    new1 = bytes(new1)

    km = patch_inplace("KMISSION.DAT", rows, cmap, report)
    kg = patch_inplace("KGALLERY.DAT", rows, cmap, report)

    # ---- 검증 ----
    n_ok = 0
    for r in rows:
        if r["file"] != "1ST_READ.BIN":
            continue
        p = placed.get(r["id"])
        if p is None:
            report.append("id %d 배치 안 됨" % r["id"]); continue
        got = new1[p:p + len(r["bytes"])]
        if got != r["bytes"] or new1[p + len(r["bytes"])] != 0:
            report.append("id %d 되읽기 불일치 @%06X" % (r["id"], p)); continue
        n_ok += 1
    # run 밖 바이트는 그대로여야 한다
    mask = bytearray(len(orig1))
    for run in runs:
        mask[run["start"]:run["end"]] = b"\1" * (run["end"] - run["start"])
    ptrpos = set()
    for r in rows:
        if r["file"] == "1ST_READ.BIN":
            for q in r["refs"]:
                ptrpos.update(range(q, q + 4))
    ptrpos.update(sub_exempt)          # 12-11: 자막 이식이 바꾼 리터럴 2개
    diff = [i for i in range(len(orig1))
            if orig1[i] != new1[i] and not mask[i] and i not in ptrpos]
    if diff:
        report.append("run·포인터 밖에서 %d 바이트가 바뀌었다 (첫 %06X)" % (len(diff), diff[0]))
    print("1ST_READ 되읽기 검증 %d / %d" % (n_ok, sum(1 for r in rows if r['file'] == '1ST_READ.BIN')))

    if report:
        print("\n⚠️문제 %d건 — 쓰지 않았다" % len(report))
        for x in report[:25]:
            print("  ", x)
        return
    os.makedirs(os.path.join("work", "build"), exist_ok=True)
    for name, blob in (("1ST_READ.BIN", new1), ("CINIT.DAT", bytes(nc)),
                       ("KMISSION.DAT", km), ("KGALLERY.DAT", kg)):
        open(os.path.join("work", "build", name), "wb").write(blob)
        print("→ work/build/%s (%d B)" % (name, len(blob)))
    # 엔딩 자막은 «그래픽»이라 별도 경로로 만든다
    import kending_render, kending_build
    kending_render.main()
    kending_build.main()


if __name__ == "__main__":
    main()
