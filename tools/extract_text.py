"""번역 모집단 추출 → `my files/` 에 29 KB 단위 TSV.

항목 = **NUL 종단 Shift-JIS 문자열**. 노이즈는 «문자열 단위» 로 거른다
(모든 바이트가 SJIS 2바이트쌍 / ASCII 0x20~0x7E / CR·LF / 반각가나 중 하나이고,
 2바이트 문자가 하나 이상).

예산(budget) = 원본 길이 + 뒤에 붙은 NUL 패딩 수 - 1 (종단자 1개는 남긴다).

TSV 열: id / file / offset / len / budget / group / orig / kr
`orig` 는 제어문자를 \\r \\n \\xNN 로 이스케이프해 한 줄에 담는다.
"""
import os, sys, io

OUT_DIR = "my files"
CHUNK = 29 * 1024

REGIONS = [
    # (파일, 시작, 끝, 그룹라벨)   ← 경계는 전부 내용을 눈으로 확인해 잡았다
    ("KMISSION.DAT", 0x0F0400, 0x103000, "미션-브리핑"),   # 0x1025FD+677 이후는 텍스처 노이즈
    ("1ST_READ.BIN", 0x0F3C00, 0x0F4600, "인물명"),
    ("1ST_READ.BIN", 0x0F4600, 0x0F49FC, "개발자메뉴"),    # ⛔제품 미노출(「製品版には入りません！！」)
    ("1ST_READ.BIN", 0x0F49FC, 0x0F5AC0, "UI-도움말"),     # 옵션·프랙티스 설명
    ("1ST_READ.BIN", 0x0F5AC0, 0x0F6000, "시스템메시지"),  # VMU·세이브
    ("1ST_READ.BIN", 0x0F6000, 0x0FE000, "뮤지엄-해설"),
    ("1ST_READ.BIN", 0x0FE000, 0x100000, "대사-지명"),
    ("1ST_READ.BIN", 0x10A000, 0x10EE00, "UI-메뉴"),
    ("1ST_READ.BIN", 0x10EE00, 0x11C000, "기술명"),
    ("1ST_READ.BIN", 0x11C000, 0x124000, "UI-모드설명"),
    ("KGALLERY.DAT", 0x000AC0, 0x155920, "갤러리-항목명"),
]


def is_lead(b):
    return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF


def is_trail(b):
    return 0x40 <= b <= 0x7E or 0x80 <= b <= 0xFC


def classify(raw):
    """텍스트답나? (full=2바이트 문자 수, ok=전부 허용 바이트)

    ⚠️본문 «안»에 제어코드(0x01·0x02 등)가 들어간다(미션 브리핑). 그래서 제어바이트를
    무조건 배제하면 브리핑이 통째로 탈락한다. 대신 «비율»로 거른다.
    """
    i, n, full, single, ctrl = 0, len(raw), 0, 0, 0
    while i < n:
        b = raw[i]
        if is_lead(b) and i + 1 < n and is_trail(raw[i + 1]):
            i += 2; full += 1
        elif 0x20 <= b <= 0x7E or 0xA1 <= b <= 0xDF:
            i += 1; single += 1
        elif b in (0x0D, 0x0A, 0x09):
            i += 1
        elif 0x01 <= b <= 0x1F:
            i += 1; ctrl += 1
        else:
            return 0, False
    if ctrl and full < 8:     # 제어코드는 «긴 본문»(브리핑)에만 나온다. 짧은데 있으면 데이터
        return 0, False
    if ctrl * 4 > n:          # 제어바이트가 25% 를 넘으면 데이터로 본다
        return 0, False
    if full < single:         # 반각이 전각보다 많으면 텍스트가 아니라 데이터·디버그 서식
        return 0, False
    return full, True


