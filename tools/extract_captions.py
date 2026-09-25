# -*- coding: utf-8 -*-
"""KGALLERY.DAT 갤러리 캡션 추출 → `my files/sc_2x.tsv` (읽기 전용 입력).

기존 `extract_text.py` 가 이 문자열들을 통째로 놓쳤다.
원인: 캡션은 **줄마다 앞에 제어바이트 `0xF0`** 이 붙는데, `is_lead()` 가
`0xE0~0xEF` 까지만 lead 로 보고 `0xF0` 을 「허용 안 되는 바이트」로 판정해
`classify()` 가 문자열 전체를 탈락시켰다.

여기서는 휴리스틱을 쓰지 않고 **레코드 구조를 따라가서** 정확히 잘라낸다.

예산 = 캡션 길이 + 다음 레코드 시작까지의 패딩 (종단자 1개는 남긴다).
"""
import os, sys, io, struct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kgallery
from extract_text import esc

HDR = 0x000AC0          # olnk 멤버0 이 파일 안에서 시작하는 오프셋
OUT_DIR = "my files"
CHUNK = 29 * 1024
START_ID = 9200         # 기존 최대 id 9123 뒤


def build():
    m = kgallery.load()
    secs = kgallery.parse(m)
    # 레코드 → 섹션명 (그룹 라벨용)
    sec_of = {}
    for s in secs:
        for o in s['items']:
            sec_of.setdefault(o, s['name'])
    recs = kgallery.all_records(m, secs)
    rows = []
    for i, r in enumerate(recs):
        if r['cap_len'] == 0:
            continue
        raw = m[r['cap_off']:r['cap_off'] + r['cap_len']]
        rows.append(dict(
            id=START_ID + i,
            file="KGALLERY.DAT",
            off=HDR + r['cap_off'],
            length=r['cap_len'],
            budget=r['cap_len'] + r['pad'],
            group="갤러리-캡션",
            orig=esc(raw),
        ))
    return rows, sec_of, recs


def main():
    rows, sec_of, recs = build()
    print("캡션 %d개 / 원문 %d B / 예산 합 %d B"
          % (len(rows), sum(r['length'] for r in rows), sum(r['budget'] for r in rows)))
    hdr = "id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n"
    buf, n, idx = [hdr], 0, 20
    written = []
    for r in rows:
        line = "%d\t%s\t%06X\t%d\t%d\t%s\t%s\t\n" % (
            r['id'], r['file'], r['off'], r['length'], r['budget'], r['group'], r['orig'])
        if n and n + len(line.encode('utf-8')) > CHUNK:
            p = os.path.join(OUT_DIR, "sc_%02d.tsv" % idx)
            io.open(p, "w", encoding="utf-8", newline="").write("".join(buf))
            written.append((p, len(buf) - 1)); idx += 1; buf, n = [hdr], 0
        buf.append(line); n += len(line.encode('utf-8'))
    if len(buf) > 1:
        p = os.path.join(OUT_DIR, "sc_%02d.tsv" % idx)
        io.open(p, "w", encoding="utf-8", newline="").write("".join(buf))
        written.append((p, len(buf) - 1))
    for p, k in written:
        print("  %s  %d행" % (p, k))


if __name__ == '__main__':
    main()
