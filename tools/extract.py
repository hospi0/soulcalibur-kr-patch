"""디스크에서 파일 하나를 꺼낸다: python tools/extract.py /KMISSION.DAT work/KMISSION.DAT"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from gdrom import Disc, walk

def get_index():
    d = Disc()
    idx = {}
    for st, n, p, _ in d.tracks:
        try:
            vol, pl, files = walk(d, st)
        except Exception:
            continue
        for f, ext, size in files:
            idx[f] = (ext, size)
    return d, idx

if __name__ == "__main__":
    d, idx = get_index()
    name = sys.argv[1].upper()
    if not name.startswith("/"): name = "/" + name
    out = sys.argv[2]
    ext, size = idx[name]
    data = d.read(ext, size)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "wb").write(data)
    print("%s LBA %d %d B -> %s" % (name, ext, size, out))
