"""1bpp 글리프 표 후보 검출기.

셀 크기(w,h)를 주면 파일을 셀 단위로 훑어, 「글리프답다」는 셀의 밀집 구간을 낸다.
글리프다움 = 잉크 비율이 5~55% + 가장자리 행/열이 대체로 비어 있음 + 완전 동일 셀 반복이 아님.
"""
import sys, os


def cell_stats(cell, w, h):
    rb = w // 8
    ink = sum(bin(b).count("1") for b in cell)
    total = w * h
    if not (0.05 * total <= ink <= 0.55 * total):
        return False
    # 위/아래 한 행, 좌/우 한 열이 비어 있는 비율
    top = any(cell[0:rb])
    bot = any(cell[(h - 1) * rb:h * rb])
    left = any(b & 0x80 for b in cell[::rb])
    right = any(b & (1 << (7 - ((w - 1) % 8))) for b in cell[rb - 1::rb])
    return (not top) + (not bot) + (not left) + (not right) >= 2


def scan(path, w, h, win=64, thresh=0.55):
    cs = (w // 8) * h
    d = open(path, "rb").read()
    n = len(d) // cs
    good = bytearray(n)
    for i in range(n):
        c = d[i * cs:(i + 1) * cs]
        if any(c) and cell_stats(c, w, h):
            good[i] = 1
    runs = []
    i = 0
    while i + win <= n:
        if sum(good[i:i + win]) / win >= thresh:
            j = i
            while j + win <= n and sum(good[j:j + win]) / win >= thresh:
                j += 1
            runs.append((i * cs, (j + win) * cs))
            i = j + win
        else:
            i += win // 2
    return runs


if __name__ == "__main__":
    path = sys.argv[1]
    for (w, h) in [(8, 8), (8, 12), (12, 12), (16, 16), (12, 24), (16, 24), (24, 24), (32, 32)]:
        try:
            runs = scan(path, w, h)
        except Exception as e:
            print("%dx%d 실패 %s" % (w, h, e)); continue
        if runs:
            tot = sum(b - a for a, b in runs)
            print("%-9s %2dx%-2d 구간 %2d개, 합계 %d B : %s" % (
                os.path.basename(path), w, h, len(runs), tot,
                ", ".join("%X..%X" % r for r in runs[:6])))
