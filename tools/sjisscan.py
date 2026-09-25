"""파일에서 Shift-JIS 문자열 후보를 찾는다.

판정은 «문자열 단위»로. 전각 가나·한자가 min_kana 자 이상 연속하면 후보.
"""
import sys, os, re

def is_lead(b):
    return 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xEF
def is_trail(b):
    return 0x40 <= b <= 0x7E or 0x80 <= b <= 0xFC

ASCII_OK = set(range(0x20, 0x7F))

def scan(data, min_full=2):
    i = 0
    n = len(data)
    out = []
    while i < n:
        b = data[i]
        if is_lead(b) and i + 1 < n and is_trail(data[i + 1]):
            st = i
            nfull = 0
            while i < n:
                b = data[i]
                if is_lead(b) and i + 1 < n and is_trail(data[i + 1]):
                    i += 2; nfull += 1
                elif b in ASCII_OK:
                    i += 1
                else:
                    break
            if nfull >= min_full:
                raw = data[st:i]
                try:
                    s = raw.decode("shift_jis")
                except UnicodeDecodeError:
                    s = raw.decode("shift_jis", "replace")
                out.append((st, len(raw), s))
        else:
            i += 1
    return out

if __name__ == "__main__":
    path = sys.argv[1]
    minfull = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    data = open(path, "rb").read()
    res = scan(data, minfull)
    print("# %s : %d B, 후보 %d개" % (os.path.basename(path), len(data), len(res)))
    for off, ln, s in res:
        print("%08X %3d %s" % (off, ln, s.replace("\n", "\\n")))
