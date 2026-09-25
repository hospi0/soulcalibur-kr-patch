# -*- coding: utf-8 -*-
"""뮤지엄 프로필 넘침 줄을 «한 줄 안에서» 줄여 고친다.

  dump  [--cap 13.5]        넘치는 줄을 앞뒤 줄과 함께 보여 준다 (work/museum_fix_todo.txt)
  apply                     work/museum_kr/*.txt 의 수정안을 검사 후 TSV 에 쓴다

수정안 형식
    9999<TAB>고친 줄
검사: 칸수 ≤ cap, 바이트 ≤ budget. 어기면 그 줄은 «쓰지 않고» 보고.
"""
import glob, csv, io, os, re, argparse

ESC = re.compile(r'\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\')
TSV = sorted(glob.glob(os.path.join('my files', 'sc_*.tsv')))
FIX_DIR = os.path.join('work', 'museum_kr')


def cells(s):
    return sum(1.0 if ord(c) > 0x2000 else 0.5 for c in ESC.sub('', s))


def nbytes(s):
    n, i = 0, 0
    while i < len(s):
        m = ESC.match(s, i)
        if m:
            n += 1; i = m.end(); continue
        ch = s[i]; i += 1
        if '가' <= ch <= '힣':
            n += 2
        else:
            try:
                n += len(ch.encode('cp932'))
            except UnicodeEncodeError:
                n += 2
    return n


def load():
    rows = []
    for p in TSV:
        for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'):
            rows.append(r)
    return rows


def museum(rows):
    mu = [r for r in rows if r['group'] == '뮤지엄-해설']
    mu.sort(key=lambda r: (r['file'], int(r['offset'], 16)))
    return mu


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['dump', 'apply'])
    ap.add_argument('--cap', type=float, default=13.5)
    a = ap.parse_args()
    mu = museum(load())
    byid = {r['id']: (i, r) for i, r in enumerate(mu)}

    if a.cmd == 'dump':
        over = [r for r in mu if r['kr'] and cells(r['kr']) > a.cap]
        out = []
        for r in over:
            i = byid[r['id']][0]
            prev = mu[i - 1]['kr'] if i > 0 else ''
            nxt = mu[i + 1]['kr'] if i + 1 < len(mu) else ''
            out.append('# %s  %.1f칸(초과 %.1f)  예산%s  원문: %s'
                       % (r['id'], cells(r['kr']), cells(r['kr']) - a.cap, r['budget'], r['orig']))
            out.append('#   앞: %s' % prev)
            out.append('#   뒤: %s' % nxt)
            out.append('%s\t%s' % (r['id'], r['kr']))
            out.append('')
        p = os.path.join('work', 'museum_fix_todo.txt')
        io.open(p, 'w', encoding='utf-8').write('\n'.join(out))
        print('넘침 %d행 → %s' % (len(over), p))
        return

    fix = {}
    for p in sorted(glob.glob(os.path.join(FIX_DIR, '*.txt'))):
        for l in io.open(p, encoding='utf-8'):
            l = l.rstrip('\n').rstrip('\r')
            if not l or l.startswith('#'):
                continue
            if '\t' not in l:
                continue
            rid, t = l.split('\t', 1)
            fix[rid.strip()] = t
    print('수정안 %d행' % len(fix))
    ok, bad = {}, []
    for rid, t in fix.items():
        if rid not in byid:
            bad.append((rid, '없는 id')); continue
        r = byid[rid][1]
        if cells(t) > a.cap:
            bad.append((rid, '칸 %.1f > %.1f  [%s]' % (cells(t), a.cap, t))); continue
        if nbytes(t) > int(r['budget']):
            bad.append((rid, '예산 %d > %s' % (nbytes(t), r['budget']))); continue
        ok[rid] = t
    print('통과 %d / 거부 %d' % (len(ok), len(bad)))
    for rid, w in bad[:40]:
        print('  X %s : %s' % (rid, w))
    n = 0
    for p in TSV:
        lines = io.open(p, encoding='utf-8', newline='').read().split('\n')
        for i, l in enumerate(lines):
            if not l or l.startswith('id\t'):
                continue
            c = l.split('\t')
            if c[0] in ok and c[7] != ok[c[0]]:
                c[7] = ok[c[0]]
                lines[i] = '\t'.join(c); n += 1
        io.open(p, 'w', encoding='utf-8', newline='').write('\n'.join(lines))
    print('TSV 갱신 %d행' % n)


if __name__ == '__main__':
    main()
