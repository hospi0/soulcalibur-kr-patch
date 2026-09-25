# -*- coding: utf-8 -*-
"""한글 자막 그래픽을 KENDING.DAT 에 되넣는다.

  work/kending_kr/<멤버>.png (640×384 회색조 16단계) → 4bpp 트위들 → 제자리 교체
  크기가 한 바이트도 안 바뀌므로 olnk 표·멤버 오프셋은 손대지 않는다.

  build     work/build/KENDING.DAT 생성 + 되읽기 검증
"""
import os, struct, glob
from PIL import Image
import kending

SRC = os.path.join('work', 'orig', 'KENDING.DAT')
OUT = os.path.join('work', 'build', 'KENDING.DAT')
KRD = os.path.join('work', 'kending_kr')


def members(data):
    cnt, magic, hdr, total = struct.unpack_from('<I4sII', data, 0)
    assert magic == b'olnk'
    out = []
    for i in range(cnt):
        off, size = struct.unpack_from('<II', data, 0x10 + 8 * i)
        out.append((i, hdr + off, size))
    return out


def main():
    d = bytearray(open(SRC, 'rb').read())
    n = 0
    for idx, base, size in members(bytes(d)):
        if size < 0x80:
            continue
        mem = bytes(d[base:base + size])
        so = kending.sub_offset(mem)
        if so is None:
            continue
        png = os.path.join(KRD, '%03d.png' % idx)
        if not os.path.exists(png):
            print('  ! 멤버 %03d 한글 PNG 없음 — 원문 유지' % idx)
            continue
        im = Image.open(png).convert('L')
        assert im.size == (kending.W, kending.H), (png, im.size)
        body = kending.encode(im)
        assert len(body) == kending.NTILE * kending.TSIZE
        d[base + so + 8: base + so + 8 + len(body)] = body
        n += 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(bytes(d))
    print('KENDING.DAT %d B / 자막 교체 %d멤버 → %s' % (len(d), n, OUT))

    # 되읽기 검증 — 다시 펴서 PNG 와 같은지
    nd = open(OUT, 'rb').read()
    ok = bad = 0
    for idx, base, size in members(nd):
        if size < 0x80:
            continue
        mem = nd[base:base + size]
        so = kending.sub_offset(mem)
        png = os.path.join(KRD, '%03d.png' % idx)
        if so is None or not os.path.exists(png):
            continue
        got = kending.decode(mem, so)
        want = Image.open(png).convert('L').point(lambda v: int(v * 15 / 255 + 0.5) * 17)
        if list(got.getdata()) == list(want.getdata()):
            ok += 1
        else:
            bad += 1
            print('  X 멤버 %03d 되읽기 불일치' % idx)
    print('되읽기 검증  일치 %d / 불일치 %d' % (ok, bad))
    # 크기·나머지 바이트 무변경 확인
    o = open(SRC, 'rb').read()
    assert len(o) == len(nd)
    diff = sum(1 for a, b in zip(o, nd) if a != b)
    print('원본 대비 바뀐 바이트 %d (%.2f%%)' % (diff, diff / len(o) * 100))


if __name__ == '__main__':
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
