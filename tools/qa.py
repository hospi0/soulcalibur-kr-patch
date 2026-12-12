# -*- coding: utf-8 -*-
r"""소울칼리버(DC) 번역 전수 점검(전프로젝트 기본 번역 규칙, 2026-12-11)
  대상 = build_all.load_rows()(my files + work/tr_extra 덮어쓰기) + 승리·등장 자막(subs_jp.rows())
  검사: 형식·토큰·인물 이름·같은 원문 다른 번역·남은 원문·한자 병기·부호 뒤 공백·이름 뒤 조사·줄머리 조사
  결과 → work/review/qa_*.tsv + 요약.   폭(줄넘침)은 validate_tsv·check_museum_width·check_align 이 본다.
  python tools/qa.py"""
import os, re, sys, io, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
os.chdir(ROOT)
from build_all import load_rows
import subs_jp

PUNCT = ',.!?:;)]}\'"~、。，．！？：；）］｝」』】〉》”’…‥・·～〜♪♥'
_R = re.compile('([' + re.escape(PUNCT) + '])[ 　](?![ 　])')
_SPLIT = re.compile(r'(\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\)')


def squeeze(t):
    return ''.join(p if _SPLIT.fullmatch(p) else _R.sub(r'\1', p) for p in _SPLIT.split(t))


# 인물·고유명사: 원문 → 바른 표기, 틀린 변형
NAMES = [
    (r'ミツルギ|御剣', '미츠루기', r'미쓰루기|미츠르기|미쯔루기'),
    (r'ソフィーティア', '소피티아', r'소피티어|소피테아|소피디아'),
    (r'タキ(?!シ)', '타키', r'다키'),
    (r'ヴォルド', '볼도', r'볼드(?!러)|보르도|볼트'),
    (r'マキシ(?!マ)', '막시', r'맥시(?!멈)'),
    (r'ナイトメア', '나이트메어', r'나잇메어|나이트매어'),
    (r'アイヴィー', '아이비', r'아이비이'),
    (r'キリク(?!ー)', '키릭', r'키리크(?!\))|키리쿠'),
    (r'シャンファ', '샹화', r'샹파|샹하|샹호아'),
    (r'ソン・?ミナ|ミナ', '미나', r'손미나|손 미나|송미나'),
    (r'ジークフリート', '지크프리트', r'지그프리드|지크프리드|지그프리트|지크 프리트'),
    (r'アスタロス', '아스타로스', r'아스타로트|아스터로스'),
    (r'リザードマン', '리저드맨', r'리자드맨|리저드 맨|리자드 맨'),
    (r'吉光|ヨシミツ', '요시미츠', r'요시미쓰|요시미쯔|요시밋츠'),
    (r'エッジマスター', '엣지마스터', r'엣지 마스터|에지마스터|에지 마스터'),
    (r'インフェルノ', '인페르노', r'인펠르노|인퍼노'),
    (r'セルバンテス', '세르반테스', r'세르반테즈|세르반테쓰|셀반테스'),
    (r'ファン(?!ク|タ|ブ)|ホァン', '황', r'(?<![가-힣])환(?![가-힣])'),
    (r'ロック', '록', r'(?<![가-힣])락(?=[ 은는이가을를의과와도에]|$)'),
    (r'ソウルエッジ', '소울 엣지', r'소울에지|소울 에지|소울엣지'),
    (r'ソウルキャリバー', '소울칼리버', r'소울 칼리버|소울캘리버|소울 캘리버'),
]
JOSA_NAMES = ['미츠루기', '소피티아', '타키', '볼도', '막시', '나이트메어', '아이비', '키릭', '샹화', '성미나', '록', '지크프리트',
              '아스타로스', '리저드맨', '요시미츠', '엣지마스터', '인페르노', '세르반테스', '황', '소울 엣지', '소울칼리버']


def jong(ch):
    o = ord(ch) - 0xAC00
    return -1 if not 0 <= o < 11172 else o % 28


def josa_bad(word, p):
    j = jong(word[-1])
    if j < 0: return False
    has = j != 0
    want = {'은': has, '는': not has, '이': has, '가': not has, '을': has, '를': not has, '과': has, '와': not has,
            '이라': has, '라': not has, '이나': has, '나': not has, '으로': has and j != 8, '로': (not has) or j == 8}
    return p in want and not want[p]


