# -*- coding: utf-8 -*-
r"""시리즈 정식 표기 통일 계획 (2026-12-11 하스피: «정발대로 전부 통일 · 막시·키릭은 그대로 · 쉐도우는 섀도우 · 등을 돌린 채는 칸 모자라면 줄여도 됨»)
  규칙(먼저 걸린 것 우선):
   M  손 짝짓기 work/series/official_manual.tsv (세츠카·뜻 예외)
   K  일본식 한자 기술명(미츠루기·타키·막시·요시미츠, IV·V 읽기 달린 한자 이름) → 한자음, 같은 캐릭터 정식 목록에 한자음이 같은(≥0.8) 이름이 있으면 그 표기
   C  IV·V 가타카나 중국식 기술명 → 1편 한자음(원문 같은 것)
   T  자세·용어: 霞=안개 · 居合=거합 · 背向け(기술명 끝 ~) = ~블라인드 스탠스 · 背向け(조건) = 등을 돌린 채 · 맥시→막시 · 에지마스터→엣지마스터 · 8WAY RUN→8-Way Run
   L  외래어 낱말(가타카나 기술명 안): LOAN 사전(정식판 3편 우선)
  → work/series/apply_plan.tsv (편 · 위치 · 원문 · 현재 · 새 · 규칙)
  --write : 1편 work/tr_extra/sc_24.tsv · IV·V work/text/series_override.tsv · 엣지 work/movelist/official_align.tsv
  python tools/series_apply.py [--write]"""
import os, sys, io, re, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); P = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
import series_cross as S
import series_official as SO

LOAN = [('슬래시', '슬래쉬'), ('에지', '엣지'), ('캐논볼', '캐넌볼'), ('캐논', '캐넌'), ('스패로', '스패로우'), ('크래시', '크래쉬'),
        ('블라스트', '블래스트'), ('프런트', '프론트'), ('마카브르', '마카브레'), ('섀도', '섀도우'), ('새도우', '섀도우'), ('쉐도우', '섀도우'),
        ('호리즌탈', '호리존탈'), ('보텀즈', '보톰즈'), ('리추얼', '리튜얼'), ('플레잉', '프레잉'), ('포춘', '포츈'), ('플로', '플로우'),
        ('서프라이즈', '서플라이즈'), ('마엘스트롬', '메일스트롬'), ('메일슈트롬', '메일스트롬'), ('워십퍼', '워시퍼'), ('티아마트', '티아매트'),
        ('엄브렐라', '엄브렐러'), ('헤드밧', '헤드벗'), ('스매시', '스매쉬'), ('스팅어', '스팅거'), ('액스', '엑스'), ('미라주', '미라지'),
        ('토르나도', '토네이도'), ('건틀렛', '건틀릿'), ('램파트', '램퍼트'), ('제너레이트', '제네레이트'), ('플레어', '플래어'),
        ('스플래시', '스플래쉬'), ('새틀라이트', '새터라이트'), ('어센드', '아센드'), ('스크래치', '스크랫치'), ('클로', '크로'), ('스로', '스로우'),
        ('로킥', '로우 킥'), ('로우킥', '로우 킥'), ('기요틴', '길로틴'), ('갤리온', '갈레온'), ('스코피온', '스콜피온'), ('스코피온즈', '스콜피온즈'),
        ('크레센트', '클레센트'), ('액시스', '액시즈'), ('피싱', '피어싱'), ('엘보우', '엘보')]
