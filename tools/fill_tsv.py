"""번역 데이터를 TSV 의 `kr` 열에 채우고 검사한다.

번역 데이터 형식: `TR[id] = [블록, 블록, ...]`
  - `""`  = 빈 줄 (원문의 빈 줄과 1:1)
  - 그 외 = **문단 한 덩어리**(줄바꿈 없이 자연스러운 띄어쓰기로)
    → 빌더가 원문의 그 자리 «줄 수»에 맞춰 22칸 안으로 다시 흘린다.

줄 구분자(`\\r\\n` / `\\n`)와 **줄머리 제어코드**(`\\x01` `\\x02`), 들여쓰기는 원문에서 가져온다.
"""
import io, os, re, sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)

ESC = re.compile(r"\\x([0-9A-Fa-f]{2})|\\r|\\n|\\t|\\\\")
LEADCTL = re.compile(r"^((?:\\x[0-9A-Fa-f]{2})*)(.*)$", re.S)
MAXCELL = 22
ESC_BTN = re.compile(r"\\x08(?:\\x[0-9A-Fa-f]{2}|.)")


def split_lines(esc):
    """이스케이프 문자열 → [(줄, 구분자)]. 구분자는 '\\r\\n' / '\\n' / ''."""
    out = []
    parts = esc.split("\\n")
    for i, p in enumerate(parts):
        sep = "" if i == len(parts) - 1 else "\\n"
        if p.endswith("\\r"):
            p = p[:-2]
            sep = "\\r" + sep
        out.append((p, sep))
    return out


def ncells(s):
    """화면 칸 수. **반각 ASCII 는 0.5칸** — 게임이 외자 영역의 «가변폭» 라틴 글리프로 그린다.

    근거: 원문 브리핑의 최장 줄이 이 셈으로 정확히 22칸에 맞는다
    (예 `（COMMAND LIST）を開き、技を選択してＡボタン` = 1+6+1+10+4 = 22).
    PoC 스크린샷에서도 공백이 낀 한글 줄이 전각 줄보다 짧게 끝났다.
    """
    # \x08 + 한 글자 = 버튼 아이콘. 화면에서 «전각 1칸»으로 그려진다.
    # 실측(미션 브리핑 스샷): 전각 전진폭 33px 격자에 아이콘도 33px 로 놓인다.
    # 0.5칸으로 세면 id119 처럼 «검사는 22칸 통과, 실기에서는 잘림» 이 된다.
    t = ESC_BTN.sub("〓", s)
    t = ESC.sub("", t)
    n = 0.0
    for ch in t:
        n += 0.5 if 0x20 <= ord(ch) <= 0x7E else 1.0
    return int(n + 0.999)


def nbytes(s):
    """이스케이프 표기 문자열의 게임 바이트 수. 한글은 2바이트 슬롯."""
    n, i = 0, 0
    while i < len(s):
        m = ESC.match(s, i)
        if m:
            n += 1; i = m.end(); continue
        ch = s[i]; i += 1
        if "가" <= ch <= "힣":
            n += 2
        else:
            try:
                n += len(ch.encode("cp932"))
            except UnicodeEncodeError:
                n += 2
    return n


def indent_of(s):
    i = 0
    while i < len(s) and s[i] in ("　", " "):
        i += 1
    return s[:i]


def wrap(text, head, cont, nline, maxcell=MAXCELL):
    """text 를 정확히 nline 줄로, 각 줄 <= maxcell 칸으로. 못 맞추면 None."""
    toks = [t for t in text.split(" ")]
    lines, cur, empty = [], head, True
    for t in toks:
        cand = cur + t if empty else cur + " " + t
        if empty or ncells(cand) <= maxcell:
            cur, empty = cand, False
        else:
            lines.append(cur)
            cur, empty = cont + t, False
    lines.append(cur)
    if any(ncells(l) > maxcell for l in lines):
        return None
    if len(lines) < nline:
        # 한국어가 원문보다 짧아 줄이 남으면 «빈 줄»로 채운다.
        # 줄 수(=페이지 나눔)를 지키는 것이 우선이고, 문단 뒤 빈 줄은 원문에도 있는 모양이다.
        lines += [""] * (nline - len(lines))
    if len(lines) != nline:
        return None
    return lines


