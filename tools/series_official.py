# -*- coding: utf-8 -*-
r"""4편(SE·SC1·IV·V) 기술명 ↔ 정식 한글판(II·III) 기술명 짝짓기 (2026-12-11, 하스피 «정식표기대로 전부 통일»)
  캐릭터 목록마다 정식 목록(3편 우선·2편 보조)과 순서 정렬(Needleman–Wunsch):
    비교 문자열 = 우리 번역 / 원문 한자의 한자음(4편 자료에서 만든 한자→음 사전) 중 높은 쪽
    점수 ≥0.8 기준점 · 기준점 사이 1:1 로 남은 칸 = «사이 짝»(검토)
  → work/series/official_map.tsv : 편 · 목록 · 원문 · 현재 · 정식3 · 점수3 · 정식2 · 점수2 · 종류
  python tools/series_official.py"""
import os, sys, io, re, glob, collections, difflib, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); P = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
import series_cross as S

KAN = re.compile(r'[一-鿿々]')
SUFFIX = re.compile(r'[(（](홀드|캔슬|딜레이|저스트|카운터|유|ホールド|キャンセル|ディレイ)[)）]')


def norm_ko(s):
    s = unicodedata.normalize('NFKC', s)
    s = re.sub(r'^@\d(\\x[0-9A-Fa-f]{2})*', '', s)
    s = SUFFIX.sub('', s)
    return re.sub(r'[\s・·~～\-()（）\[\]「」『』.,!?→]', '', s)


def official():
    out = {}
    for tag in ('sc3', 'sc2'):
        by = collections.defaultdict(list)
        for l in io.open(os.path.join(ROOT, 'work', 'series', '%s_moves.tsv' % tag), encoding='utf-8').read().splitlines()[1:]:
            leaf, k, t = l.split('\t'); by[leaf].append(t)
        for leaf, L in by.items():
            if len(L) >= 40: out[(tag, leaf)] = L
    return out