LOAN_RE = [(re.compile(r'(?<![가-힣])' + re.escape(a) + r'(?![가-힣])'), b) for a, b in LOAN]
KAN = re.compile(r'[一-鿿々]')
# W 무기 이름 정식 표기 — (원문에 있어야 하는 일본어, 틀린 한글 정규식, 정식 한글). 정식판 III(/3/521) 우선, 없으면 II.
#   짝은 캐릭터별 무기 순서(III·IV 같음)로 맞춤. ⛔우게츠 «카케우치»(정식판 표기)는 거센소리 규칙과 어긋나 카게우치 유지.
_W = [
    ('離レ是藤', r'이 ?시등', '코레후지(이)'), ('是藤', r'고레후지', '코레후지'), ('獅子王', r'시시오', '사자왕'),
    ('裂鬼丸', r'열귀마루', '열귀환'), ('滅鬼丸', r'멸귀마루', '멸귀환'), ('影縫', r'영봉', '카게누이'), ('影斬', r'영참', '카게키리'),
    ('クリス・ナーガ', r'크리스 나가', '크리스·나가'), ('ギロチン', r'기요틴', '길로틴'), ('フランベルジュ', r'플랑베르주', '플랑베르쥬'),
    ('オメガソード', r'오메가소드', '오메가 소드'), ('ダマスカス', r'다마스쿠스', '다마스커스'), ('フレスベルグ', r'흐레스벨그', '후레스베르그'),
    ('アサシンダガー', r'어쌔신 대거', '어새신 대거'), ('ヴァジュラ', r'바즈라', '바쥬라'), ('フレイムタン', r'플레임 텅', '플레임 턴'),
    ('ブルークリスタルロッド', r'블루 크리스털 로드', '블루 크리스탈 롯드'), ('オリハルコン', r'오리할콘', '오리하르콘'),
    ('(?<![ァ-ヺ])グラム(?![ァ-ヺ])', r'(?<![가-힣])그람(?![가-힣])', '글램'), ('グレートソード', r'그레이트 소드', '그레이트 스워드'),
    ('ロパロン', r'로파론', '로팔론'), ('ワイヤキン', r'와이어킨', '와야킨'), ('カレイドスコープ', r'칼레이도스코프', '카레이드 스코프'),
    ('エッジ', r'(?<![가-힣])에지(?![가-힣])', '엣지'), ('アムド', r'(?<![가-힣])암드(?![가-힣])', '아무드'), ('タバルジン', r'타바르진', '타바진'),
    ('カスターネ', r'카스타네', '카스탄'), ('景清', r'가게키요', '카게키요'), ('大王烏賊', r'대왕오징어', '대왕 오징어'),
    ('クルトゥエス', r'쿠르투에스', '클루투에스'), ('テラームーン', r'테라 문', '테러 문'), ('ブローバ', r'브로바', '부로바'),
    ('フィランギ', r'피랑기', '피란기'), ('フランベット', r'(?:프랑|플랑)베트', '프랑베르트'), ('ホーリーアントラー', r'홀리 앤틀러', '홀리 엔틀러'),
    ('サリカ', r'살리카', '사리카'), ('サイドハルパー', r'사이드 하르퍼', '사이드 하르페'), ('ヴァルキュリエ', r'발키리에', '발키리'),
    ('カッツヴァルゲル', r'카츠발거', '카츠바르거'), ('ラム・ダオ', r'람 다오', '람·다오'), ('雨月', r'우월 ', '우게츠 '),
    ('アイゼルネドロッセル', r'아이젤네 드로셀', '아이젤 네드롯셀'), ('アンクゥ', r'앙쿠', '앙크우'), ('イルカルラ', r'일카를라', '이르칼라'),
    ('カフジエル', r'카후지엘', '카프젤'), ('バロール', r'발로르', '밸러'), ('ムリティユ', r'므리티유', '므튜'),
    ('連ね小柄', r'이은 고즈카', '코즈카 쌍절곤'), ('ノーザンスター', r'노던 스타', '북극성'), ('(?<![ァ-ヺ])カルド(?![ァ-ヺ])', r'카르도', '카드'),
    ('逆手十六夜', r'역수 이자요이', '역수십육야'), ('肉斬大包丁', r'육참 대식도', '육참대포정'), ('アルラウネ', r'알라우네', '아를라우네'),
    # 갑옷·장신구(정식판 III 장비 목록과 같은 물건이 확실한 것만 — 12-11)
    ('ハーミットフード', r'허미트 후드', '허밋 후드'), ('チロリアンハット', r'티롤리안 햇', '티롤리안 모자'), ('和製眼帯', r'일본식 안대', '일본제 안대'),
    ('仙人帽', r'선인 모자', '신선 모자'), ('ブレストプレート', r'브레스트플레이트', '브레스트 플레이트'), ('レザーグローブ', r'레더 글러브', '가죽 글러브'),
    ('二郎刀', r'지로도', '이랑도'), ('イグニス・ファトゥス', r'이그니스 파투스', '이그니스 패튜어스'), ('Fソード', r'F 소드', 'F 스워드'),
    # 용어 통일 전수 검사(12-12, tools/series_terms.py) — 정식판 II·III 표기. 눈차쿠·이룡은 하스피 이전 결정대로 유지.
    ('夢想抜刀流', r'(?:무소|무상) ?발도류', '몽상발도류'), ('裂鬼丸', r'렛키마루', '열귀환'), ('滅鬼丸', r'멧키마루', '멸귀환'),
    ('ツヴァイハンダー', r'츠바이핸더', '츠바이한더'), ('是藤', r'(?<![가-힣])(?:제등|코레토우)', '코레후지'),
    ('フランベルジュ', r'(?:플랑|플람)베르(?:주|쥬)?', '플랑베르쥬'), ('真行山臨勝寺', r'(?<![가-힣])(?:신|진)?( ?)행산( ?)임승사', '진행산 임승사'),
    ('蛇腹剣', r'자벌레검', '사복검'), ('クルトゥエス', r'크루투에스', '클루투에스'), ('ギュルクス', r'귤쿠스|귀르크스|(?<![가-힣])르크스', '규르크스'),
    ('無双龍破', r'무쌍용파', '무쌍룡파'), ('我流', r'(?<![가-힣])자류', '자기류'), ('マキシ', r'(?<![가-힣])맥시(?!멈)', '막시'),
    ('(?<![一-鿿])吉光(?![一-鿿])', r'(?<![가-힣])길광(?![가-힣])', '요시미츠'), ('ヴォルド', r'(?<![가-힣])볼드', '볼도'), ('御剣', r'미쓰루기', '미츠루기'),
    ('天賦古砕流', r'(?:덴부 ?고사이류|(?<![가-힣])부 ?고사이류|천부 고쇄류)', '천부고쇄류'), ('長巻', r'나기마키|나기나타|나가마키', '장권'),
    ('石棒', r'돌곤봉|(?<![가-힣])석봉', '돌몽둥이'), ('万字忍術', r'만자 ?인술', '만자 닌술'), ('十手', r'(?<![가-힣])짓테', '십수'),
]
WPN = [(re.compile(a), re.compile('(?:' + b + r')(?P<j>[」』）)]?(?:은|는|이|가|을|를|과|와|으로|로)(?![가-힣]))?'), c) for a, b, c in _W]
_JP = {'은': ('은', '는'), '는': ('은', '는'), '이': ('이', '가'), '가': ('이', '가'), '을': ('을', '를'), '를': ('을', '를'),
       '과': ('과', '와'), '와': ('과', '와'), '으로': ('으로', '로'), '로': ('으로', '로')}


