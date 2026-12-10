# -*- coding: utf-8 -*-
r"""북미판 승리·등장 대사 자막 표 → 한글 (2026-12-10)
  북미 자막 표 0x12AFC4 = [캐릭터 32][음성 1~20] 문자열 포인터(«Voice WIN6 …» = 자막 없음, 0 = 없음).
  짝 찾기: 북미 음성 기록(0x1356C4~)에서 캐릭터마다 «일본어 기록 묶음 → 같은 순서의 영어 묶음» → 영어 i번째 = 일본어 i번째,
  일본어 → 번역 표(my files/sc_*.tsv «대사-지명» 등 orig 일치) 한글.
  python tools/usa_quotes.py → work/usa/quotes.tsv (char voice en jp kr)"""
import os, sys, struct, re, glob, io
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
U = open(os.path.join(ROOT, 'work', 'usa', 'orig', '1ST_READ.BIN'), 'rb').read()
B = 0x8C010000
TABS, NCH = {1: 0x12AFC4, 2: 0x12B9C4}, 32   # 2 = 엣지 마스터(선수 종류 16)


def s(v):
    o = v - B
    if not (0xF0000 < o < 0x130000): return None
    t = U[o:U.find(b'\0', o)]
    try: return t.decode('cp932')
    except Exception: return None


def en2jp():
    """기록을 차례로: 일본어 묶음 다음 영어 묶음 → 영어→일본어 (캐릭터 구분 없이 첫 짝)"""
    rows = []
    for a in range(0x135700, 0x141900, 4):
        v = struct.unpack_from('<I', U, a)[0]; t = s(v)
        if t is not None and struct.unpack_from('<I', U, a + 4)[0] == 0: rows.append(t)
    isjp = lambda t: bool(re.search(r'[぀-ヿ一-鿿]', t))
    m = {}; i = 0
    while i < len(rows):
        if isjp(rows[i]):
            j = i
            while j < len(rows) and isjp(rows[j]): j += 1
            jp = rows[i:j]; en = rows[j:j + len(jp)]
            for a, b in zip(en, jp):
                if not isjp(a): m.setdefault(a.strip(), b)
            i = j
        else:
            i += 1
    return m


def kr_table():
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'my files', 'sc_*.tsv'))) + sorted(glob.glob(os.path.join(ROOT, 'work', 'tr_extra', 'sc_*.tsv'))):
        for l in io.open(p, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 8 and c[1] == '1ST_READ.BIN': out.setdefault(c[6], c[7])
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    e2j = en2jp(); kt = kr_table()
    lines = ['tab\tchar\tvoice\ten\tjp\tkr']; miss = 0; n = 0
    for tb, TAB in TABS.items():
        for c in range(NCH):
            for v in range(20):
                p = struct.unpack_from('<I', U, TAB + 80 * c + 4 * v)[0]
                if not p: continue
                en = s(p)
                if en is None or en.startswith('Voice '): continue
                jp = e2j.get(en.strip(), ''); kr = kt.get(jp, '') if jp else ''
                n += 1
                if not kr: miss += 1
                lines.append('%d\t%d\t%d\t%s\t%s\t%s' % (tb, c, v + 1, en, jp, kr))
    open(os.path.join(ROOT, 'work', 'usa', 'quotes.tsv'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print('자막 칸', n, '· 한글 없음', miss, '· 영→일 짝', len(e2j))


if __name__ == '__main__':
    main()
