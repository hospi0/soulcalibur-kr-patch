"""Soulcalibur (Japan) GD-ROM 리더.

트랙 좌표는 섹터 헤더 MSF 로 실측한다(가정 금지).
  lba = bcd(m)*60*75 + bcd(s)*75 + bcd(f) - 150
2352바이트 raw 섹터에서 MODE1 user data 2048B 만 뽑는다.
"""
import os, struct, sys

ROOT = r"D:\hospi\My Documents\한글패치\DC\dc\Soulcalibur (Japan)"   # 12-10: 원본(읽기만) — F: 폴더 없어짐
BASE = "Soulcalibur (Japan) (Track %d).bin"
DATA_TRACKS = (1, 3)
RAW = 2352


def _bcd(b):
    return (b >> 4) * 10 + (b & 0xF)


class Disc:
    def __init__(self, root=ROOT, base=None):
        base = base or BASE   # 12-10: 북미판 = 'Soulcalibur (USA) (Track %d).bin'
        self.tracks = []  # (start_lba, nsec, path, data_off)
        for t in DATA_TRACKS:
            p = os.path.join(root, base % t)
            size = os.path.getsize(p)
            assert size % RAW == 0, (p, size)
            with open(p, "rb") as f:
                hdr = f.read(16)
            m, s, fr, mode = hdr[12], hdr[13], hdr[14], hdr[15]
            assert mode == 1, ("mode1 아님", t, mode)
            lba = _bcd(m) * 60 * 75 + _bcd(s) * 75 + _bcd(fr) - 150
            # pregap(mode 0) 탐지
            self.tracks.append([lba, size // RAW, p, 0])

    def _find(self, lba):
        for st, n, p, off in self.tracks:
            if st <= lba < st + n:
                return st, n, p, off
        raise KeyError("LBA %d 는 어느 데이터 트랙에도 없다" % lba)

    def sector(self, lba, raw=False):
        st, n, p, off = self._find(lba)
        with open(p, "rb") as f:
            f.seek((lba - st) * RAW)
            b = f.read(RAW)
        return b if raw else b[16:16 + 2048]

    def read(self, lba, nbytes):
        out = bytearray()
        while len(out) < nbytes:
            out += self.sector(lba)
            lba += 1
        return bytes(out[:nbytes])


def _iso_str(b):
    return b.decode("shift_jis", "replace").rstrip(" \0")


def walk(disc, base_lba):
    """ISO9660 PVD 를 찾아 파일 목록을 낸다. base_lba = 트랙 시작."""
    pvd = None
    for i in range(16, 32):
        s = disc.sector(base_lba + i)
        if s[1:6] == b"CD001":
            if s[0] == 1:
                pvd = s
                pvd_lba = base_lba + i
                break
            if s[0] == 255:
                break
    if pvd is None:
        raise RuntimeError("PVD 없음")
    vol_id = _iso_str(pvd[40:72])
    root_rec = pvd[156:156 + 34]
    root_lba = struct.unpack_from("<I", root_rec, 2)[0]
    root_len = struct.unpack_from("<I", root_rec, 10)[0]
    files = []

    def rec_dir(dlba, dlen, path):
        data = disc.read(dlba, dlen)
        off = 0
        while off < len(data):
            ln = data[off]
            if ln == 0:
                off = (off // 2048 + 1) * 2048
                continue
            r = data[off:off + ln]
            ext = struct.unpack_from("<I", r, 2)[0]
            size = struct.unpack_from("<I", r, 10)[0]
            flags = r[25]
            nlen = r[32]
            name = r[33:33 + nlen]
            if nlen == 1 and name in (b"\x00", b"\x01"):
                off += ln
                continue
            nm = name.decode("ascii", "replace").split(";")[0]
            full = path + "/" + nm
            if flags & 2:
                rec_dir(ext, size, full)
            else:
                files.append((full, ext, size))
            off += ln

    rec_dir(root_lba, root_len, "")
    return vol_id, pvd_lba, files


if __name__ == "__main__":
    d = Disc()
    for st, n, p, _ in d.tracks:
        print("트랙 %-60s LBA %d..%d (%d 섹터)" % (os.path.basename(p), st, st + n - 1, n))
    for st, n, p, _ in d.tracks:
        try:
            vol, pl, files = walk(d, st)
        except Exception as e:
            print("  LBA %d: %s" % (st, e))
            continue
        print("\n== 트랙시작 %d : 볼륨 '%s' PVD@%d, 파일 %d개 ==" % (st, vol, pl, len(files)))
        for f, ext, size in files:
            print("%-40s LBA %-8d %10d B" % (f, ext, size))
