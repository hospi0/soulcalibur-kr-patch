"""빌드 결과를 «바깥 폴더»의 Track 3.bin 에 제자리 적용한다.

- 안쪽 중첩 폴더(무수정 원본)는 **절대** 건드리지 않는다.
- 파일 크기가 바뀌지 않는 교체만 한다(ISO 디렉터리·LBA 무변경).
- 바뀐 2048 B 블록이 든 섹터만 골라 user data 를 넣고 **EDC·ECC 를 재계산**한다.
- 기본은 드라이런. 실제 쓰기는 `--write`.

  python tools/patch_disc.py            # 드라이런
  python tools/patch_disc.py --write    # 적용
"""
import os, sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from gdrom import Disc, walk
from cdsector import fix_sector

OUTER = r"C:\claude\project\soulcalibur-kr-patch\work\disc\Soulcalibur (Japan) (Track 3).bin"   # 12-10: 원본 사본에 적용(F: 일본판 bin 폴더 없음)
TARGETS = ["1ST_READ.BIN", "CINIT.DAT", "KMISSION.DAT", "KGALLERY.DAT", "KENDING.DAT", "HUMAN.DAT"]   # 12-11: HUMAN.DAT = 북미판 캐릭터 동작(자막 명령) — 섹터 수 같은 크기 변경
RAW = 2352


def dir_size_patch(disc, track_start, name, lba, old, new):
    """ISO9660 디렉터리 기록(이름·시작 LBA 일치)의 크기 값(LE+BE) 고친 섹터 → [(lba, 2048 B)]"""
    import struct
    for i in range(16, 32):
        s = disc.sector(track_start + i)
        if s[1:6] == b"CD001" and s[0] == 1:
            break
    out = []; found = []
    def scan(dlba, dlen):
        for k in range((dlen + 2047) // 2048):
            sec = bytearray(disc.sector(dlba + k)); off = 0; hit = False
            while off < 2048 and sec[off]:
                ln = sec[off]; r = sec[off:off + ln]
                ext = struct.unpack_from("<I", r, 2)[0]; size = struct.unpack_from("<I", r, 10)[0]
                nm = bytes(r[33:33 + r[32]]).split(b";")[0].decode("ascii", "replace")
                if r[25] & 2 and r[32] > 1 or (r[25] & 2 and r[32] == 1 and r[33] > 1):
                    pass
                if nm == name and ext == lba and size == new:
                    found.append(dlba + k)          # 12-11: 지난 재패치에서 이미 새 크기 — 고칠 것 없음
                if nm == name and ext == lba and size == old:
                    found.append(dlba + k)
                    struct.pack_into("<I", sec, off + 10, new); struct.pack_into(">I", sec, off + 14, new); hit = True
                off += ln
            if hit:
                out.append((dlba + k, bytes(sec)))
    root = s[156:156 + 34]
    scan(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0])
    assert len(found) == 1, ("디렉터리 기록을 못 찾음", name, len(found))
    return out


def main(write=False):
    d = Disc()
    idx = {}
    for st, n, p, _ in d.tracks:
        try:
            vol, pl, files = walk(d, st)
        except Exception:
            continue
        if len(files) > 10:
            for f, ext, size in files:
                idx[f.lstrip("/")] = (ext, size)
            track_start, track_n = st, n

    assert os.path.getsize(OUTER) == track_n * RAW, "바깥 트랙 크기가 다르다"

    # ★비교 기준은 «지금 바깥 디스크에 들어 있는 것». 그래야 재패치할 때
    #   지난번에 바꿨다가 이번엔 필요 없어진 섹터도 되돌아간다.
    class Outer(Disc):
        def __init__(self):
            super().__init__()
            self.tracks[-1][2] = OUTER
    od = Outer()

    plan = []
    for name in TARGETS:
        lba, size = idx[name]
        new = open(os.path.join("work", "build", name), "rb").read()
        if not os.path.exists(os.path.join("work", "build", name)):
            continue
        cur = od.read(lba, size)
        nsec = (size + 2047) // 2048
        if len(new) != size:
            # 12-11: 섹터 수가 같으면 디렉터리 기록의 크기 값만 고친다(배치 무변경)
            assert (len(new) + 2047) // 2048 == nsec, "%s 섹터 수가 바뀐다 — 지원 안 함" % name
            plan += dir_size_patch(od, track_start, name, lba, size, len(new))
            cur = od.read(lba, nsec * 2048)[:size]
            print("%-14s 크기 %d → %d (같은 %d 섹터) — 디렉터리 크기 값 고침" % (name, size, len(new), nsec))
        ch = 0
        for i in range(nsec):
            a, b = cur[i * 2048:(i + 1) * 2048].ljust(2048, b"\0"), new[i * 2048:(i + 1) * 2048].ljust(2048, b"\0")
            if a != b:
                plan.append((lba + i, b.ljust(2048, b"\0")))
                ch += 1
        print("%-14s LBA %d  %d 섹터 중 %d 섹터 갱신 필요" % (name, lba, nsec, ch))

    print("총 변경 섹터 %d개 (%d B)" % (len(plan), len(plan) * RAW))
    if not write:
        print("드라이런 — 아무것도 쓰지 않았다. 적용하려면 --write")
        return

    with open(OUTER, "r+b") as f:
        for lba, data in plan:
            off = (lba - track_start) * RAW
            f.seek(off)
            sec = f.read(RAW)
            if sec[0x0F] != 1:
                raise SystemExit("LBA %d 가 MODE1 이 아니다 — 중단" % lba)
            s = bytearray(sec)
            s[0x10:0x810] = data
            f.seek(off)
            f.write(fix_sector(bytes(s)))
    print("적용 완료 — %s" % OUTER)

    # 되읽기 검증: 디스크에서 파일을 다시 뽑아 빌드 결과와 대조
    od = Outer()
    for name in TARGETS:
        lba, size = idx[name]
        if not os.path.exists(os.path.join("work", "build", name)):
            continue
        exp = open(os.path.join("work", "build", name), "rb").read()
        got = od.read(lba, len(exp))
        print("되읽기 %-14s %s" % (name, "일치" if got == exp else "★불일치"))


if __name__ == "__main__":
    main("--write" in sys.argv)
