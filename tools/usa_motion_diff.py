# -*- coding: utf-8 -*-
r"""북미/일본 HUMAN.DAT 동작 자료 차이 검사 (2026-12-10) — 자막 명령 0xCA 이식용
  멤버 머리 8구획(u32 @+8)을 sclz 로 풀어, 북미 구획에서 4정렬 «xx CA nn 00»(nn 1~20) 기록을 빼면
  일본 구획과 길이가 같은지 · 남는 다른 4바이트 수(기록 개수·색인 밀림) 를 본다.
  다시 압축(sclz.compress) 한 북미 구획들로 멤버를 짰을 때 크기가 일본 멤버 이하인지도 본다.
  python tools/usa_motion_diff.py → work/usa/motion_diff.txt"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import sclz

J = open(os.path.join(ROOT, 'work', 'orig', 'HUMAN.DAT'), 'rb').read()
U = open(os.path.join(ROOT, 'work', 'usa', 'orig', 'HUMAN.DAT'), 'rb').read()
N = struct.unpack_from('<I', J, 0)[0]; HJ = struct.unpack_from('<I', J, 8)[0]


def member(d, k):
    o, s = struct.unpack_from('<II', d, 0x10 + 8 * k)
    return d[HJ + o:HJ + o + s]


def secs(m):
    offs = list(struct.unpack_from('<8I', m, 8)); out = []
    for i, o in enumerate(offs):
        if o >= len(m) or (i and o == offs[i - 1]): out.append((i, o, None)); continue
        try: out.append((i, o, sclz.decompress(m, o)[0]))
        except Exception: out.append((i, o, None))
    return out


def strip_ca(d):
    r = [d[i:i + 4] for i in range(0, len(d), 4)]
    keep = [x for x in r if not (len(x) == 4 and x[1] == 0xCA and x[3] == 0 and 1 <= x[2] <= 20)]
    return b''.join(keep), len(r) - len(keep)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rep = []
    for k in range(N):
        a, b = member(J, k), member(U, k)
        if a == b: continue
        rep.append('== 멤버 %d  일본 %d / 북미 %d B' % (k, len(a), len(b)))
        sa, sb = secs(a), secs(b)
        recomp = 0
        for (i, oa, da), (_, ob, db) in zip(sa, sb):
            if da is None or db is None:
                rep.append('  구획 %d 풀기 안 됨/없음 (일본 %s 북미 %s)' % (i, da is None, db is None)); continue
            recomp += len(sclz.compress(db))
            if da == db: continue
            s, nca = strip_ca(db)
            nd = sum(1 for x in range(0, min(len(s), len(da)), 4) if s[x:x + 4] != da[x:x + 4]) if len(s) == len(da) else -1
            rep.append('  구획 %d  풀림 %d/%d  CA %d  CA뺀 길이같음 %s  남는 다른 4B %d' % (i, len(da), len(db), nca, len(s) == len(da), nd))
        rep.append('  다시 압축 합 %d B (일본 멤버 %d)' % (recomp, len(a)))
        print(rep[-1], flush=True)
    open(os.path.join(ROOT, 'work', 'usa', 'motion_diff.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    print('\n'.join(rep))


if __name__ == '__main__':
    main()
