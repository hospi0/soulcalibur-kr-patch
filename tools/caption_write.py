# -*- coding: utf-8 -*-
"""갤러리 캡션 번역을 `my files/sc_2x.tsv` 의 kr 열에 써 넣는다.

입력: work/captions_kr/*.txt  —  extract 덤프와 같은 형식
    ### id=9200
    | 번역줄1
    | 번역줄2

⚠️kr 열에는 **한글을 그대로** 넣는다(빌드의 `encode()` 가 charmap 으로 2바이트 슬롯에 넣는다).
   여기서 cp932 로 인코딩하면 한글이 전부 전각공백으로 뭉개진다.

규칙 (전부 자동 검사, 어기면 그 항목은 «쓰지 않고» 보고)
  1. 줄 수·빈 줄 위치가 원문과 같아야 한다        (엔딩은 장면 동기)
  2. 각 줄의 `0xF0`(가운데정렬) 유무는 원문 그대로 붙인다
  3. 줄 폭(칸) 상한 — 엔딩(섹션10·11)은 «원문 같은 줄», 나머지는 «섹션 최대»
     ※한글·전각 1칸, 반각·공백 0.5칸
  4. 인코딩 바이트 수 ≤ budget
번역문 안의 `\\xNN` 은 그 바이트 그대로 넣는다(게임 전용 글리프 보존용).
"""
import os, sys, io, glob, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kgallery

SRC_DIR = os.path.join('work', 'captions_kr')
ESCRE = re.compile(r'\\x([0-9A-Fa-f]{2})')
CRLF = b'\x0d\x0a'
F0 = b'\xf0'


def cells(s):
    """화면 칸 수 — `\\xNN` 은 세지 않는다(제어코드)."""
    t, i = 0.0, 0
    while i < len(s):
        if ESCRE.match(s, i):
            i = ESCRE.match(s, i).end(); continue
        t += 1.0 if ord(s[i]) > 0x2000 else 0.5
        i += 1
    return t


def nbytes(s):
    """빌드가 써 넣을 바이트 수 — 한글·전각 2, 반각 1, `\\xNN` 1."""
    n, i = 0, 0
    while i < len(s):
        if ESCRE.match(s, i):
            n += 1; i = ESCRE.match(s, i).end(); continue
        ch = s[i]; i += 1
        if '가' <= ch <= '힣':
            n += 2
        else:
            try:
                n += len(ch.encode('cp932'))
            except UnicodeEncodeError:
                n += 2
    return n


def orig_lines(m, r):
    raw = m[r['cap_off']:r['cap_off'] + r['cap_len']]
    parts = raw.split(CRLF)
    if parts and parts[-1] == b'':
        parts = parts[:-1]
    return [(p[:1] == F0, p.lstrip(F0).decode('cp932', 'replace')) for p in parts]


def load_kr():
    out = {}
    for p in sorted(glob.glob(os.path.join(SRC_DIR, '*.txt'))):
        cur = None
        for l in io.open(p, encoding='utf-8'):
            l = l.rstrip('\n').rstrip('\r')
            mm = re.match(r'^###\s*id=(\d+)', l)
            if mm:
                cur = int(mm.group(1)); out[cur] = []
            elif l.startswith('|') and cur is not None:
                out[cur].append(l[2:] if l[1:2] == ' ' else l[1:])
    return out


def main():
    m = kgallery.load()
    secs = kgallery.parse(m)
    recs = kgallery.all_records(m, secs)
    offs = sorted({r['off'] for r in recs})
    idof = {o: 9200 + i for i, o in enumerate(offs)}
    byoff = {r['off']: r for r in recs}

    for sec in secs:
        mx = 0.0
        for o in sec['items']:
            rr = byoff.get(o)
            if not rr:
                continue
            raw = m[rr['cap_off']:rr['cap_off'] + rr['cap_len']]
            for b in raw.split(CRLF):
                mx = max(mx, cells(b.lstrip(F0).decode('cp932', 'replace').rstrip()))
        for o in sec['items']:
            if o in byoff:
                byoff[o]['secmax'] = None if sec['idx'] in (10, 11) else mx
    byid = {idof[r['off']]: r for r in recs}

    kr = load_kr()
    print('번역 입력 %d항목' % len(kr))
    ok, bad = {}, []
    for rid, lines in sorted(kr.items()):
        r = byid.get(rid)
        if r is None:
            bad.append((rid, '원문 레코드 없음')); continue
        ol = orig_lines(m, r)
        if len(lines) != len(ol):
            bad.append((rid, '줄 수 %d != 원문 %d' % (len(lines), len(ol)))); continue
        why, esc_out, nb = None, [], 0
        for (f0, otext), t in zip(ol, lines):
            if not otext.strip() and t.strip():
                why = '빈 줄 자리에 글자'; break
            if otext.strip() and not t.strip():
                why = '원문 줄이 비어 있지 않다'; break
            cap = cells(otext.rstrip()) if r.get('secmax') is None else r['secmax']
            if cells(t.rstrip()) > cap:
                why = '줄 폭 %.1f > 상한 %.1f  [%s]' % (cells(t.rstrip()), cap, t); break
            line = ('\\xF0' if f0 else '') + t.replace('\\', '\\\\') if False else \
                   ('\\xF0' if f0 else '') + t
            esc_out.append(line + '\\r\\n')
            nb += (1 if f0 else 0) + nbytes(t) + 2
        if why:
            bad.append((rid, why)); continue
        bud = r['cap_len'] + r['pad']
        if nb > bud:
            bad.append((rid, '예산 초과 %d > %d' % (nb, bud))); continue
        ok[rid] = ''.join(esc_out)

    print('통과 %d / 거부 %d' % (len(ok), len(bad)))
    for rid, w in bad[:50]:
        print('  X id %d : %s' % (rid, w))
    if bad:
        print('※ 거부된 항목은 쓰지 않았다.')

    n = 0
    for p in sorted(glob.glob(os.path.join('my files', 'sc_2*.tsv'))):
        lines = io.open(p, encoding='utf-8', newline='').read().split('\n')
        for i, l in enumerate(lines):
            if not l or l.startswith('id\t'):
                continue
            c = l.split('\t')
            if int(c[0]) in ok:
                c[7] = ok[int(c[0])]
                lines[i] = '\t'.join(c); n += 1
        io.open(p, 'w', encoding='utf-8', newline='').write('\n'.join(lines))
    print('TSV 갱신 %d행' % n)


if __name__ == '__main__':
    main()
