# -*- coding: utf-8 -*-
"""뮤지엄 해설(프로필) 줄을 상자 폭 안으로 «압축»한다.

프로필은 «한 줄 = 한 항목»이라 줄을 재조판하면 낱말이 붙거나 끊긴다.
그래서 문장을 건드리지 않는 «공백 제거»만 단계로 적용한다.

  1) 이중 공백 정리 · 줄 끝 공백 제거
  2) 문장부호 뒤 공백 제거 (부호 자체는 남긴다 — feedback_no_space_after_punct)
  3) 문단 들여쓰기 전각공백(　) 한 칸 제거   ← 마지막 수단
여기서도 안 되면 «문장을 줄여야 하는 것»으로 보고한다.

  preview            단계별 결과·남는 초과 행
  apply              TSV 에 쓴다
"""
import glob, csv, io, os, re, argparse

ESC = re.compile(r'\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\')
PUNCT = ",.!?、。！？…·"
TSV = sorted(glob.glob(os.path.join('my files', 'sc_*.tsv')))
CAP = 13.0


def cells(s):
    return sum(1.0 if ord(c) > 0x2000 else 0.5 for c in ESC.sub('', s))


def s1(t):
    return re.sub(r' {2,}', ' ', t).rstrip(' ')


def s2(t):
    return re.sub(r'(?<=[%s]) (?=\S)' % re.escape(PUNCT), '', t)


def s3(t):
    return t[1:] if t.startswith('　') else t


def squeeze(t, cap):
    stages = [('원본', t)]
    for name, f in (('공백정리', s1), ('부호뒤공백', s2), ('들여쓰기제거', s3)):
        if cells(stages[-1][1]) <= cap:
            break
        stages.append((name, f(stages[-1][1])))
    return stages[-1][1], [n for n, _ in stages[1:]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['preview', 'apply'])
    ap.add_argument('--cap', type=float, default=CAP)
    ap.add_argument('--limit', type=int, default=25)
    a = ap.parse_args()
    rows = []
    for p in TSV:
        for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'):
            rows.append(r)
    mu = [r for r in rows if r['group'] == '뮤지엄-해설' and r['kr']]
    over = [r for r in mu if cells(r['kr']) > a.cap]
    print('뮤지엄-해설 %d행 / %.1f칸 초과 %d행' % (len(mu), a.cap, len(over)))

    fixed, left = {}, []
    used = {}
    for r in over:
        t, st = squeeze(r['kr'], a.cap)
        if cells(t) <= a.cap:
            if t != r['kr']:
                fixed[r['id']] = t
                used[tuple(st)] = used.get(tuple(st), 0) + 1
        else:
            left.append((cells(t) - a.cap, r, t))
    print('공백 압축으로 해결 %d행' % len(fixed))
    for k, v in sorted(used.items(), key=lambda x: -x[1]):
        print('   단계 %-24s %d행' % (' → '.join(k), v))
    left.sort(key=lambda x: -x[0])
    print('남는 초과 %d행 (문장을 줄여야 함)' % len(left))
    for d, r, t in left[:a.limit]:
        print('  %s +%.1f  %-24s | %s' % (r['id'], d, r['orig'], t))

    if a.cmd == 'apply':
        n = 0
        for p in TSV:
            lines = io.open(p, encoding='utf-8', newline='').read().split('\n')
            for i, l in enumerate(lines):
                if not l or l.startswith('id\t'):
                    continue
                c = l.split('\t')
                if c[0] in fixed:
                    c[7] = fixed[c[0]]
                    lines[i] = '\t'.join(c); n += 1
            io.open(p, 'w', encoding='utf-8', newline='').write('\n'.join(lines))
        print('TSV 갱신 %d행' % n)
    else:
        print()
        print('※ preview 만 했다. 쓰려면 apply')


if __name__ == '__main__':
    main()
