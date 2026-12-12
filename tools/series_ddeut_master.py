# -*- coding: utf-8 -*-
r"""일본식 한자 기술 이름 «뜻풀이 통일» 원장 (2026-12-11 하스피: 1편·IV·V 기술명은 뜻풀이로, 소울엣지 제외, 넣어 문제 생기는 것만 빼고)
  대상 = IV·V «한자 이름 + 다음 줄 히라가나 읽기» 줄 + 1편 일본식 구획(미츠루기·타키·막시·요시미츠)의 한자 든 기술 이름
  중국·한국식 캐릭터(샹화·키릭·황·성미나 등)는 한자음 유지(하스피 2번 결정) — 대상 아님.
  → work/series/ddeut_master.tsv : jp · 읽기 · SC1 · SC4 · SC5 · 뜻풀이(빈칸 = 채울 것)
  이미 work/series/ddeut.tsv(jp → 뜻풀이, 내가 채운 것)가 있으면 그 값을 뜻풀이 칸에 미리 넣음."""
import os, re, io, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import series_cross as S
import series_kanji_moves as K

JP_SECTIONS = {'(첫)', 'after_成美那', 'after_タキ', 'after_アイヴィー'}   # 1편: 머리말이 구획 «끝»에 붙어 있음 → 미츠루기·타키·막시·요시미츠
SKIP = re.compile(r'[中時に]$|構え|入力|状態|ボタン|ヒット|カウンター|場合|属性|専用|判定|版です|できます|出ます|します')
KAN = re.compile(r'[一-鿿々]')


def strip_head(k):
    return re.sub(r'^@\d(\\x[0-9A-Fa-f]{2})*', '', k)


def sc1_rows():
    from build_all import load_rows
    cur = '(첫)'; out = []
    for r in load_rows():
        if r['group'] != '기술명': continue
        j = S.njp(r['orig'])
        m = re.search(r'(.+?)の連携', j)
        if m: cur = 'after_' + m.group(1); continue
        if cur in JP_SECTIONS and KAN.search(j) and not SKIP.search(j):
            out.append((str(r['id']), j, strip_head(r['kr'])))
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    M = collections.OrderedDict()
    def ent(j):
        return M.setdefault(j, dict(read='', SC1='', SC4='', SC5='', ids=[]))
    for i, j, k in sc1_rows():
        e = ent(j); e['SC1'] = k; e['ids'].append('SC1:' + i)
    for tag, proj, pre in (('SC4', 'soulcalibur4-kr-patch', 'sc4'), ('SC5', 'soulcalibur5-kr-patch', 'sc5')):
        for no, loc, jp, rd, ko in K.moves(proj, pre):
            e = ent(S.njp(jp)); e[tag] = ko; e['read'] = e['read'] or rd.strip(); e['ids'].append(tag + ':' + no)
    have = {}
    p = os.path.join(ROOT, 'work', 'series', 'ddeut.tsv')
    if os.path.exists(p):
        for l in io.open(p, encoding='utf-8').read().splitlines():
            c = l.split('\t')
            if len(c) >= 2 and not l.startswith('#'): have[c[0]] = c[1]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(os.path.join(ROOT, 'work', 'series', 'ddeut_master.tsv'), 'w', encoding='utf-8') as f:
        f.write('jp\t읽기\tSC1\tSC4\tSC5\t뜻풀이\tids\n')
        for j, e in M.items():
            f.write('\t'.join([j, e['read'], e['SC1'], e['SC4'], e['SC5'], have.get(j, ''), ' '.join(e['ids'])]) + '\n')
    n = len(M)
    print('일본식 한자 기술 이름 고유 원문', n, '· 1편 있음', sum(1 for e in M.values() if e['SC1']),
          '· IV/V 만', sum(1 for e in M.values() if not e['SC1']), '· 뜻풀이 채움', sum(1 for j in M if j in have))


if __name__ == '__main__':
    main()
