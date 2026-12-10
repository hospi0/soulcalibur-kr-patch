# -*- coding: utf-8 -*-
r"""HUMAN.DAT — 캐릭터 동작 멤버를 북미판(자막 명령 0xCA 포함) 압축 그대로 옮김 (2026-12-11)
  일본판 olnk(머리 0x6A0, 멤버 연속)에서 멤버 k ∈ CHARS 를 북미판 멤버 바이트로 바꾸고 오프셋·자료 합을 다시 씀.
  ★섹터 수는 그대로여야 함(마지막 섹터 여유 안) — 아니면 중단.
  python tools/human_usa.py → work/build/HUMAN.DAT"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CHARS = list(range(4, 200, 10))          # 캐릭터 동작 멤버(같은 것은 그대로 같음)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    J = open(os.path.join(ROOT, 'work', 'orig', 'HUMAN.DAT'), 'rb').read()
    U = open(os.path.join(ROOT, 'work', 'usa', 'orig', 'HUMAN.DAT'), 'rb').read()
    n = struct.unpack_from('<I', J, 0)[0]; hdr = struct.unpack_from('<I', J, 8)[0]
    assert J[4:8] == b'olnk' and struct.unpack_from('<I', U, 8)[0] == hdr and struct.unpack_from('<I', U, 0)[0] == n
    mj = [struct.unpack_from('<II', J, 0x10 + 8 * k) for k in range(n)]
    mu = [struct.unpack_from('<II', U, 0x10 + 8 * k) for k in range(n)]
    out = bytearray(J[:hdr]); off = 0; changed = []
    for k in range(n):
        if k in CHARS:
            blob = U[hdr + mu[k][0]:hdr + mu[k][0] + mu[k][1]]
            if blob != J[hdr + mj[k][0]:hdr + mj[k][0] + mj[k][1]]: changed.append((k, mj[k][1], len(blob)))
        else:
            blob = J[hdr + mj[k][0]:hdr + mj[k][0] + mj[k][1]]
        assert off == len(out) - hdr
        struct.pack_into('<II', out, 0x10 + 8 * k, off, len(blob))
        out += blob; off += len(blob)
    struct.pack_into('<I', out, 12, off)
    secs = lambda x: (x + 2047) // 2048
    assert secs(len(out)) == secs(len(J)), ('섹터 수가 늘었다', len(out), len(J))
    os.makedirs(os.path.join(ROOT, 'work', 'build'), exist_ok=True)
    open(os.path.join(ROOT, 'work', 'build', 'HUMAN.DAT'), 'wb').write(out)
    # 되읽기: 바꾼 멤버 = 북미, 나머지 = 일본
    for k in range(n):
        o, s = struct.unpack_from('<II', out, 0x10 + 8 * k)
        src = (U, mu[k]) if k in CHARS else (J, mj[k])
        assert out[hdr + o:hdr + o + s] == src[0][hdr + src[1][0]:hdr + src[1][0] + src[1][1]], k
    print('HUMAN.DAT %d → %d B (섹터 %d 그대로) · 바꾼 멤버 %d개 %s' % (len(J), len(out), secs(len(J)), len(changed), [c[0] for c in changed]))


if __name__ == '__main__':
    main()
