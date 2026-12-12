# -*- coding: utf-8 -*-
r"""소울 시리즈 4편(소울엣지 PS1 · 소울칼리버 DC · IV · V) 번역 대조(2026-12-11)
  같은 일본어 원문(짧은 항목 = 기술명·용어·이름)인데 한글이 다른 것 → work/review/series_diff.tsv
  인물 이름 표기 변형 집계 → work/review/series_names.tsv
  python tools/series_cross.py"""
import os, re, io, sys, glob, unicodedata, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); P = os.path.dirname(ROOT)
sys.path.insert(0, HERE)


def njp(s):
    s = unicodedata.normalize('NFKC', s)
    s = re.sub(r'\\x[0-9A-Fa-f]{2}|\\[rnt]|\$[A-Za-z]\d*/?|@\d|\s', '', s)
    return s.replace('･', '・').replace('〜', '~').replace('～', '~')


def nko(s):
    s = unicodedata.normalize('NFKC', s)
    s = re.sub(r'\\x[0-9A-Fa-f]{2}|\\[rnt]|\$[A-Za-z]\d*/?|@\d', '', s)
    return s.replace('･', '・').replace('·', '・').replace('〜', '~').replace('～', '~').strip()


def load():
    G = collections.OrderedDict()
    # 소울엣지 기술표
    se = []
    for l in io.open(os.path.join(P, 'souledge-kr-patch', 'work', 'movelist', 'names_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 4: se.append((c[0] + '#' + c[1], c[2], c[3], '기술명'))
    G['SE'] = se
    # 소울칼리버 DC
    os.chdir(ROOT)
    from build_all import load_rows
    G['SC1'] = [(str(r['id']), r['orig'], r['kr'], r['group']) for r in load_rows()]
    for tag, proj, pre in (('SC4', 'soulcalibur4-kr-patch', 'sc4'), ('SC5', 'soulcalibur5-kr-patch', 'sc5')):
        L = []
        for p in sorted(glob.glob(os.path.join(P, proj, 'work', 'text', 'fixed', pre + '_*.tsv'))):
            for l in io.open(p, encoding='utf-8').read().splitlines()[1:]:
                c = l.split('\t')
                if len(c) >= 5: L.append((c[0], c[3], c[4], c[1].split('/')[0] + ('/waza' if 'waza' in c[1] else '')))
        G[tag] = L
    return G


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    G = load()
    idx = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))   # jp -> game -> ko 개수
    ids = collections.defaultdict(lambda: collections.defaultdict(list))
    for g, L in G.items():
        for i, jp, ko, grp in L:
            j = njp(jp)
            if not j or not ko.strip() or len(j) > 24: continue
            idx[j][g][nko(ko)] += 1; ids[j][g].append(i)
    out = []
    for j, d in idx.items():
        kos = set(k.replace(' ', '') for c in d.values() for k in c)
        if len(d) >= 2 and len(kos) > 1:
            out.append((j, d))
    out.sort(key=lambda x: (-len(x[1]), x[0]))
    os.makedirs('work/review', exist_ok=True)
    with io.open('work/review/series_diff.tsv', 'w', encoding='utf-8') as f:
        f.write('jp\tSE\tSC1\tSC4\tSC5\tSC1_id\n')
        for j, d in out:
            f.write('\t'.join([j] + [' | '.join('%s(%d)' % kv for kv in d[g].most_common()) if g in d else '' for g in G] +
                              [','.join(ids[j]['SC1'][:6])]) + '\n')
    print('게임별 항목', {g: len(L) for g, L in G.items()})
    print('두 편 이상 같은 원문(24자 이하)', sum(1 for d in idx.values() if len(d) >= 2), '· 번역이 갈린 것', len(out))
    print('→ work/review/series_diff.tsv')


if __name__ == '__main__':
    main()
