# -*- coding: utf-8 -*-
r"""소울 시리즈 4편(SE·SC1·IV·V) «긴 글 포함» 고유명사 통일 전수 검사 (2026-12-12, 하스피 «용어 통일 전수검사해»)
  series_cross.py 는 24자 이하 짧은 항목(기술명)만 봤다 → 뮤지엄·캐릭터 소개·스토리 속 유파·무기·출신·인물·용어가 빠짐
  (타키 夢想抜刀流 = 몽상/무소/무소 /무상 발도류 네 가지로 들어감).

  ① 항목 칸: 원문 «流派·使用流派·武器·使用武器·武器名·出身·通称·別名» 뒤 값 ↔ 번역의 같은 칸 값 → 원문 값별 번역 변형
  ② 용어 사전 = ①의 값 + 인물·용어 씨앗(TERMS). 원문에 그 낱말이 든 «모든 줄»에서 번역에 쓰인 표기를
     퍼지 부분 일치로 찾아 변형 집계(정식 = II·III 정식 한글판 글에 나오는 변형 > 다수결)
  → work/review/series_terms.tsv  (원문 · 정식 · 변형(개수·편) · 줄 예)
     work/review/series_terms_rows.tsv (고칠 줄: 편 · 번호 · 원문 낱말 · 현재 표기 · 정식)
  python tools/series_terms.py"""
import os, re, io, sys, glob, unicodedata, collections, difflib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); P = os.path.dirname(ROOT)
sys.path.insert(0, HERE)

TOK = re.compile(r'\{\d+\}|W\d+W\d+|\\x[0-9A-Fa-f]{2}|\$[A-Za-z]\d*/?|@\d|<[^>]{1,12}>')


def clean(s):
    s = unicodedata.normalize('NFKC', s)
    s = s.replace('\\r\\n', '|').replace('\\n', '|').replace('\n', '|')
    s = TOK.sub('|', s)
    return s


