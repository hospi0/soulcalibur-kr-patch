"""CD-ROM MODE1 (2352) 섹터의 EDC / ECC 재계산 (ecm.c / Neill Corlett 방식).

user data 만 바꾸고 EDC·ECC 를 그대로 두면 실기에서 읽기 오류가 난다
([[feedback_gdm_build_and_font]] 의 「MODE1 ECC 재계산 필수」).

레이아웃
  0x000..0x00B sync   0x00C..0x00E MSF(BCD)   0x00F mode(=1)
  0x010..0x80F user data 2048 B
  0x810..0x813 EDC(LE u32, 0x000..0x80F 에 대한 CRC)
  0x814..0x81B 0 x8
  0x81C..0x8C7 P parity 172 B      ← 입력 0x00C..0x81B (2064 B)
  0x8C8..0x92F Q parity 104 B      ← 입력 0x00C..0x8C7 (2236 B, P 포함)

★쓰기 전에 «원본 무수정 섹터»로 자기검산을 통과해야 한다. (python tools/cdsector.py)
"""

# ---- EDC (CRC-32, poly 0xD8018001) ----
_EDC = []
for _i in range(256):
    _e = _i
    for _ in range(8):
        _e = (_e >> 1) ^ (0xD8018001 if _e & 1 else 0)
    _EDC.append(_e)

# ---- GF(2^8) x2 / 역 테이블 ----
_F = [0] * 256          # ecc_f_lut : GF 상 x2
_B = [0] * 256          # ecc_b_lut : 그 역
for _i in range(256):
    _j = ((_i << 1) ^ (0x11D if _i & 0x80 else 0)) & 0xFF
    _F[_i] = _j
    _B[_i ^ _j] = _i


def edc(data):
    c = 0
    for b in data:
        c = (c >> 8) ^ _EDC[(c ^ b) & 0xFF]
    return c & 0xFFFFFFFF


def ecc_block(src, major_count, minor_count, major_mult, minor_inc):
    size = major_count * minor_count
    out = bytearray(major_count * 2)
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = 0
        b = 0
        for _ in range(minor_count):
            t = src[index]
            index += minor_inc
            if index >= size:
                index -= size
            a ^= t
            b ^= t
            a = _F[a]
        a = _B[_F[a] ^ b]
        out[major] = a
        out[major + major_count] = a ^ b
    return bytes(out)


def fix_sector(sec):
    """2352 B MODE1 섹터의 EDC·P·Q 를 다시 계산해 돌려준다."""
    if len(sec) != 2352 or sec[0x0F] != 1:
        raise ValueError("MODE1 2352 섹터가 아니다")
    s = bytearray(sec)
    e = edc(bytes(s[0:0x810]))
    s[0x810] = e & 0xFF
    s[0x811] = (e >> 8) & 0xFF
    s[0x812] = (e >> 16) & 0xFF
    s[0x813] = (e >> 24) & 0xFF
    s[0x814:0x81C] = b"\0" * 8
    s[0x81C:0x8C8] = ecc_block(bytes(s[0x0C:0x81C]), 86, 24, 2, 86)
    s[0x8C8:0x930] = ecc_block(bytes(s[0x0C:0x8C8]), 52, 43, 86, 88)
    return bytes(s)


if __name__ == "__main__":
    import os, random
    p = r"F:\hospi\roms\dc roms\Soulcalibur (Japan)\Soulcalibur (Japan)\Soulcalibur (Japan) (Track 3).bin"
    n = os.path.getsize(p) // 2352
    random.seed(1)
    idx = [0, 1, 2, n - 1] + [random.randrange(n) for _ in range(400)]
    ok = bad = skip = 0
    with open(p, "rb") as f:
        for i in idx:
            f.seek(i * 2352)
            sec = f.read(2352)
            if sec[0x0F] != 1:
                skip += 1
                continue
            if fix_sector(sec) == sec:
                ok += 1
            else:
                bad += 1
                if bad < 4:
                    print("불일치 섹터 %d" % i)
    print("자기검산: 일치 %d / 불일치 %d / MODE1아님 %d" % (ok, bad, skip))
