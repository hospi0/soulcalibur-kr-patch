"""RAM 의 각 64KB 블록이 «디스크의 어느 파일»에서 왔는지 되짚는다.

RAM 블록마다 32B 표본을 뽑아 track3 전체를 한 번 훑으며 찾는다.
찾은 LBA 를 파일 목록과 대조해 파일명을 붙인다.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gdrom import Disc, walk

RAW = 2352
B = 0x10000


def main():
    ram = open("work/ram.bin", "rb").read()
    d = Disc()
    files = None
    for st, n, p, _ in d.tracks:
        try:
            vol, pl, fl = walk(d, st)
        except Exception:
            continue
        if len(fl) > 10:
            files = fl
            track = (st, n, p)
    files.sort(key=lambda x: x[1])

    # 표본 뽑기 — 0 이 아니고 «너무 반복적이지 않은» 32B
    pats = {}
    for i in range(0, len(ram), B):
        blk = ram[i:i + B]
        if sum(1 for x in blk[:0x1000] if x) < 0x400:
            continue
        for off in range(0, B - 32, 0x400):
            s = blk[off:off + 32]
            if len(set(s)) >= 12:
                pats[0x8C000000 + i] = (s, off)
                break
    print("표본 %d개" % len(pats))

    # track3 를 통째로 훑는다 (user data 만 뽑으면 느리니 raw 로 찾고 LBA 환산)
    st, n, path = track
    found = {}
    CH = 2352 * 4000
    with open(path, "rb") as f:
        base = 0
        prev = b""
        while True:
            chunk = f.read(CH)
            if not chunk:
                break
            buf = prev + chunk
            for addr, (pat, _) in list(pats.items()):
                if addr in found:
                    continue
                j = buf.find(pat)
                if j >= 0:
                    fo = base - len(prev) + j
                    lba = st + fo // RAW
                    found[addr] = lba
            prev = buf[-64:]
            base += len(chunk)
    # LBA -> 파일
    def name_of(lba):
        best = None
        for nm, ext, size in files:
            if ext <= lba < ext + (size + 2047) // 2048:
                best = (nm, lba - ext)
        return best

    for addr in sorted(pats):
        lba = found.get(addr)
        if lba is None:
            print("%08X  (디스크에서 못 찾음 — 런타임 생성)" % addr)
        else:
            nm = name_of(lba)
            print("%08X  LBA %-7d %s" % (addr, lba, nm if nm else "(파일 밖)"))


if __name__ == "__main__":
    main()
