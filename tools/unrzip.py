"""RetroArch RZIP 세이브스테이트 해제.

  '#RZIPv' u8 ver '#' | u32 chunk_size | u64 total_size | { u32 clen, zlib }*
clen == 0 이면 그 청크는 비압축(chunk_size 만큼 그대로)일 수 있으므로 두 경우를 모두 처리한다.
"""
import sys, struct, zlib

src, dst = sys.argv[1], sys.argv[2]
d = open(src, "rb").read()
assert d[:6] == b"#RZIPv", d[:8]
chunk = struct.unpack_from("<I", d, 8)[0]
total = struct.unpack_from("<Q", d, 12)[0]
print("청크 %d B, 전체 %d B" % (chunk, total))
out = bytearray()
p = 20
while p + 4 <= len(d) and len(out) < total:
    clen = struct.unpack_from("<I", d, p)[0]
    p += 4
    if clen == 0:
        n = min(chunk, total - len(out))
        out += d[p:p + n]
        p += n
    else:
        out += zlib.decompress(d[p:p + clen])
        p += clen
open(dst, "wb").write(out)
print("%s -> %s  %d B (기대 %d)" % (src, dst, len(out), total))