def build_kr(orig_esc, blocks, rid, report):
    """원문 구조 + 번역 블록 → kr 이스케이프 문자열."""
    pairs = split_lines(orig_esc)
    # 원문을 «빈 줄/문단» 런으로 나눈다
    runs, i, n = [], 0, len(pairs)
    while i < n:
        txt = LEADCTL.match(pairs[i][0]).group(2)
        if txt.strip() == "":
            runs.append(("blank", [i])); i += 1
        else:
            j = i
            while j < n and LEADCTL.match(pairs[j][0]).group(2).strip() != "":
                j += 1
            runs.append(("para", list(range(i, j)))); i = j
    if len(runs) != len(blocks):
        report.append("id %d 블록 수 %d ≠ 원문 %d" % (rid, len(blocks), len(runs)))
        return None
    out = [None] * n
    for (kind, idxs), blk in zip(runs, blocks):
        if kind == "blank":
            if blk != "":
                report.append("id %d 빈 줄 자리에 내용이 있다" % rid)
                return None
            out[idxs[0]] = LEADCTL.match(pairs[idxs[0]][0]).group(1)
            continue
        if isinstance(blk, (list, tuple)):
            # 줄을 «명시»한 블록 — 재조판하지 않는다.
            # 제어코드가 줄마다 다른 목표 문구처럼 «어느 줄에 무엇이 오는지»가 중요한 곳에 쓴다.
            if len(blk) != len(idxs):
                report.append("id %d 명시 블록 줄 수 %d ≠ 원문 %d" % (rid, len(blk), len(idxs)))
                return None
            over = [l for l in blk if ncells(l) > MAXCELL]
            if over:
                report.append("id %d 명시 줄 %d칸 : %s" % (rid, ncells(over[0]), over[0][:34]))
                return None
            got = list(blk)
        else:
            head = indent_of(LEADCTL.match(pairs[idxs[0]][0]).group(2))
            cont = indent_of(LEADCTL.match(pairs[idxs[1]][0]).group(2)) if len(idxs) > 1 else head
            body = blk[len(indent_of(blk)):]
            got = wrap(body, head, cont, len(idxs))
            if got is None:
                probe = wrap(body, head, cont, -1) or []
                cur, e = head, True
                probe = []
                for t in body.split(" "):
                    c = cur + t if e else cur + " " + t
                    if e or ncells(c) <= MAXCELL:
                        cur, e = c, False
                    else:
                        probe.append(cur); cur, e = cont + t, False
                probe.append(cur)
                report.append("id %d 문단이 %d줄 → 원문 %d줄 (%s): %s" % (
                    rid, len(probe), len(idxs),
                    "너무 짧다" if len(probe) < len(idxs) else "너무 길다", blk[:30]))
                return None
        for k, li in enumerate(idxs):
            out[li] = LEADCTL.match(pairs[li][0]).group(1) + got[k]
    return "".join(o + pairs[k][1] for k, o in enumerate(out))


def fill(tsv, tr, report):
    rows = [l.rstrip("\n").split("\t") for l in io.open(tsv, encoding="utf-8")]
    hdr, body = rows[0], rows[1:]
    done = miss = 0
    for r in body:
        rid = int(r[0])
        if rid not in tr:
            miss += 1; continue
        kr = build_kr(r[6], tr[rid], rid, report)
        if kr is None:
            continue
        nb, bud = nbytes(kr), int(r[4])
        if nb > bud:
            report.append("id %d 예산 초과 %d > %d : %s" % (rid, nb, bud, kr[:34]))
            continue
        bad = [ch for ch in ESC.sub("", kr)
               if not ("가" <= ch <= "힣") and not _cp932ok(ch)]
        if bad:
            report.append("id %d 인코딩 불가 %r" % (rid, bad[:5]))
            continue
        r[7] = kr
        done += 1
    return hdr, body, done, miss


def _cp932ok(ch):
    try:
        ch.encode("cp932"); return True
    except UnicodeEncodeError:
        return False


def write(tsv, hdr, body):
    with io.open(tsv, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(hdr) + "\n")
        for r in body:
            f.write("\t".join(r) + "\n")


if __name__ == "__main__":
    sys.path.insert(0, "work")
    from tr_sc03 import TR as TR3
    from tr_sc17 import TR as TR17

    rep, total, pend = [], 0, []
    for tsv, tr in (("my files/sc_03.tsv", TR3), ("my files/sc_17.tsv", TR17)):
        hdr, body, done, miss = fill(tsv, tr, rep)
        print("%-20s 채움 %d / 미번역 %d" % (tsv, done, miss))
        total += done
        pend.append((tsv, hdr, body))
    if rep:
        print("\n⚠️문제 %d건 — 파일을 쓰지 않았다" % len(rep))
        for x in rep[:40]:
            print("  ", x)
    else:
        for tsv, hdr, body in pend:
            write(tsv, hdr, body)
        print("\n검사 통과 — %d행 기록" % total)
