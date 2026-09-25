"""Soulcalibur 데이터 파일의 «olnk» 아카이브.

  u32 count | 'olnk' | u32 hdr_size | u32 total_size | u32 0
  count x (u32 offset, u32 size)   ← offset 은 hdr_size 를 기준(0)으로 하는 상대값
  ... 데이터

멤버는 연속(offset[i] + size[i] == offset[i+1])인지 검사한다.
"""
import sys, os, struct


def parse(path):
    d = open(path, "rb").read()
    cnt, magic, hdr, total = struct.unpack_from("<I4sII", d, 0)
    assert magic == b"olnk", (path, magic)
    ent = []
    for i in range(cnt):
        off, size = struct.unpack_from("<II", d, 0x10 + 8 * i)
        ent.append((off, size))
    return d, cnt, hdr, total, ent


def unpack(path, outdir):
    d, cnt, hdr, total, ent = parse(path)
    os.makedirs(outdir, exist_ok=True)
    ok = True
    for i, (off, size) in enumerate(ent):
        if i + 1 < cnt and off + size != ent[i + 1][0]:
            ok = False
        open(os.path.join(outdir, "%03d.bin" % i), "wb").write(d[hdr + off:hdr + off + size])
    return cnt, hdr, total, len(d), ok, ent


if __name__ == "__main__":
    for p in sys.argv[1:]:
        base = os.path.splitext(os.path.basename(p))[0].lower()
        outdir = os.path.join("work", "unpack", base)
        cnt, hdr, total, fsz, ok, ent = unpack(p, outdir)
        print("%-14s 멤버 %4d  hdr %5X  total %8X  파일 %8X  연속 %s" % (
            os.path.basename(p), cnt, hdr, total, fsz, "OK" if ok else "불일치"))
        print("   끝 검사: hdr+total = %X" % (hdr + total))