def josa(word, tail):
    """바꾼 낱말 뒤 조사를 받침에 맞춤(닫는 괄호 하나 건너뜀). tail = 괄호+조사"""
    if not tail: return ''
    br = tail[0] if tail[0] in '」』）)' else ''; j = tail[len(br):]
    if not j: return br
    ch = re.sub(r'[^가-힣]', '', word)[-1:] or '가'
    jong = (ord(ch) - 0xAC00) % 28
    a, b = _JP[j]
    if j in ('으로', '로'): return br + (b if jong in (0, 8) else a)
    return br + (a if jong else b)
KATA2 = re.compile(r'[ァ-ヺ]{2,}')
JP_SEC = {'御剣平四朗': None}            # 1편 머리말(구획 끝) — 일본식 구획 = 첫 구획·成美那 뒤(타키)·タキ 뒤(막시)·アイヴィー 뒤(요시미츠)
SC1_JP_AFTER = {None, '成美那', 'タキ', 'アイヴィー'}


def manual():
    M = {}
    for l in io.open(os.path.join(ROOT, 'work', 'series', 'official_manual.tsv'), encoding='utf-8').read().splitlines():
        if l and not l.startswith('#'):
            a, b = l.split('\t'); M[S.njp(a)] = b
    return M


def fix_josa(t):
    import apply_josa
    return apply_josa.fix(t)