def esc(raw):
    out = []
    i, n = 0, len(raw)
    while i < n:
        b = raw[i]
        if is_lead(b) and i + 1 < n and is_trail(raw[i + 1]):
            pair = raw[i:i + 2]
            ch = None
            try:
                ch = pair.decode("cp932")
                if ch.encode("cp932") != pair:   # cp932 는 일부 코드가 «양방향이 아니다»
                    ch = None
            except UnicodeDecodeError:
                ch = None
            out.append(ch if ch is not None else "\\x%02X\\x%02X" % (pair[0], pair[1]))
            i += 2
        elif b == 0x0D:
            out.append("\\r"); i += 1
        elif b == 0x0A:
            out.append("\\n"); i += 1
        elif b == 0x5C:
            out.append("\\\\"); i += 1
        elif b == 0x09:
            out.append("\\t"); i += 1
        elif 0x20 <= b <= 0x7E:
            out.append(chr(b)); i += 1
        elif b < 0x20:
            out.append("\\x%02X" % b); i += 1
        else:
            try:
                out.append(bytes([b]).decode("cp932"))
            except UnicodeDecodeError:
                out.append("\\x%02X" % b)
            i += 1
    return "".join(out)


def unesc(s):
    """esc 의 역변환 → 원본 바이트"""
    out = bytearray()
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n:
            nx = s[i + 1]
            if nx == "r": out.append(0x0D); i += 2; continue
            if nx == "n": out.append(0x0A); i += 2; continue
            if nx == "t": out.append(0x09); i += 2; continue
            if nx == "\\": out.append(0x5C); i += 2; continue
            if nx == "x":
                out.append(int(s[i + 2:i + 4], 16)); i += 4; continue
        out += c.encode("cp932")
        i += 1
    return bytes(out)


def scan(data, start, end, group, fname):
    end = len(data) if end is None else min(end, len(data))
    rows = []
    o = start
    while o < end:
        if data[o] == 0:
            o += 1; continue
        e = data.find(b"\x00", o, end)
        if e < 0:
            break
        raw = data[o:e]
        full, ok = classify(raw)
        if ok and full >= 2 and len(raw) >= 4:
            pad = 0
            p = e
            while p < end and data[p] == 0:
                pad += 1; p += 1
            rows.append({
                "file": fname, "off": o, "len": len(raw),
                "budget": len(raw) + pad - 1, "group": group,
                "orig": esc(raw), "raw": raw,
            })
        o = e + 1
    return rows


def main():
    cache = {}
    rows = []
    for fname, a, b, group in REGIONS:
        if fname not in cache:
            cache[fname] = open(os.path.join("work", "orig", fname), "rb").read()
        rows += scan(cache[fname], a, b, group, fname)

    # 왕복 검증
    bad = [r for r in rows if unesc(r["orig"]) != r["raw"]]
    if bad:
        for r in bad[:5]:
            print("왕복 실패 %s@%X %r" % (r["file"], r["off"], r["orig"][:40]))
        raise SystemExit("이스케이프 왕복 실패 %d건 — 중단" % len(bad))

    os.makedirs(OUT_DIR, exist_ok=True)
    hdr = "id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n"
    part, buf, size, n = 1, [], len(hdr.encode("utf-8")), 0
    files = []

    def flush():
        nonlocal part, buf, size
        if not buf:
            return
        p = os.path.join(OUT_DIR, "sc_%02d.tsv" % part)
        with io.open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(hdr); f.writelines(buf)
        files.append((p, os.path.getsize(p), len(buf)))
        part += 1; buf = []; size = len(hdr.encode("utf-8"))

    for i, r in enumerate(rows, 1):
        line = "%d\t%s\t%06X\t%d\t%d\t%s\t%s\t\n" % (
            i, r["file"], r["off"], r["len"], r["budget"], r["group"], r["orig"])
        b = len(line.encode("utf-8"))
        if size + b > CHUNK and buf:
            flush()
        buf.append(line); size += b; n += 1
    flush()

    tot_b = sum(r["len"] for r in rows)
    tot_c = sum(len(r["orig"]) for r in rows)
    print("항목 %d개 / 원본 %d B / 글자 %d자 → TSV %d개" % (n, tot_b, tot_c, len(files)))
    from collections import Counter
    for g, c in Counter(r["group"] for r in rows).most_common():
        gb = sum(r["len"] for r in rows if r["group"] == g)
        print("   %-14s %5d개 %7d B" % (g, c, gb))
    for p, sz, cnt in files:
        print("   %-24s %6d B  %4d행" % (p, sz, cnt))


if __name__ == "__main__":
    main()