HANJA_PAREN = re.compile(r'[（(][一-鿿々]+[）)]')
KANA = re.compile(r'[ぁ-ゖァ-ヺー]')
KANJI = re.compile(r'[一-鿿々]')
ESC_TOK = re.compile(r'\\x(?:0[0-9A-Fa-f]|1[0-9A-Fa-f]|F[0-9A-Fa-f])|\\x08.|%[-0-9]*[dsxXc]')
BRK = re.compile(r'\\r\\n|\\n')
LINEHEAD_JOSA = re.compile(r'^(?:은|는|이|가|을|를|의|에|에서|로|으로|와|과|도|만|다|요|게|고|며|면|니)(?=[ .,!?…。、]|$)')


def plain(t):
    return re.sub(r'\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|[ 　]', '', t)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = load_rows()
    for tb, ch, v, t in subs_jp.rows():
        rows.append(dict(id='자막%d-%d-%d' % (tb, ch, v), group='승리자막', orig='', kr=t))
    out = collections.defaultdict(list)
    for r in rows:
        o, k, g, i = r['orig'], r['kr'], r['group'], r['id']
        if not k.strip():
            out['형식'].append((i, g, '빈 번역', o, k)); continue
        if g != '승리자막':
            a = ESC_TOK.findall(o); b = ESC_TOK.findall(k)
            if collections.Counter(a) != collections.Counter(b):
                out['토큰'].append((i, g, '제어·서식 %s → %s' % (a, b), o, k))
            for x, y in ('「」', '『』'):
                if o.count(x) != k.count(x) or o.count(y) != k.count(y):
                    if o.count(x) + o.count(y):
                        out['토큰'].append((i, g, '%s%s 개수 %d/%d → %d/%d' % (x, y, o.count(x), o.count(y), k.count(x), k.count(y)), o, k)); break
        # 남은 원문·한자 병기
        if HANJA_PAREN.search(k):
            out['한자병기'].append((i, g, ' '.join(HANJA_PAREN.findall(k)), o, k))
        kk = re.sub(r'\\x[0-9A-Fa-f]{2}', '', k)
        if KANA.search(kk) or KANJI.search(HANJA_PAREN.sub('', kk)):
            out['남은원문'].append((i, g, ''.join(sorted(set(KANA.findall(kk) + KANJI.findall(kk)))), o, k))
        # 부호 뒤 공백
        s = squeeze(k)
        if s != k:
            out['부호공백'].append((i, g, '%d곳' % (len(k) - len(s)), o, k))
        # 이름
        for jp, good, badv in NAMES:
            if re.search(badv, k):
                out['이름'].append((i, g, '틀린 표기 %s → %s' % (re.search(badv, k).group(0), good), o, k))
            elif o and re.search(jp, o) and good not in k and good.replace(' ', '') not in k.replace(' ', ''):
                out['이름_없음'].append((i, g, '원문 %s 인데 «%s» 없음' % (re.search(jp, o).group(0), good), o, k))
        # 이름 뒤 조사
        for nm in JOSA_NAMES:
            for m in re.finditer(re.escape(nm) + r'(으로|이라|이나|은|는|이|가|을|를|과|와|라|나|로)(?![가-힣])', k):
                if josa_bad(nm, m.group(1)):
                    out['조사'].append((i, g, nm + m.group(1), o, k))
        # 줄머리 조사
        for seg in BRK.split(k)[1:]:
            seg2 = re.sub(r'^(\\x[0-9A-Fa-f]{2})+', '', seg).lstrip('　 ')
            if LINEHEAD_JOSA.match(seg2):
                out['줄바꿈'].append((i, g, '줄머리 «%s»' % seg2[:6], o, k))
    # 같은 원문 다른 번역(묶음 무관, 짧은 항목 위주)
    by = collections.defaultdict(set); ids = collections.defaultdict(list)
    for r in rows:
        if r['orig'] and r['kr'].strip():
            by[plain(r['orig'])].add(plain(r['kr'])); ids[plain(r['orig'])].append(str(r['id']))
    for o, ks in by.items():
        if len(ks) > 1 and o:
            out['같은원문'].append((','.join(ids[o][:8]), '', ' | '.join(sorted(ks)), o, ''))
    os.makedirs('work/review', exist_ok=True)
    for k_, L in sorted(out.items()):
        with io.open('work/review/qa_%s.tsv' % k_, 'w', encoding='utf-8') as f:
            f.write('id\tgroup\t사유\torig\tkr\n')
            for x in L: f.write('\t'.join(str(y) for y in x) + '\n')
    print('전체 %d행(자막 %d 포함)' % (len(rows), sum(1 for r in rows if r['group'] == '승리자막')))
    for k_ in ['형식', '토큰', '이름', '이름_없음', '조사', '같은원문', '남은원문', '한자병기', '부호공백', '줄바꿈']:
        print('  %-8s %5d' % (k_, len(out.get(k_, []))))
    print('→ work/review/qa_*.tsv')


if __name__ == '__main__':
    main()
