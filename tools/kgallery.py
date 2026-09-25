# -*- coding: utf-8 -*-
"""KGALLERY.DAT 멤버0(갤러리 목차+썸네일+캡션) 판독 — 읽기 전용.

olnk 멤버0 배치 (실측)
  +0x00 u32 section_count
  +0x04 u32 ?            (0x154E54)
  +0x08 u32 ?            (0x1416B4)
  +0x0C u32 section_off[section_count]
  섹션:
    +0x00 u32 item_count
    +0x04 u32 ?          (포인트/가격 계열)
    +0x08 char[0x40] 섹션명 (SJIS NUL 종단)
    +0x48 u32 item_off[item_count]
  항목(레코드):
    +0x00 u32 id
    +0x04 u32 price
    +0x08 char[0x40] 항목명 (SJIS NUL 종단)
    +0x48 u32 ?          (JPEG 실크기와 불일치 — 미규명)
    +0x4C JPEG (FFD8..FFD9)
          캡션 (SJIS, 줄마다 앞에 0xF0, \r\n 구분, NUL 종단)
          패딩 → 다음 레코드
"""
import struct, sys, os

M0 = os.path.join('work', 'unpack', 'kgallery', '000.bin')


def load():
    return open(M0, 'rb').read()


def parse(m):
    ns = struct.unpack_from('<I', m, 0)[0]
    soff = [struct.unpack_from('<I', m, 0x0C + 4 * i)[0] for i in range(ns)]
    secs = []
    for si, so in enumerate(soff):
        cnt = struct.unpack_from('<I', m, so)[0]
        nxt = soff[si + 1] if si + 1 < len(soff) else soff[si] + 0x48
        room = max(0, (nxt - so - 0x48) // 4)
        if cnt > room:      # 섹션 15·16 은 항목 목록이 없다(값이 count 가 아님)
            cnt = room
        p2 = struct.unpack_from('<I', m, so + 4)[0]
        nm = m[so + 8:m.find(b'\x00', so + 8)].decode('cp932', 'replace')
        items = [struct.unpack_from('<I', m, so + 0x48 + 4 * i)[0] for i in range(cnt)]
        secs.append(dict(idx=si, off=so, count=cnt, p2=p2, name=nm, items=items))
    return secs


def record(m, o, nxt):
    rid, price = struct.unpack_from('<II', m, o)
    nm = m[o + 8:m.find(b'\x00', o + 8)].decode('cp932', 'replace')
    f48 = struct.unpack_from('<I', m, o + 0x48)[0]
    j = o + 0x4C
    assert m[j:j + 3] == b'\xff\xd8\xff', (hex(o), m[j:j + 4].hex())
    e = m.find(b'\xff\xd9', j) + 2
    z = m.find(b'\x00', e)
    cap = m[e:z]
    return dict(off=o, id=rid, price=price, name=nm, f48=f48,
                jpeg=(j, e - j), cap_off=e, cap_len=z - e,
                cap=cap.decode('cp932', 'replace'), pad=nxt - (z + 1) if nxt else 0)


def all_records(m, secs):
    offs = sorted({o for s in secs for o in s['items']})
    out = []
    for i, o in enumerate(offs):
        nxt = offs[i + 1] if i + 1 < len(offs) else None
        out.append(record(m, o, nxt))
    return out


if __name__ == '__main__':
    m = load()
    secs = parse(m)
    print('섹션 %d개' % len(secs))
    for s in secs:
        print('  %2d @%06X  항목 %3d  p2=%-6d %s' % (s['idx'], s['off'], s['count'], s['p2'], s['name']))
    recs = all_records(m, secs)
    print()
    print('레코드 %d개' % len(recs))
    print('캡션 합계 %d B / 패딩 합계 %d B' % (sum(r['cap_len'] for r in recs),
                                              sum(r['pad'] for r in recs)))
