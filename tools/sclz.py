"""Soulcalibur LZSS — 1ST_READ.BIN `0x8C04150C` 루틴을 그대로 옮긴 것.

제어 바이트 c 를 읽는다.
  c == 0x00 : 스트림 끝
  c == 0xFF : 리터럴 7개 (원본의 언롤 경로. 아래 일반 경로와 결과가 같다)
  그 외      : c 가 1 이 될 때까지 최하위 비트를 flag 로 꺼내 쓰고 c >>= 1
               (즉 «센티널 1 비트 + flag 최대 7개»)
    flag 1 : 리터럴 1바이트
    flag 0 : 2바이트 빅엔디언 토큰 v
             len  = (v >> 11)  ; 0 이면 32
             dist = (v & 0x7FF); 0 이면 2048
             dst 의 dist 뒤에서 len 바이트를 «한 바이트씩» 복사(겹침 허용)
"""


def decompress(src, pos=0, limit=None):
    out = bytearray()
    n = len(src)
    while pos < n:
        c = src[pos]; pos += 1
        if c == 0:
            break
        if c == 0xFF:
            out += src[pos:pos + 7]; pos += 7
            continue
        while c != 1:
            flag = c & 1
            c >>= 1
            if flag:
                out.append(src[pos]); pos += 1
            else:
                v = (src[pos] << 8) | src[pos + 1]; pos += 2
                ln = v >> 11
                if ln == 0:
                    ln = 32
                dist = v & 0x7FF
                if dist == 0:
                    dist = 2048
                s = len(out) - dist
                for i in range(ln):
                    out.append(out[s + i])
            if limit and len(out) >= limit:
                return bytes(out), pos
    return bytes(out), pos


def compress(data, max_dist=2048, max_len=32):
    """디코더가 받아들이는 최소 형태의 인코더. 탐색은 해시 체인."""
    out = bytearray()
    n = len(data)
    i = 0
    heads = {}
    chain = [-1] * n
    tokens = []          # (is_literal, value)
    while i < n:
        best_len, best_dist = 0, 0
        if i + 2 < n:
            key = data[i:i + 3]
            j = heads.get(key, -1)
            lo = i - max_dist
            while j >= 0 and j > lo:
                ln = 0
                while ln < max_len and i + ln < n and data[j + ln] == data[i + ln]:
                    ln += 1
                if ln > best_len:
                    best_len, best_dist = ln, i - j
                    if ln == max_len:
                        break
                j = chain[j]
        if best_len >= 3:
            tokens.append((False, best_len, best_dist))
            adv = best_len
        else:
            tokens.append((True, data[i], 0))
            adv = 1
        for k in range(i, min(i + adv, n - 2)):
            key = data[k:k + 3]
            chain[k] = heads.get(key, -1)
            heads[key] = k
        i += adv

    # 제어 바이트 단위로 직렬화 (flag 7개씩)
    k = 0
    while k < len(tokens):
        grp = tokens[k:k + 7]
        c = 0
        for b, t in enumerate(grp):
            if t[0]:
                c |= 1 << b
        c |= 1 << len(grp)          # 센티널
        out.append(c)
        for t in grp:
            if t[0]:
                out.append(t[1])
            else:
                ln = 0 if t[1] == 32 else t[1]
                dist = 0 if t[2] == 2048 else t[2]
                v = (ln << 11) | dist
                out.append(v >> 8); out.append(v & 0xFF)
        k += 7
    out.append(0)
    return bytes(out)


if __name__ == "__main__":
    import sys
    src = open(sys.argv[1], "rb").read()
    off = int(sys.argv[2], 16)
    out, end = decompress(src, off)
    print("입력 %s@%X → %d B (소비 %d B)" % (sys.argv[1], off, len(out), end - off))
    if len(sys.argv) > 3:
        open(sys.argv[3], "wb").write(out)
