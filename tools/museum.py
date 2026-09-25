# -*- coding: utf-8 -*-
"""뮤지엄 해설(프로필) 줄 재조판 도구.

프로필 본문은 «한 줄 = 한 항목»이고 원문이 고정폭(12칸)으로 손수 조판돼 있다.
번역이 길어지면 상자(실측 13.5칸)를 넘는다.

  dump  <id>            그 항목 앞뒤를 보여 준다
  over  [--cap 13]      상한 초과 행 목록
  flow  [--cap 13]      «연속한 본문 줄»을 한 문단으로 합쳐 다시 줄바꿈 (미리보기)
  apply                 flow 결과를 TSV 에 쓴다

⚠️ `：` 가 든 «필드 줄»(사용무기·연령 …)과 `～`·전각공백 장식 줄은 재조판하지 않는다.
"""
import glob, csv, io, os, re, sys, argparse

ESC = re.compile(r'\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\')
TSV = sorted(glob.glob(os.path.join('my files', 'sc_*.tsv')))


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
            r['_file'] = p
            rows.append(r)
    return rows


def museum(rows):
    mu = [r for r in rows if r['group'] == '뮤지엄-해설']
    mu.sort(key=lambda r: (r['file'], int(r['offset'], 16)))
    return mu


def is_body(r):
    """재조판해도 되는 «본문» 줄인가?"""
    o = r['orig']
    if '：' in o or '：' in o:
        return False
    if '～' in o or '~' in o:
        return False
    if not o.strip('　 '):
        return False
    if o.startswith('　　'):   # 필드 라벨 아래 정렬용 들여쓰기
        return False
    return True


def blocks(mu):
    """연속한 본문 줄 묶음 — 오프셋이 len+1 로 이어지는 것만 한 묶음."""
    out, cur = [], []
    prev = None
    for r in mu:
        off = int(r['offset'], 16)
        cont = (prev is not None and off == prev)
        if not is_body(r) or not cont:
            if len(cur) > 1:
                out.append(cur)
            cur = []
        if is_body(r):
            cur.append(r)
        prev = off + int(r['budget']) + 1
    if len(cur) > 1:
        out.append(cur)
    return out


def wrap(text, cap):
    """공백 기준 그리디 줄바꿈 — 칸수 cap 이하."""
    words = text.split(' ')
    lines, cur = [], ''
    for w in words:
        cand = (cur + ' ' + w) if cur else w
        if cells(cand) <= cap or not cur:
            cur = cand
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['dump', 'over', 'flow', 'apply'])
    ap.add_argument('arg', nargs='?')
    ap.add_argument('--cap', type=float, default=13.0)
    ap.add_argument('--limit', type=int, default=20)
    a = ap.parse_args()
    rows = load()
    mu = museum(rows)

    if a.cmd == 'dump':
        i = [k for k, r in enumerate(mu) if r['id'] == a.arg][0]
        for r in mu[max(0, i - 5):i + 25]:
            print('%5s %6s len%3s bud%3s %4.1f %s | %-26s | %s'
                  % (r['id'], r['offset'], r['len'], r['budget'], cells(r['kr']),
                     'B' if is_body(r) else '.', r['orig'], r['kr']))
        return

    if a.cmd == 'over':
        ov = [r for r in mu if cells(r['kr']) > a.cap]
        print('초과 %d / %d' % (len(ov), len(mu)))
        for r in ov[:a.limit]:
            print('  %s %4.1f  %s' % (r['id'], cells(r['kr']), r['kr']))
        return

    bl = blocks(mu)
    print('본문 묶음 %d개 (줄 %d)' % (len(bl), sum(len(b) for b in bl)))
    fixed, fail = {}, []
    for b in bl:
        if all(cells(r['kr']) <= a.cap for r in b):
            continue
        # 들여쓰기(전각공백) 는 첫 줄에만 남긴다
        parts = []
        for r in b:
            t = r['kr']
            parts.append(t)
        joined = ' '.join(p.strip() for p in parts)
        joined = re.sub(r'\s+', ' ', joined).strip()
        lead = '　' if b[0]['kr'].startswith('　') else ''
        lines = wrap(lead + joined, a.cap)
        if len(lines) > len(b):
            fail.append((b, lines))
            continue
        while len(lines) < len(b):
            lines.append('')
        for r, l in zip(b, lines):
            if nbytes(l) > int(r['budget']):
                fail.append((b, lines)); break
        else:
            for r, l in zip(b, lines):
                fixed[r['id']] = l
    print('재조판 성공 묶음의 줄 %d개 / 실패 묶음 %d개' % (len(fixed), len(fail)))
    for b, lines in fail[:a.limit]:
        print('  X %s~%s  %d줄 필요 %d줄' % (b[0]['id'], b[-1]['id'], len(lines), len(b)))
        for l in lines[:4]:
            print('      %4.1f %s' % (cells(l), l))

    if a.cmd == 'flow':
        n = 0
        for b in bl:
            for r in b:
                if r['id'] in fixed and fixed[r['id']] != r['kr']:
                    if n < a.limit:
                        print('  %s  %4.1f→%4.1f  %s  →  %s'
                              % (r['id'], cells(r['kr']), cells(fixed[r['id']]), r['kr'], fixed[r['id']]))
                    n += 1
        print('바뀌는 줄 %d개' % n)
        return

    # apply
    n = 0
    for p in TSV:
        lines = io.open(p, encoding='utf-8', newline='').read().split('\n')
        for i, l in enumerate(lines):
            if not l or l.startswith('id\t'):
                continue
            c = l.split('\t')
            if c[0] in fixed and c[7] != fixed[c[0]]:
                c[7] = fixed[c[0]]
                lines[i] = '\t'.join(c); n += 1
        io.open(p, 'w', encoding='utf-8', newline='').write('\n'.join(lines))
    print('TSV 갱신 %d행' % n)


if __name__ == '__main__':
    main()