def ours():
    """(편, 목록) → [(원문, 현재 번역, 위치키)]"""
    G = collections.OrderedDict()
    # SE
    for l in io.open(os.path.join(P, 'souledge-kr-patch', 'work', 'movelist', 'names_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 4: G.setdefault(('SE', c[0]), []).append((c[2], c[3], c[0] + '#' + c[1]))
    # SC1 (머리말 «…の連携» 이 구획 끝)
    os.chdir(ROOT)
    from build_all import load_rows
    sec = 0
    for r in load_rows():
        if r['group'] != '기술명': continue
        j = S.njp(r['orig'])
        if re.search(r'の連携', j): sec += 1; continue
        if re.search(r'中|時|に$|ボタン|ヒット|カウンター|場合|属性あり$|専用|判定|版です|できます|出ます|します|^@', j) and len(j) > 10: continue
        G.setdefault(('SC1', 'sec%02d' % sec), []).append((r['orig'], r['kr'], str(r['id'])))
    # IV·V
    for tag, proj, pre in (('SC4', 'soulcalibur4-kr-patch', 'sc4'), ('SC5', 'soulcalibur5-kr-patch', 'sc5')):
        R = []
        for p in sorted(glob.glob(os.path.join(P, proj, 'work', 'text', 'fixed', pre + '_*.tsv'))):
            R += [l.split('\t') for l in io.open(p, encoding='utf-8').read().splitlines()[1:]]
        R.sort(key=lambda r: (r[1].split('#')[0], int(r[1].split('#')[1]) if '#' in r[1] else 0))
        for r in R:
            f = r[1].split('#')[0]
            if tag == 'SC4' and 'waza' not in f: continue
            if '$' in r[3] or re.fullmatch(r'[ぁ-ゟ・ー\s]+', r[3].strip()) or len(S.njp(r[3])) > 30: continue
            G.setdefault((tag, f), []).append((r[3], r[4], r[0]))
        if tag == 'SC5':      # 기술표 파일만: 정식 목록과 겹치는 이름이 많은 파일
            pass
    return G


DUEUM = {'라': '나', '래': '내', '로': '노', '뢰': '뇌', '루': '누', '르': '느', '랑': '낭', '락': '낙', '란': '난', '람': '남', '랍': '납', '랭': '냉',
         '략': '약', '량': '양', '려': '여', '력': '역', '련': '연', '렬': '열', '렴': '염', '렵': '엽', '령': '영', '례': '예', '료': '요', '룡': '용',
         '류': '유', '륙': '육', '륜': '윤', '률': '율', '륭': '융', '리': '이', '린': '인', '림': '임', '립': '입', '녀': '여', '뇨': '요', '뉴': '유', '니': '이', '닉': '익',
         '록': '녹', '론': '논', '롱': '농', '루': '누', '름': '늠', '릉': '능', '렁': '영'}
UNDUEUM = {}
for _a, _b in DUEUM.items(): UNDUEUM.setdefault(_b, _a)


def eum_dict(G):
    """한자→음(본음): 원문이 한자만이고 번역 음절 수가 같은 짝에서 다수결 — 낱말 첫머리 두음은 본음으로 되돌려 셈"""
    V = collections.defaultdict(collections.Counter)
    for key, L in G.items():
        for jp, ko, _ in L:
            j = re.sub(r'[ノメリレキ・~～()（）]', '', S.njp(jp)); k = re.sub(r'[^가-힣]', '', ko)
            if j and all(KAN.match(c) for c in j) and len(j) == len(k):
                for i, (a, b) in enumerate(zip(j, k)):
                    V[a][b if i else ('#' + b)] += 1
    D = {}
    for a, c in V.items():
        mid = collections.Counter({k: v for k, v in c.items() if not k.startswith('#')})
        if mid: D[a] = mid.most_common(1)[0][0]
        else:
            b = c.most_common(1)[0][0][1:]
            D[a] = UNDUEUM.get(b, b) if b in UNDUEUM and False else b      # 첫머리만 본 한자는 첫머리 음 그대로
    return D


def eum(jp, D=None):
    """원문 한자 → 한자음(hanja 패키지 — 정식판 2·3편과 같은 읽기: 楽=악·囃子=잡자·口無=구무). 괄호 꼬리는 버림.
       ・~ 로 나뉜 낱말마다 따로(두음법칙 낱말 첫머리). 送り가나만 버리고 조사 등 다른 가나가 있으면 ? 를 넣어 변환 안 됨을 알림."""
    import hanja
    j = re.sub(r'[(（][^)）]*[)）]', '', S.njp(jp))
    j = re.sub(r'(.)々', r'\1\1', j)                    # 々 = 앞 글자 되풀이
    out = []
    for part in re.split(r'([・~ ])', j):
        if part in ('・', '~', ' ', ''): out.append(part); continue
        if re.search(r'[のにをはがとでへも]', part) or re.search(r'[ァ-ヺ]', re.sub(r'[ノメリレキ]', '', part)):
            out.append('?'); continue                      # 조사·가타카나 낱말 → 한자음 변환 안 함
        p = re.sub(r'[ぁ-ゟノメリレキ]', '', part)         # 送り가나 버림
        out.append(hanja.translate(p, 'substitution'))
    return ''.join(out)


def eum_old(jp, D):
    """(옛) 우리 번역에서 만든 사전으로 읽기 — 楽·囃 등 오독이 있어 안 씀"""
    j = re.sub(r'[(（][^)）]*[)）]', '', S.njp(jp)); out = []; start = True
    for c in j:
        if KAN.match(c):
            s = D.get(c, '?')
            if start and s in DUEUM: s = DUEUM[s]
            out.append(s); start = False
        elif c in 'ノメリレキしりきけるれちつっ': continue          # 送り가나만 버림(は·を·の 같은 조사는 ? → 한자음 변환 안 함)
        elif re.match(r'[ぁ-ゟァ-ヺ]', c): out.append('?')
        else:
            out.append(c); start = c in '・~ '
    return ''.join(out)


def sim(a, b):
    if not a or not b: return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def align(L, O, D):
    """L = [(jp, ko, key)], O = [official] → 짝 [(i, j, score, 종류)]"""
    n, m = len(L), len(O)
    on = [norm_ko(o) for o in O]
    sc = [[0.0] * m for _ in range(n)]
    for i, (jp, ko, _) in enumerate(L):
        a = norm_ko(ko); e = norm_ko(eum(jp, D)) if KAN.search(jp) else ''
        for j in range(m):
            s = max(sim(a, on[j]), sim(e, on[j]) if e else 0)
            sc[i][j] = s
    # NW: 맞춤 점수 = s(≥0.45 일 때) · 틈 0
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]; bk = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = sc[i - 1][j - 1]
            best, b = dp[i - 1][j], 1
            if dp[i][j - 1] > best: best, b = dp[i][j - 1], 2
            if s >= 0.45 and dp[i - 1][j - 1] + s > best: best, b = dp[i - 1][j - 1] + s, 3
            dp[i][j] = best; bk[i][j] = b
    pairs = []; i, j = n, m
    while i > 0 and j > 0:
        if bk[i][j] == 3: pairs.append((i - 1, j - 1)); i -= 1; j -= 1
        elif bk[i][j] == 1: i -= 1
        else: j -= 1
    pairs.reverse()
    res = {i: (j, sc[i][j], '같음' if sc[i][j] >= 0.999 else ('근접' if sc[i][j] >= 0.8 else '약함')) for i, j in pairs}
    # 기준점(≥0.8) 사이 1:1 틈 짝
    anch = [(i, j) for i, j in pairs if sc[i][j] >= 0.8]
    for (i0, j0), (i1, j1) in zip([(-1, -1)] + anch, anch + [(n, m)]):
        gi = [i for i in range(i0 + 1, i1) if i not in res or res[i][2] == '약함']
        gj = [j for j in range(j0 + 1, j1) if j not in [res[x][0] for x in res if res[x][2] != '약함']]
        if len(gi) == 1 and len(gj) == 1:
            res[gi[0]] = (gj[0], sc[gi[0]][gj[0]], '사이')
    return res, sc


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    O = official(); G = ours(); D = eum_dict(G)
    print('정식 목록', len(O), '· 우리 목록', len(G), '· 한자음 사전', len(D))
    rows = []
    stat = collections.Counter()
    for key, L in G.items():
        if len(L) < 15: continue
        # 목록마다 가장 잘 맞는 3편·2편 목록
        best = {}
        for (tag, leaf), OL in O.items():
            on = set(norm_ko(o) for o in OL)
            hit = sum(1 for jp, ko, _ in L if norm_ko(ko) in on or (KAN.search(jp) and norm_ko(eum(jp, D)) in on))
            if hit > best.get(tag, (0, None))[0]: best[tag] = (hit, leaf)
        res = {}
        for tag in ('sc3', 'sc2'):
            if tag in best and best[tag][0] >= 5:
                r, _ = align(L, O[(tag, best[tag][1])], D)
                res[tag] = (best[tag][1], r)
        for i, (jp, ko, k) in enumerate(L):
            cells = []
            kind = ''
            for tag in ('sc3', 'sc2'):
                if tag in res and i in res[tag][1]:
                    j, s, kd = res[tag][1][i]
                    cells += [O[(tag, res[tag][0])][j], '%.2f' % s]
                    kind = kind or kd
                else:
                    cells += ['', '']
            stat[kind or '없음'] += 1
            rows.append([key[0], key[1], k, jp, ko] + cells + [kind or '없음'])
    with io.open(os.path.join(ROOT, 'work', 'series', 'official_map.tsv'), 'w', encoding='utf-8') as f:
        f.write('편\t목록\t위치\t원문\t현재\t정식3\t점수3\t정식2\t점수2\t종류\n')
        for r in rows: f.write('\t'.join(r) + '\n')
    print('짝 종류', dict(stat))


if __name__ == '__main__':
    main()
