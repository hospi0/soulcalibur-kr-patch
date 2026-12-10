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
TARGETS = ["1ST_READ.BIN", "CINIT.DAT", "KMISSION.DAT", "KGALLERY.DAT", "KENDING.DAT"]
RAW = 2352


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
        cur = od.read(lba, size)
        assert len(new) == size, "%s 크기가 바뀌었다" % name
        nsec = (size + 2047) // 2048
        ch = 0
        for i in range(nsec):
            a, b = cur[i * 2048:(i + 1) * 2048], new[i * 2048:(i + 1) * 2048]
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
        got = od.read(lba, size)
        exp = open(os.path.join("work", "build", name), "rb").read()
        print("되읽기 %-14s %s" % (name, "일치" if got == exp else "★불일치"))


if __name__ == "__main__":
    main("--write" in sys.argv)
