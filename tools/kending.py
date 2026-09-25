# -*- coding: utf-8 -*-
"""KENDING.DAT — 엔딩 자막 «그래픽» 판독/재생성.

구조 (실측·확정)
  olnk 33멤버 (hdr 0x120)
  멤버 0        엔딩·스태프롤 스크립트(영문)
  멤버 1~20     캐릭터별 엔딩
      +0x0C u32 오프셋[] → PVRT 640×320 YUV422 (일러스트 2~3장)
                        → 마지막 청크 = 자막 그래픽
  자막 청크
      u32 count = 60 | u32 size = 122,888
      60 × 2,048 B = 64×64 «4bpp» 트위들 타일
      가로 10타일 × 세로 6타일  →  640 × 384, 알파 16단계
      12줄 × 줄높이 32px, 글자 전진폭 39.5px (한 줄 15칸)
      화면에 «1:1» 로 그린다(일러스트도 640폭 원본 그대로다).

★★★2026-09-01 정정 — 예전엔 «1bpp 128×128 타일 = 1280×768» 로 읽었다.
   그래도 글자가 읽히는 이유는 모튼 순서가 배율에 대해 자기유사라서,
   1bpp 2×2 블록이 4bpp 픽셀 «하나»에 정확히 대응하기 때문이다.
   즉 모양은 맞고 «밝기»가 4비트 숫자로 뒤바뀌어 획이 어긋나 보였다.
   지문 = 글자 획 주위 픽셀이 제각각 밝기로 자글거리고 세로획에 구멍이 뚫림.
   원본을 4bpp 로 펴면 «안티앨리어싱된 매끈한 글자»가 나온다 — 그게 증거다.

  dump   [멤버]        자막을 PNG 로 편다 (work/kending_png/)
  verify               전 멤버 «펴기→되접기 = 원본 바이트 동일» 왕복 검증
"""
import glob, os, struct, sys, argparse
from PIL import Image

TILE = 64
TW, TH = 10, 6                 # 타일 격자
W, H = TILE * TW, TILE * TH    # 640 x 384
NTILE = TW * TH                # 60
TSIZE = TILE * TILE // 2       # 2048  (4bpp)
LEVELS = 16
UNPACK = os.path.join('work', 'unpack', 'kending')

_MORTON = None


def morton_table():
    """타일 안 (x, y) → 니블 인덱스. y 가 짝수 비트, x 가 홀수 비트."""
    global _MORTON
    if _MORTON is None:
        t = [[0] * TILE for _ in range(TILE)]
        for y in range(TILE):
            for x in range(TILE):
                v = 0
                for i in range(6):
                    v |= ((y >> i) & 1) << (2 * i)
                    v |= ((x >> i) & 1) << (2 * i + 1)
                t[y][x] = v
        _MORTON = t
    return _MORTON


def sub_offset(d):
    """멤버 안 자막 청크의 오프셋 (마지막 유효 오프셋)."""
    offs = [struct.unpack_from('<I', d, 0x0C + 4 * i)[0] for i in range(8)]
    offs = [o for o in offs if o and o + 8 <= len(d)]
    if not offs:
        return None
    o = offs[-1]
    cnt, sz = struct.unpack_from('<II', d, o)
    if cnt != NTILE or sz != NTILE * TSIZE + 8:
        return None
    return o


def decode(d, off):
    """자막 청크 → 640x384 회색조 PIL 이미지(L, 0~255의 16단계)."""
    m = morton_table()
    base = off + 8
    im = Image.new('L', (W, H))
    px = im.load()
    for t in range(NTILE):
        tb = base + t * TSIZE
        ox, oy = (t % TW) * TILE, (t // TW) * TILE
        for y in range(TILE):
            row = m[y]
            for x in range(TILE):
                idx = row[x]
                b = d[tb + (idx >> 1)]
                v = (b & 15) if (idx & 1) == 0 else (b >> 4)
                px[ox + x, oy + y] = v * 17
    return im


def encode(im):
    """640x384 회색조 → 자막 청크 본문 122,880 B (4bpp 트위들)."""
    m = morton_table()
    px = im.convert('L').load()
    out = bytearray(NTILE * TSIZE)
    for t in range(NTILE):
        tb = t * TSIZE
        ox, oy = (t % TW) * TILE, (t // TW) * TILE
        for y in range(TILE):
            row = m[y]
            for x in range(TILE):
                v = int(px[ox + x, oy + y] * 15 / 255 + 0.5)
                if v <= 0:
                    continue
                idx = row[x]
                if (idx & 1) == 0:
                    out[tb + (idx >> 1)] |= v
                else:
                    out[tb + (idx >> 1)] |= v << 4
    return bytes(out)


def members():
    out = []
    for p in sorted(glob.glob(os.path.join(UNPACK, '*.bin'))):
        d = open(p, 'rb').read()
        if len(d) < 0x80:
            continue
        o = sub_offset(d)
        if o is not None:
            out.append((p, d, o))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['dump', 'verify'])
    ap.add_argument('arg', nargs='?')
    a = ap.parse_args()
    ms = members()
    if a.cmd == 'verify':
        ok = bad = 0
        for p, d, o in ms:
            im = decode(d, o)
            enc = encode(im)
            if enc == d[o + 8:o + 8 + NTILE * TSIZE]:
                ok += 1
            else:
                bad += 1
                diff = sum(1 for x, y in zip(enc, d[o + 8:]) if x != y)
                print('  X %s  다른 바이트 %d' % (os.path.basename(p), diff))
        print('왕복 검증  일치 %d / 불일치 %d  (멤버 %d)' % (ok, bad, len(ms)))
        return
    outdir = os.path.join('work', 'kending_png')
    os.makedirs(outdir, exist_ok=True)
    for p, d, o in ms:
        if a.arg and a.arg not in p:
            continue
        im = decode(d, o)
        q = os.path.join(outdir, os.path.basename(p).replace('.bin', '.png'))
        im.save(q)
        print(q)


if __name__ == '__main__':
    main()