def loan(t):
    for r, b in LOAN_RE: t = r.sub(b, t)
    return t


def is_eum(jp, ko):
    k = re.sub(r'[^가-힣]', '', re.sub(r'[(（].*?[)）]', '', ko))
    j = re.sub(r'[(（].*?[)）]', '', S.njp(jp))
    nk = len(KAN.findall(j))
    return nk > 0 and len(k) <= nk + len(re.findall(r'[ァ-ヺ]', j)) and ' ' not in ko.strip()


import subprocess
SC_OVR = {'SC4': os.path.join(P, 'soulcalibur4-kr-patch'), 'SC5': os.path.join(P, 'soulcalibur5-kr-patch')}
SE_DIR = os.path.join(P, 'souledge-kr-patch', 'work', 'movelist')
SE_SKIP = {'ホイール・オブ・フォーチュン', 'ミュートローキック'}


def regen(base_only):
    """각 편 생성기 다시 돌리기. base_only = 덮어쓰기 표를 치우고(.prev) 원래 상태로"""
    for g, d in SC_OVR.items():
        p = os.path.join(d, 'work', 'text', 'series_override.tsv')
        if base_only and os.path.exists(p): os.replace(p, p + '.prev')
        r = subprocess.run([sys.executable, os.path.join(d, 'tools', 'apply_fixes.py')], cwd=d, capture_output=True, text=True, encoding='utf-8')
        if r.returncode: raise SystemExit('%s apply_fixes 실패\n%s' % (g, r.stdout[-800:] + r.stderr[-800:]))
        print(g, r.stdout.strip().splitlines()[0] if r.stdout.strip() else '')
    p = os.path.join(SE_DIR, 'official_align.tsv')
    if base_only and os.path.exists(p): os.replace(p, p + '.prev')
    r = subprocess.run([sys.executable, os.path.join(SE_DIR, 'to_ko.py')], cwd=SE_DIR, capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise SystemExit('SE to_ko 실패\n' + r.stdout[-800:] + r.stderr[-800:])


def write_out(plan):
    import build_all as B, sc1_fixes as F
    # 1편: 원래 표(sc_24 뺀) + 계획 + 점검 고침 → work/tr_extra/sc_24.tsv
    rows = B.load_rows(raw=True)
    newk = {int(p[1]): p[4] for p in plan if p[0] == 'SC1'}
    for r in rows:
        if r['id'] in newk: r['kr'] = newk[r['id']]
    qa = F.fixes(rows)
    for r in rows:
        if r['id'] in qa: r['kr'] = qa[r['id']]
    base = {r['id']: r['kr'] for r in B.load_rows(raw=True)}
    ch = [r for r in rows if r['kr'] != base[r['id']]]
    with io.open(os.path.join(ROOT, 'work', 'tr_extra', 'sc_24.tsv'), 'w', encoding='utf-8') as f:
        f.write('id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n')
        for r in sorted(ch, key=lambda r: r['id']):
            f.write('%d\t%s\t%06X\t%d\t%d\t%s\t%s\t%s\n' % (r['id'], r['file'], r['off'], r['len'], r['bud'], r['group'], r['orig'], r['kr']))
    print('1편 sc_24.tsv', len(ch), '줄 (계획', len(newk), '· 점검 고침', len(qa), ')')
    # IV·V
    for g, d in SC_OVR.items():
        L = [p for p in plan if p[0] == g]
        with io.open(os.path.join(d, 'work', 'text', 'series_override.tsv'), 'w', encoding='utf-8') as f:
            f.write('번호\t새 번역\t이유\n')
            for p in L: f.write('%s\t%s\t%s\n' % (p[1], p[4], p[5]))
        print(g, 'series_override.tsv', len(L), '줄')
    # 엣지
    import unicodedata
    L = [p for p in plan if p[0] == 'SE']
    with io.open(os.path.join(SE_DIR, 'official_align.tsv'), 'w', encoding='utf-8') as f:
        f.write('# 시리즈 정식 표기(12-11) — soulcalibur-kr-patch tools/series_apply.py 가 만듦. 원문(NFKC)\t한글\n')
        seen = set()
        for p in L:
            k = unicodedata.normalize('NFKC', p[2]).strip()
            if k in seen: continue
            seen.add(k); f.write('%s\t%s\n' % (k, p[4]))
    print('SE official_align.tsv', len(seen), '줄')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    write = '--write' in sys.argv
    import build_all
    build_all.EXCLUDE = {'sc_24.tsv'}
    if write: regen(True)
    O = SO.official(); G = SO.ours(); D = SO.eum_dict(G); MAN = manual()
    # 1편 가타카나 중국식(한자음) 사전: 원문 가타카나 → 1편 번역(한자음꼴)
    C1 = {}
    for key, L in G.items():
        if key[0] != 'SC1': continue
        for jp, ko, _ in L:
            j = S.njp(jp); k = re.sub(r'^@\d(\\x[0-9A-Fa-f]{2})*', '', ko)
            if re.fullmatch(r'[ァ-ヺ]+', j) and not re.search(r'[ァィゥェォヴヮ]', j) and ' ' not in k and len(re.sub('[^가-힣]', '', k)) <= len(j) * 0.7:
                C1[j] = k
    # 목록 → 가장 잘 맞는 정식 목록(3편, 2편)
    def best_official(L):
        out = []
        for tag in ('sc3', 'sc2'):
            b = (0, None)
            for (t, leaf), OL in O.items():
                if t != tag: continue
                on = set(SO.norm_ko(o) for o in OL)
                hit = sum(1 for jp, ko, _ in L if SO.norm_ko(ko) in on or (KAN.search(jp) and SO.norm_ko(SO.eum(jp, D)) in on))
                if hit > b[0]: b = (hit, leaf)
            if b[0] >= 5: out.append(O[(tag, b[1])])
        return out
    # 1편 일본식 구획 표시
    sc1_jp_rows = set()
    os.chdir(ROOT)
    from build_all import load_rows
    after = None
    for r in load_rows():
        if r['group'] != '기술명': continue
        j = S.njp(r['orig']); m = re.search(r'(.+?)の連携', j)
        if m: after = m.group(1); continue
        if after in SC1_JP_AFTER: sc1_jp_rows.add(str(r['id']))
    plan = []
    import series_kanji_moves as KM
    sc4jp = {S.njp(jp) for k, L in G.items() if k[0] == 'SC4' for jp, _, _ in L}
    cnt = collections.Counter(k[1] for k, L in G.items() if k[0] == 'SC5' for jp, _, _ in L if S.njp(jp) in sc4jp)
    rd = collections.Counter(m[1].split('#')[0] for m in KM.moves('soulcalibur5-kr-patch', 'sc5'))
    mvfiles = {'SC5': {f for f, n in cnt.items() if n >= 20} | {f for f, n in rd.items() if n >= 5}}
    print('V 기술표 파일', len(mvfiles['SC5']))
    # IV·V 일본식 이름(읽기 줄 달린 한자 이름) 집합 + 자세 이름 → 조합(~)도 부분이 모두 여기 있으면 대상
    jpnames = {S.njp(m[2]) for pr, pre in (('soulcalibur4-kr-patch', 'sc4'), ('soulcalibur5-kr-patch', 'sc5')) for m in KM.moves(pr, pre)}
    jpnames |= {'霞', '居合', '宿', '風車', '歪車', '巨門', '文曲', '天枢', '玉衡', '玉衝', '祿存', '禄存', '破軍', '開陽', '輔星'}

    setsuka = {S.njp(jp) for k, L in G.items() if k == ('SC4', 'tectext/waza_22') for jp, _, _ in L}   # 세츠카 = 정식판도 뜻풀이 → 한자음 대상 아님

    def eligible(game, loc, j):
        if j in setsuka or any(p in setsuka for p in re.split(r'[～~]', j)): return False
        if game == 'SC1':
            parts = [re.sub(r'[(（][^)）]*[)）]', '', x).strip() for x in re.split(r'[～~]', j)]
            return (loc in sc1_jp_rows or all(p in jpnames for p in parts if p)) and not KATA2.search(j)
        if game in ('SC4', 'SC5'):
            parts = [re.sub(r'[(（][^)）]*[)）]', '', x).strip() for x in re.split(r'[～~]', j)]
            return all(p in jpnames for p in parts if p)
        return False
    for key, L in G.items():
        game = key[0]
        if game == 'SC5' and key[1] not in mvfiles['SC5']: continue
        OFF = best_official(L) if len(L) >= 15 else []
        offn = [(SO.norm_ko(o), o) for OL in OFF for o in OL]
        for jp, ko, loc in L:
            j = S.njp(jp); new = ko; why = []
            head = re.match(r'^(@\d(?:\\x[0-9A-Fa-f]{2})*)', ko); hd = head.group(1) if head else ''
            body = ko[len(hd):]
            jb = re.sub(r'[(（][^)）]*[)）]$', '', j)
            if j in MAN or jb in MAN:
                tl = re.search(r'([(（][^)）]*[)）])$', body) if jb != j else None
                body = MAN.get(j) or (MAN[jb] + (tl.group(1) if tl else '')); why.append('M')
            else:
                if eligible(game, loc, j) and KAN.search(j) and not re.search(r'[中時]$|構え|状態|入力', j):
                    e = SO.eum(jp, D)
                    if '?' not in e and e:
                        cand = None
                        ne = SO.norm_ko(e)
                        canon = lambda s: ''.join(SO.DUEUM.get(ch, ch) for ch in s)     # 두음법칙만 다른 것은 같은 것으로
                        for on, o in offn:
                            if on == ne or canon(on) == canon(ne): cand = o; break
                        if cand and SO.norm_ko(cand) != SO.norm_ko(body):
                            body = (cand if re.search(r'[(（]', j) else re.sub(r'\s*[(（][^)）]*[)）]$', '', cand)).replace(' ~', '~') + ((re.search(r'([(（][^)）]*[)）])$', body) or [''])[0] if not re.search(r'[(（]', cand) else ''); why.append('K정식')
                        elif not cand and not is_eum(jp, body):
                            # 뜻풀이 → 한자음(괄호 꼬리 유지)
                            tail = re.search(r'([(（][^)）]*[)）])$', body)
                            sep = '~' if '~' in body and ' ~ ' not in body else (' ~ ' if ' ~ ' in body else '~')
                            body = re.sub(r'\s*~\s*', sep, re.sub(r'[・·]', '・', e)) + (tail.group(1) if tail else ''); why.append('K한자음')
                if game in ('SC4', 'SC5') and j in C1 and C1[j] != body:
                    body = C1[j]; why.append('C')
            # T 자세·용어
            b0 = body
            if '霞' in j: body = re.sub(r'카스미|(?<![가-힣])하(?![가-힣])', '안개', body)
            if '居合' in j: body = re.sub(r'이아이 ?', '거합 ', body).replace('거합 자세', '거합 자세').replace('  ', ' ')
            if '背向け' in j:
                if re.search(r'[～~]背向け$', j): body = re.sub(r'(백턴|뒤돌아서)$', '블라인드 스탠스', body)
                else: body = re.sub(r'백턴|뒤돌아서', '등을 돌린 채', body)
            body = re.sub(r'(?<![가-힣])맥시(?!멈)', '막시', body); body = re.sub(r'에지 ?마스터', '엣지마스터', body)
            body = body.replace('8WAY RUN', '8-Way Run')
            if body != b0: why.append('T')
            # L 외래어
            if KATA2.search(j):
                b1 = loan(body)
                if b1 != body: body = b1; why.append('L')
            new = hd + body
            if game == 'SE' and j in SE_SKIP: new = ko          # 소울엣지 글자 판 칸 부족(볼도 115>114) — 하스피 «웬만하면 엣지까지»
            if new != ko: plan.append((game, loc, jp, ko, new, '+'.join(why)))
    # K' 1편 기술명 묶음 밖(UI-메뉴 등)에 든 일본식 기술명 — 원문이 IV·V 일본식 이름과 같으면 한자음(정식 목록에 같은 읽기 있으면 그 표기)
    allofn = [(SO.norm_ko(o), o) for OL in O.values() for o in OL]
    canon = lambda s: ''.join(SO.DUEUM.get(ch, ch) for ch in s)
    for r in load_rows():
        if r['group'] == '기술명': continue
        j = S.njp(r['orig']); base = re.sub(r'[(（][^)）]*[)）]', '', j)
        if base not in jpnames or base in setsuka or KATA2.search(j): continue
        if j in MAN: new = MAN[j]
        elif base in MAN:
            tl = re.search(r'([(（][^)）]*[)）])$', r['kr']); new = MAN[base] + (tl.group(1) if tl else '')
        else:
            e = SO.eum(r['orig'])
            if '?' in e or not e or is_eum(r['orig'], r['kr']): continue
            ne = SO.norm_ko(e); cand = next((o for on, o in allofn if on == ne or canon(on) == canon(ne)), None)
            tail = re.search(r'([(（][^)）]*[)）])$', r['kr'])
            new = ((re.sub(r'\s*[(（][^)）]*[)）]$', '', cand).replace(' ~', '~')) if cand else e) + (tail.group(1) if tail else '')
        if new != r['kr']: plan.append(('SC1', str(r['id']), r['orig'], r['kr'], new, "K'"))
    # N 이름(전체 글): IV·V 맥시→막시 · 에지마스터→엣지마스터 (뒤 조사 받침 같음)
    done = {(p[0], p[1]) for p in plan}
    for tag, proj, pre in (('SC4', 'soulcalibur4-kr-patch', 'sc4'), ('SC5', 'soulcalibur5-kr-patch', 'sc5')):
        for p in sorted(glob.glob(os.path.join(P, proj, 'work', 'text', 'fixed', pre + '_*.tsv'))):
            for l in io.open(p, encoding='utf-8').read().splitlines()[1:]:
                c = l.split('\t')
                if (tag, c[0]) in done: continue
                t = re.sub(r'(?<![가-힣])맥시(?!멈)', '막시', c[4]); t = re.sub(r'에지 ?마스터', '엣지마스터', t)
                if t != c[4]: plan.append((tag, c[0], c[3], c[4], t, 'N'))
    # W 무기 이름(12-11 하스피 «다른 시리즈 무기명도 정발대로»): 정식판 III(/3/521)·II 무기 목록. 원문에 그 이름이 있는 줄만.
    cur = {(p[0], p[1]): i for i, p in enumerate(plan)}
    def w_apply(tag, key, jp, ko):
        i = cur.get((tag, key)); t0 = plan[i][4] if i is not None else ko; t = t0
        for jre, bad, good in WPN:
            if jre.search(jp): t = bad.sub(lambda m: good + josa(good, m.group('j') or ''), t)
        if t != t0:
            if i is not None: plan[i] = plan[i][:4] + (t, plan[i][5] + '+W')
            else: cur[(tag, key)] = len(plan); plan.append((tag, key, jp, ko, t, 'W'))
    for r in load_rows():
        w_apply('SC1', str(r['id']), r['orig'], r['kr'])
    for tag, proj, pre in (('SC4', 'soulcalibur4-kr-patch', 'sc4'), ('SC5', 'soulcalibur5-kr-patch', 'sc5')):
        for p in sorted(glob.glob(os.path.join(P, proj, 'work', 'text', 'fixed', pre + '_*.tsv'))):
            for l in io.open(p, encoding='utf-8').read().splitlines()[1:]:
                c = l.split('\t')
                if len(c) >= 5: w_apply(tag, c[0], c[3], c[4])
    for key, L in G.items():
        if key[0] != 'SE': continue
        for jp, ko, pos in L:
            if (jp in SE_SKIP): continue
            w_apply('SE', pos, jp, ko)
    with io.open(os.path.join(ROOT, 'work', 'series', 'apply_plan.tsv'), 'w', encoding='utf-8') as f:
        f.write('편\t위치\t원문\t현재\t새\t규칙\n')
        for p in plan: f.write('\t'.join(p) + '\n')
    c = collections.Counter((p[0], p[5]) for p in plan)
    for k, v in sorted(c.items()): print(k, v)
    print('합계', len(plan))
    if write:
        write_out(plan)
        regen(False)


if __name__ == '__main__':
    main()
