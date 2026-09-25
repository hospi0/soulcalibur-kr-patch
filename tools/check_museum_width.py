# -*- coding: utf-8 -*-
"""뮤지엄 해설(프로필) 줄이 상자 폭을 넘는지 검사한다 (읽기 전용).

프로필 본문은 «한 줄 = 한 항목»이고 원문이 전부 고정폭으로 조판돼 있다.
상자 폭 상한은 원문 줄의 최대 칸수로 잡는다(--cap 으로 바꿀 수 있다).
칸 계산: 전각 1칸 / 반각·공백 0.5칸, 제어 이스케이프는 0칸.
"""
import glob, csv, re, argparse, collections

ESC = re.compile(r'\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\')


def cells(s):
    s = ESC.sub('', s)
    return sum(1.0 if ord(c) > 0x2000 else 0.5 for c in s)


def load():
    rows = []
    for p in sorted(glob.glob('my files/sc_*.tsv')):
        for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'):
            rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--group', default='뮤지엄-해설')
    ap.add_argument('--cap', type=float, default=None)
    ap.add_argument('--list', type=int, default=15)
    ap.add_argument('--out')
    a = ap.parse_args()
    rows = [r for r in load() if r['group'] == a.group]
    dist = collections.Counter(cells(r['orig']) for r in rows)
    cap = a.cap if a.cap else max(dist)
    print('%s %d행 / 원문 칸수 상위 %s' % (a.group, len(rows), sorted(dist.items())[-6:]))
    print('상자 폭 상한 = %.1f칸' % cap)
    over = [(cells(r['kr']) - cap, r) for r in rows if r['kr'] and cells(r['kr']) > cap]
    over.sort(key=lambda x: -x[0])
    print('초과 %d행 (%.1f%%)' % (len(over), len(over) / max(1, len(rows)) * 100))
    print('초과폭 분포:', sorted(collections.Counter(round(d * 2) / 2 for d, _ in over).items()))
    for d, r in over[:a.list]:
        print('  %s +%.1f  %-26s | %s' % (r['id'], d, r['orig'], r['kr']))
    if a.out:
        with open(a.out, 'w', encoding='utf-8', newline='') as f:
            f.write('id\toffset\tbudget\t초과칸\torig\tkr\n')
            for d, r in over:
                f.write('%s\t%s\t%s\t%.1f\t%s\t%s\n' % (r['id'], r['offset'], r['budget'], d, r['orig'], r['kr']))
        print('→', a.out)


if __name__ == '__main__':
    main()
