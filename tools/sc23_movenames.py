# -*- coding: utf-8 -*-
r"""소울칼리버 II·III 정식 한글판 기술표 → 캐릭터별 기술 이름 목록 (2026-12-11)
  잎마다(/2/N = 캐릭터 기술표) 풀린 글 조각에서 «기술 이름»만 남김(명령·조건 줄 제외), 순서 유지.
  → work/series/<편>_moves.tsv (잎 · 순번 · 이름)
  python tools/sc23_movenames.py <편>"""
import os, sys, io, re, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COND = re.compile(r'\$Q|\[|\]|도중|상태에서|상태로|히트 시|가드 시|앉아서|일어서면서|돌면서|착지할|채 |점프 |접근해|중에|or |8-Way|등을|\\x|⟨|입력|누르|버튼|%')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    tag = sys.argv[1]
    L = [l.split('\t') for l in io.open(os.path.join(ROOT, 'work', 'series', '%s_text.tsv' % tag), encoding='utf-8').read().splitlines()[1:]]
    by = collections.defaultdict(list)
    for leaf, off, t in L:
        if not leaf.startswith('/2/'): continue
        t = t.strip()
        if not t or COND.search(t) or len(t) > 40: continue
        if not re.search('[가-힣]', t): continue
        by[leaf].append(t)
    with io.open(os.path.join(ROOT, 'work', 'series', '%s_moves.tsv' % tag), 'w', encoding='utf-8') as f:
        f.write('잎\t순번\t이름\n')
        for leaf in sorted(by, key=lambda s: [int(x) for x in s.split('/')[1:]]):
            for k, t in enumerate(by[leaf]): f.write('%s\t%d\t%s\n' % (leaf, k, t))
    for leaf in sorted(by, key=lambda s: [int(x) for x in s.split('/')[1:]]):
        print(leaf, len(by[leaf]), ' '.join(by[leaf][:8]))


if __name__ == '__main__':
    main()
