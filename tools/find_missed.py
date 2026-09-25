"""추출기가 놓친 «진짜 텍스트»를 찾는다.

지문: **포인터가 가리키는데 항목으로 안 잡힌 NUL 종단 문자열.**
「반각이 전각보다 많으면 데이터」 규칙에 서식 문자열
(`No.%03d「？？？」  %dPts.→購入`, `バトル開始→PRESS \\x08A BUTTON`)이 걸려 있었다.
포인터 참조는 «게임이 실제로 읽는다»는 증거라 노이즈와 갈린다.
"""
import io, os, re, sys, glob, struct, collections

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from ptrmap import entries, BASE
from build_all import pointer_index
from extract_text import esc, is_lead, is_trail

REG = [(0x0F3C00, 0x100000), (0x10A000, 0x124000)]


def textish(raw):
    i, full, single, ctrl = 0, 0, 0, 0
    while i < len(raw):
        b = raw[i]
        if is_lead(b) and i + 1 < len(raw) and is_trail(raw[i + 1]):
            i += 2; full += 1
        elif 0x20 <= b <= 0x7E or 0xA1 <= b <= 0xDF:
            i += 1; single += 1
        elif b in (0x0D, 0x0A, 0x09):
            i += 1
        elif 0x01 <= b <= 0x1F:
            i += 1; ctrl += 1
        else:
            return False, 0
    return (full >= 1 and ctrl * 4 <= len(raw)), full


def main():
    ent = entries()
    d = open(os.path.join("work", "orig", "1ST_READ.BIN"), "rb").read()
    pidx = pointer_index(d)
    covered = set()
    for rid, (f, off, ln, g) in ent.items():
        if f == "1ST_READ.BIN":
            covered.update(range(off, off + ln + 1))
    found = []
    for lo, hi in REG:
        for v, ps in pidx.items():
            if not (BASE + lo <= v < BASE + hi):
                continue
            off = v - BASE
            if off in covered:
                continue
            e = d.find(b"\x00", off, hi)
            if e < 0:
                continue
            raw = d[off:e]
            ok, full = textish(raw)
            if not ok or len(raw) < 2:
                continue
            pad = 0
            p = e
            while p < hi and d[p] == 0:
                pad += 1; p += 1
            found.append((off, len(raw), len(raw) + pad - 1, len(ps), esc(raw)))
    found.sort()
    print("포인터가 가리키는데 «항목이 아닌» 문자열 %d개" % len(found))
    for off, ln, bud, nref, t in found:
        print("  %06X len=%-4d bud=%-4d ref=%-2d %s" % (off, ln, bud, nref, t[:70]))
    return found


if __name__ == "__main__":
    main()
