# -*- coding: utf-8 -*-
r"""외래어 낱말 정식 표기 후보 (2026-12-11) — 우리 4편 기술명(원문 가타카나)의 한글 낱말마다
  정식판 낱말(3편 우선, 2편 보조) 중 자모 편집거리가 작은 것을 후보로 → work/series/loanword_cand.tsv
  (낱말 · 우리 쓰임 수 · 정식3 후보(쓰임) · 정식2 후보(쓰임) · 예)
  python tools/series_loanwords.py"""
import os, sys, io, re, collections, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import series_official as SO

CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'; JUNG = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'; JONG = ' ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'


def jamo(w):
    out = []
    for c in w:
        o = ord(c) - 0xAC00
        if 0 <= o < 11172:
            out += [CHO[o // 588], JUNG[o % 588 // 28]] + ([JONG[o % 28]] if o % 28 else [])
        else: out.append(c)
    return out


def ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def toks(s):
    return [t for t in re.split(r'[\s~～・·()（）\-,]+', s) if re.fullmatch('[가-힣]{2,}', t)]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    O = SO.official()
    V = {'sc3': collections.Counter(), 'sc2': collections.Counter()}
    for (tag, leaf), L in O.items():
        for o in L:
            for t in toks(o): V[tag][t] += 1
    G = SO.ours()
    use = collections.Counter(); ex = {}
    for key, L in G.items():
        for jp, ko, _ in L:
            if not re.search(r'[ァ-ヺ]{2,}', jp): continue        # 가타카나(외래어) 기술명만
            for t in toks(ko):
                use[t] += 1; ex.setdefault(t, '%s %s' % (key[0], ko))
    rows = []
    for t, n in use.most_common():
        if t in V['sc3'] or t in V['sc2']: continue          # 정식판에 그대로 있음
        jt = jamo(t); c = {}
        for tag in ('sc3', 'sc2'):
            best = []
            for v, k in V[tag].items():
                if abs(len(v) - len(t)) > 1: continue
                e = ed(jt, jamo(v))
                if e <= 2 and e <= len(jt) // 3: best.append((e, -k, v))
            best.sort(); c[tag] = ' '.join('%s(%d)' % (v, -k) for e, k, v in best[:3])
        if c['sc3'] or c['sc2']: rows.append((t, n, c['sc3'], c['sc2'], ex[t]))
    with io.open(os.path.join(ROOT, 'work', 'series', 'loanword_cand.tsv'), 'w', encoding='utf-8') as f:
        f.write('낱말\t쓰임\t정식3\t정식2\t예\n')
        for r in rows: f.write('%s\t%d\t%s\t%s\t%s\n' % r)
    print('후보 낱말', len(rows))
    for r in rows[:200]: print('%s(%d) → 3:%s | 2:%s' % r[:4])


if __name__ == '__main__':
    main()
