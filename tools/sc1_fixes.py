# -*- coding: utf-8 -*-
r"""1편 점검(tools/qa.py) 뒤 하스피 결정 반영 (2026-12-11)
  · 갤러리 캡션 제목줄 「」 되살림(원문 첫 줄이 「…」 인데 번역이 뺀 것)
  · 뮤지엄 해설: 원문 「」『』 자리에 번역이 ' " “ ” ‘ ’ 로 쓴 것 → 원문 괄호로(줄마다 개수 같을 때만)
  · 같은 원문 다른 번역 통일: 1라운드 제한시간 · 스테이지 선택 · 조금 어려운 · 꽤 어려운 · 눈차쿠는 원문대로(Ｗ→W, ダブル→더블)
  · 3680 키리쿠→키릭 · 9251 진언 캡션 「」
  fixes(rows) → {id: 새 kr}"""
import re

BRK = '「」『』'
QUO = '\'"“”‘’'


def caption_title(o, k):
    # 첫 줄: (\xF0)?「…」
    mo = re.match(r'^((?:\\x[0-9A-Fa-f]{2})*)「(.*?)」(\\r\\n|\\n)', o)
    if not mo: return k
    mk = re.match(r'^((?:\\x[0-9A-Fa-f]{2})*)(.*?)(\\r\\n|\\n)', k)
    if not mk or mk.group(2).startswith('「'): return k
    return mk.group(1) + '「' + mk.group(2).strip() + '」' + mk.group(3) + k[mk.end():]


def museum_quotes(o, k):
    ob = [c for c in o if c in BRK]
    kq = [c for c in k if c in QUO]
    if not ob or len(ob) != len(kq): return k
    it = iter(ob)
    return ''.join(next(it) if c in QUO else c for c in k)


UNIFY = [('1라운드의 제한시간', '1라운드 제한시간'), ('스테이지 셀렉트', '스테이지 선택'), ('스테이지셀렉트', '스테이지 선택'),
         ('약간 어려운', '조금 어려운'), ('상당히 어려운', '꽤 어려운')]


def fixes(rows):
    out = {}
    for r in rows:
        i, g, o, k = r['id'], r['group'], r['orig'], r['kr']
        t = k
        if g == '갤러리-캡션' and i != 9251:
            from fill_tsv import nbytes
            t2 = caption_title(o, t)
            if nbytes(t2) <= r['bud']: t = t2          # KGALLERY 는 재배치가 없어 캡션별 예산 안에서만(12-11 빌드: 56개 넘침 → 「」 없이 둠)
        if g == '뮤지엄-해설': t = museum_quotes(o, t)
        if re.search(r'制限時間|ステージセレクト|ステージを選択|難しい難易度', o):
            for a, b in UNIFY: t = t.replace(a, b)
        if 'ヌンチャク' in o and re.search(r'マキシ', o):
            if 'Ｗヌンチャク' in o: t = re.sub(r'\((?:더블|듀얼|W) ?눈차쿠\)', '(W눈차쿠)', t)
            if 'ダブルヌンチャク' in o: t = re.sub(r'\((?:더블|듀얼|W) ?눈차쿠\)', '(더블 눈차쿠)', t)
        if i == 3680: t = t.replace('키리쿠', '키릭')
        if i == 9251 and '「' not in t:
            t = re.sub(r'^(\\xF0)(\\xEA\\xA5)\((.*?)\)', r'\1「\2(\3)」', t)
        if t != k: out[i] = t
    return out
