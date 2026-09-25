"""SH-4 PC 상대 리터럴 적재를 전수 열거해 «누가 이 주소를 참조하는가»를 찾는다.

mov.l @(disp,PC),Rn  = 1101 nnnn dddddddd  → 대상 = (pc & ~3) + 4 + disp*4
mov.w @(disp,PC),Rn  = 1001 nnnn dddddddd  → 대상 = pc + 4 + disp*2
mova  @(disp,PC),R0  = 11000111 dddddddd   → 대상 = (pc & ~3) + 4 + disp*4
"""
import sys, struct

BASE = 0x8C010000


def refs(path=None):
    path = path or "work/orig/1ST_READ.BIN"
    d = open(path, "rb").read()
    out = {}  # 리터럴값 -> [코드오프셋]
    lit_at = {}  # 리터럴 위치 -> [코드오프셋]
    for pc in range(0, len(d) - 1, 2):
        w = d[pc] | (d[pc + 1] << 8)
        top = w >> 12
        if top == 0xD or (w >> 8) == 0xC7:
            disp = w & 0xFF
            tgt = ((pc & ~3) + 4 + disp * 4)
            if tgt + 4 <= len(d):
                v = struct.unpack_from("<I", d, tgt)[0]
                out.setdefault(v, []).append(pc)
                lit_at.setdefault(tgt, []).append(pc)
    return d, out, lit_at


if __name__ == "__main__":
    d, out, lit_at = refs()
    for a in sys.argv[1:]:
        v = int(a, 16)
        # 값으로도, 리터럴 «위치»로도 찾아 준다
        print("값 %08X 를 적재하는 코드: %s" % (v, [hex(x) for x in out.get(v, [])][:20]))
        if v < len(d):
            print("리터럴 위치 %06X 를 읽는 코드: %s" % (v, [hex(x) for x in lit_at.get(v, [])][:20]))
