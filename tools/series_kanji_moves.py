# -*- coding: utf-8 -*-
r"""IV·V 한자 기술 이름 모집단 = «바로 다음 줄이 히라가나 읽기»인 한자 든 줄 (2026-12-11)
  python tools/series_kanji_moves.py → work/review/kanji_moves_sc45.tsv (편·번호·위치·원문·읽기·현재 번역·1편 뜻풀이)"""
import os, re, io, sys, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); P = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
import series_cross as S

HIRA = re.compile(r'^[ぁ-ゟ・ー\s]+$')
KAN = re.compile(r'[一-鿿々]')


def rows(proj, pre):
    R = []
    for p in sorted(glob.glob(os.path.join(P, proj, 'work', 'text', 'fixed', pre + '_*.tsv'))):
        R += [l.split('\t') for l in io.open(p, encoding='utf-8').read().splitlines()[1:]]
    R.sort(key=lambda r: (r[1].split('#')[0], int(r[1].split('#')[1]) if '#' in r[1] else 0))
    return R


def moves(proj, pre):
    R = rows(proj, pre); out = []
    for a, b in zip(R, R[1:]):
        fa, fb = a[1].split('#')[0], b[1].split('#')[0]
        if fa == fb and KAN.search(a[3]) and HIRA.match(b[3].strip()) and '$' not in a[3]:
            out.append((a[0], a[1], a[3], b[3], a[4]))
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    G = S.load()
    sc1 = {}
    for i, jp, ko, g in G['SC1']:
        if g == '기술명': sc1.setdefault(S.njp(jp), re.sub(r'^@\d(\\x[0-9A-Fa-f]{2})*', '', ko))
    os.makedirs(os.path.join(ROOT, 'work', 'review'), exist_ok=True)
    with io.open(os.path.join(ROOT, 'work', 'review', 'kanji_moves_sc45.tsv'), 'w', encoding='utf-8') as f:
        f.write('편\t번호\t위치\t원문\t읽기\t현재\t1편\n')
        for tag, proj, pre in (('SC4', 'soulcalibur4-kr-patch', 'sc4'), ('SC5', 'soulcalibur5-kr-patch', 'sc5')):
            M = moves(proj, pre); uniq = {S.njp(m[2]) for m in M}
            print(tag, '한자 기술 이름 줄', len(M), '· 고유 원문', len(uniq), '· 1편과 같은 원문', sum(1 for u in uniq if u in sc1))
            for m in M:
                f.write('\t'.join([tag, m[0], m[1], m[2], m[3], m[4], sc1.get(S.njp(m[2]), '')]) + '\n')
    # 두 편 합친 고유 원문 중 1편에 없는 것
    L = [l.split('\t') for l in io.open(os.path.join(ROOT, 'work', 'review', 'kanji_moves_sc45.tsv'), encoding='utf-8').read().splitlines()[1:]]
    new = {S.njp(x[3]) for x in L if not x[6]}
    print('IV·V 합쳐 1편에 없는 고유 원문(새로 뜻풀이할 것)', len(new))


if __name__ == '__main__':
    main()