def load():
    rows = []   # (편, 번호, jp, ko)
    # 소울엣지: 스토리(번역분할 → 번역완료, 뒤가 이김) · 평문 · 격자 · 기술표
    se = collections.OrderedDict()
    for d in ('번역분할', '번역완료'):
        for p in sorted(glob.glob(os.path.join(P, 'souledge-kr-patch', 'my files', d, '*.tsv'))):
            for l in io.open(p, encoding='utf-8').read().splitlines()[1:]:
                c = l.split('\t')
                if len(c) >= 13 and c[12].strip():
                    se['story#' + c[0]] = (c[10], c[12])
    for f in ('02_평문.tsv', '04_격자.tsv'):
        for l in io.open(os.path.join(P, 'souledge-kr-patch', 'my files', '추출', f), encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 5 and c[4].strip():
                se[f[:2] + '#' + c[1]] = (c[3].replace('＿', ''), '＿' + c[4])     # ＿ 는 빌드 규칙 뒤에 지움
    mv = os.path.join(P, 'souledge-kr-patch', 'work', 'movelist', 'names_ko.tsv')
    for l in io.open(mv, encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 4: se['move#' + c[0] + '#' + c[1]] = (c[2], c[3])
    # 엣지 빌더가 빌드 때 거는 표기 규칙(SERIES_RE)까지 거친 «실제로 들어갈» 번역으로
    sys.path.insert(0, os.path.join(P, 'souledge-kr-patch', 'tools'))
    import build_se
    def se_final(k, o):
        if k.startswith('move#'): return o
        if o.startswith('＿'): return build_se.series_terms(o[1:].strip()).replace('＿', '')
        return build_se.series_terms(o.strip())
    rows += [('SE', k, j, se_final(k, o)) for k, (j, o) in se.items()]
    # 1편: 빌더 최종 행
    cwd = os.getcwd(); os.chdir(ROOT)
    from build_all import load_rows
    rows += [('SC1', str(r['id']), r['orig'], r['kr']) for r in load_rows()]
    os.chdir(cwd)
    for tag, proj, pre in (('SC4', 'soulcalibur4-kr-patch', 'sc4'), ('SC5', 'soulcalibur5-kr-patch', 'sc5')):
        for p in sorted(glob.glob(os.path.join(P, proj, 'work', 'text', 'fixed', pre + '_*.tsv'))):
            for l in io.open(p, encoding='utf-8').read().splitlines()[1:]:
                c = l.split('\t')
                if len(c) >= 5 and c[4].strip(): rows.append((tag, c[0], c[3], c[4]))
    return rows


def official_text():
    t = []
    for tag in ('sc2', 'sc3'):
        for l in io.open(os.path.join(ROOT, 'work', 'series', '%s_text.tsv' % tag), encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 3: t.append(clean(c[2]))
    return '\n'.join(t)


# ① 항목 칸 ------------------------------------------------------------
JP_LAB = [('流派', r'(?:使用)?流派'), ('武器', r'(?:使用)?武器(?!名)'), ('武器名', r'武器名'), ('出身', r'出身'),
          ('通称', r'通称'), ('別名', r'別名')]
KO_LAB = {'流派': r'(?:사용\s*)?유파', '武器': r'(?:사용\s*)?무기(?!\s*(?:명|이름))', '武器名': r'무기\s*(?:명|이름)',
          '出身': r'출신', '通称': r'통칭', '別名': r'별명'}
SEP = r'[\s　]*[:：][\s　]*'


def field_vals(s, lab_re):
    out = []
    for m in re.finditer(lab_re + SEP + r'([^|\n]+)', s):
        v = re.sub(r'[\s　]+$', '', m.group(1)).strip(' 　')
        if v: out.append(v)
    return out


# ② 씨앗: 인물·용어 (원문 → 정식 후보; 정식판 글에서 다시 확인)
TERMS = {
    'ソウルエッジ': '소울엣지', 'ソウルキャリバー': '소울칼리버', 'エッジマスター': '엣지마스터',
    'ミツルギ': '미츠루기', '御剣': '미츠루기', 'タキ': '타キ', 'ソフィーティア': '소피티아', 'ジークフリート': '지크프리트',
    'ヴォルド': '볼도', 'ロック': '록', 'セルバンテス': '세르반테스', 'リロン': '이룡', '李龍': '이룡', 'ソン・ミナ': '성미나',
    '成美那': '성미나', 'ナイトメア': '나이트메어', 'アイヴィー': '아이비', 'キリク': '키릭', 'マキシ': '막시',
    'シャンファ': '샹화', '香華': '샹화', 'アスタロス': '아스타로스', 'リザードマン': '리저드맨', 'イェンサン': '이연',
    'ヒルダ': '힐더', 'ザサラメール': '자사라멜', 'ティラ': '티라', 'セツカ': '세츠카', 'ユンスン': '윤성', 'カサンドラ': '카산드라',
    'タリム': '탈림', 'ラファエル': '라파엘', 'ヴァン': '반', 'アルゴル': '알골', 'パトロクロス': '파트로클로스', 'ピュラ': '퓨라',
    'ナツ': '나츠', 'レイシャ': '레이샤', 'ジーウィ': '지위', 'エイオン': '에이온', 'ヴィオラ': '비올라', 'ダンピエール': '당피에르',
    'ハン・ミョンジュン': '한명준', '韓明浄': '한명준', 'ホァン': '황', '黄成京': '황성경', '吉光': '요시미츠', 'ヨシミツ': '요시미츠',
    '卍党': '만지당', '封魔の里': '봉마의 마을', 'ファウスト': '파우스트', 'ミストルティン': '미스틸테인',
    '夢想抜刀流': '몽상발도류', '天賦古砕流': '천부고쇄류', '裂鬼丸': '렛키마루', '滅鬼丸': '멧키마루', '是藤': '코레후지',
    '鴛鴦鉞': '원앙월', 'クロノス': '크로노스', 'グレイブ': '그레이브',
}
del TERMS['タキ']; TERMS['タキ'] = '타키'


ALT = {   # 같은 원문의 알려진 다른 표기(찾기 후보일 뿐, 정식은 정식판 글·다수결로 정함)
    '裂鬼丸': ['렛키마루', '열귀환', '렉키마루'], '滅鬼丸': ['멧키마루', '멸귀환', '멕키마루'], '是藤': ['코레후지', '제등', '코레토우'],
    '夢想抜刀流': ['몽상발도류', '무소발도류', '무상발도류'], '天賦古砕流': ['천부고쇄류', '덴부고사이류', '부고사이류'],
    '吉光': ['요시미츠', '길광'], 'マキシ': ['막시', '마키시', '맥시'], 'キリク': ['키릭', '킬릭', '키리쿠'],
    'ヴォルド': ['볼도', '볼드'], 'アイヴィー': ['아이비', '아이비'], 'ヒルダ': ['힐더', '힐다', '힐데'],
    '我流': ['자기류', '자류', '독학', '아류'], '無双龍破': ['무쌍룡파', '무쌍용파'], '李龍': ['이룡', '리롱', '이 룡'],
    'リロン': ['이룡', '리롱'], '雷神丸、風神丸': ['라이진마루, 후진마루', '뇌신환, 풍신환'],
    'ヌンチャク': ['눈차쿠', '쌍절곤', '눈차크'], '蛇腹剣': ['사복검', '자벌레검'], '十手': ['십수', '짓테', '짓테'],
    '長巻': ['장권', '나가마키', '나기나타'], '棍': ['곤', '곤봉'],
}
KAN = re.compile(r'[一-鿿々]')
# 정식 표기 못 박기: 하스피 결정(12-11 막시·키릭 유지) + 정식판 문맥 확인(앞 글자 잘림·끝 글자)
CANON = {'マキシ': '막시', 'キリク': '키릭', '真行山臨勝寺': '진행산임승사', 'フランベルジュ': '플랑베르쥬'}
SKIP_T = {'ソウルエッジの', '「裂鬼丸」', '鬼丸', '自分自身', '先祖伝来の斬馬刀'}


def nos(s):
    return re.sub(r'[\s　]', '', s)


def cands_of(t, seed, extra=()):
    c = {nos(seed)} | {nos(x) for x in ALT.get(t, [])} | {nos(x) for x in extra}
    if KAN.search(t):
        try:
            import hanja
            c.add(nos(hanja.translate(t, 'substitution')))
        except Exception:
            pass
    return {x for x in c if len(x) >= 2 and not KAN.search(x)}


def fuzzy_find(ko, cands):
    """띄어쓰기 뺀 ko 안에서 후보 중 하나와 가장 비슷한 부분(길이 = 후보 길이 −1 ~ +1, 2자 이상) → (부분, 원래 띄어쓴 꼴, 비율)"""
    K = nos(ko); best = (None, 0)
    for t in cands:
        if t in K: return t, 1.0
    for t in cands:
        for L in range(max(2, len(t) - (1 if len(t) >= 4 else 0)), len(t) + 2):
            for i in range(0, len(K) - L + 1):
                sub = K[i:i + L]
                if '|' in sub: continue
                r = difflib.SequenceMatcher(None, sub, t).ratio()
                if r > best[1]: best = (sub, r)
    return best


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = load()
    off = official_text(); OFF = nos(off)
    print('줄 수', collections.Counter(r[0] for r in rows))
    # ① 항목 칸 짝
    F = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))   # (칸, jp값) -> ko값 -> 편
    FX = collections.defaultdict(list)
    for g, i, jp, ko in rows:
        J, K = clean(jp), clean(ko)
        for lab, jre in JP_LAB:
            jv = field_vals(J, jre); kv = field_vals(K, KO_LAB[lab])
            if jv and len(jv) == len(kv):
                for a, b in zip(jv, kv):
                    a = re.sub(r'[\s　]', '', a)
                    F[(lab, a)][b][g] += 1; FX[(lab, a, b)].append('%s:%s' % (g, i))
    # 사전 = 씨앗 + 항목 값(가나·한자 든 것, 숫자 아닌 것)
    terms = dict(TERMS); FV = {}
    for (lab, a), d in F.items():
        if lab in ('流派', '武器', '武器名', '出身', '通称', '別名') and len(a) >= 2 and not re.fullmatch(r'[\d０-９歳cmkg/／.・]+', a) \
                and not re.search(r'[ぁ-ゖ]', a.replace('の', '')) and a not in ('不明', 'なし'):
            c = collections.Counter()
            for b, gg in d.items(): c[b] += sum(gg.values())
            if a not in terms: terms[a] = c.most_common(1)[0][0]
            FV[a] = list(c)
    CA = {t: cands_of(t, c, FV.get(t, [])) for t, c in terms.items()}
    # ② 줄마다 표기 찾기
    V = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))   # jp -> 표기 -> 편
    VX = collections.defaultdict(list)
    for g, i, jp, ko in rows:
        J = clean(jp).replace(' ', '').replace('　', ''); K = clean(ko)
        for t, cand in terms.items():
            if t not in J or t in SKIP_T: continue
            if t == 'ロック' and re.search(r'ロック[オア]|ブロック|ロックオン|ロックアップ|[ァ-ヶー]ロック', J): continue
            if t == 'タキ' and re.search(r'[ァ-ヶー]タキ|タキ[ァ-ヶー]', J): continue
            if t == 'ヴァン' and re.search(r'ヴァン[ァ-ヶー]|[ァ-ヶー]ヴァン', J): continue
            sub, r = fuzzy_find(K, CA[t])
            key = sub if r >= 0.75 else '(없음)'
            V[t][key][g] += 1; VX[(t, key)].append('%s:%s' % (g, i))
    # 정식 판정
    out = []; fixrows = []
    for t, d in V.items():
        forms = {k: sum(v.values()) for k, v in d.items() if k != '(없음)'}
        if not forms: continue
        offs = [k for k in forms if len(k) >= 2 and k in OFF]
        offs = [k for k in offs if not any(k != o and k in o for o in offs)]      # 더 긴 정식 표기의 조각은 뺌
        canon = max(offs, key=lambda k: (OFF.count(k), forms[k])) if offs else max(forms, key=forms.get)
        # 후보 중 정식판에만 있고 우리 번역엔 없는 더 긴 표기(예: 플랑베르 → 플랑베르주)
        longer = [c for c in CA[t] if canon in c and c != canon and c in OFF]
        if longer: canon = max(longer, key=len)
        if t in CANON: canon = CANON[t]
        ev = ' '.join('%s×%d' % (c, OFF.count(c)) for c in sorted(CA[t] | set(forms), key=len, reverse=True) if len(c) >= 2 and c in OFF)
        bad = {k for k in forms if k != canon}
        if t in CANON: ev += ' (못 박음)'
        if not bad and '(없음)' not in d: continue
        out.append((t, canon, ('II·III ' + ev) if offs else '다수', d))
        for k in bad:
            for x in VX[(t, k)]: fixrows.append((x, t, k, canon))
    out.sort(key=lambda x: -sum(sum(v.values()) for k, v in x[3].items() if k != x[1] and k != '(없음)'))
    os.makedirs(os.path.join(ROOT, 'work', 'review'), exist_ok=True)
    with io.open(os.path.join(ROOT, 'work', 'review', 'series_terms.tsv'), 'w', encoding='utf-8') as f:
        f.write('원문\t정식\t근거\t변형(개수:편)\t(없음)\t예\n')
        for t, canon, why, d in out:
            vs = ' | '.join('%s(%s)' % (k, ','.join('%s%d' % (g, n) for g, n in v.items()))
                            for k, v in sorted(d.items(), key=lambda kv: -sum(kv[1].values())) if k not in (canon, '(없음)'))
            no = ','.join('%s%d' % (g, n) for g, n in d.get('(없음)', {}).items())
            ex = ' '.join(VX[(t, k)][0] for k in d if k not in (canon, '(없음)'))
            f.write('\t'.join([t, canon, why, vs, no, ex]) + '\n')
    with io.open(os.path.join(ROOT, 'work', 'review', 'series_terms_rows.tsv'), 'w', encoding='utf-8') as f:
        f.write('편:번호\t원문 낱말\t현재\t정식\n')
        for r in sorted(fixrows): f.write('\t'.join(r) + '\n')
    with io.open(os.path.join(ROOT, 'work', 'review', 'series_fields.tsv'), 'w', encoding='utf-8') as f:
        f.write('칸\t원문 값\t번역 변형(편별)\n')
        for (lab, a), d in sorted(F.items()):
            if len(d) > 1:
                f.write('\t'.join([lab, a, ' | '.join('%s(%s)' % (b, ','.join('%s%d' % kv for kv in gg.items())) for b, gg in d.items())]) + '\n')
    print('사전 낱말', len(terms), '· 표기 갈린 낱말', len(out), '· 고칠 줄', len(fixrows))
    print('항목 칸 갈림', sum(1 for d in F.values() if len(d) > 1))


if __name__ == '__main__':
    main()
