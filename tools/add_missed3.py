"""3차 추가 — 갤러리 항목명 21개(2026-12-10, 하스피 스샷 «No.018「2nd マキシ」»).
추출기가 짧은 이름(1st/2nd + 가나 2~3자, 한자 한 글자)을 걸렀다. kgallery.parse 로 레코드 이름을 전부 뽑아 표와 대조.
영문만인 5개(God Save the Voldo 등)는 캡션과 같이 영문 유지라 넣지 않는다. 항목명 칸 = char[0x40] → 예산 63.
python tools/add_missed3.py [--apply] → work/tr_extra/sc_22.tsv"""
import io, os, sys, glob
HERE = os.path.dirname(__file__); sys.path.insert(0, HERE)
from extract_text import esc
import kgallery as K
KO = {'キリク': '키릭', 'マキシ': '막시', 'タキ': '타키', 'ファン': '황', 'ロック': '록', '街': '거리', '栗': '밤', '暦': '달력'}


def main(apply_it=False):
    d = open(os.path.join('work', 'orig', 'KGALLERY.DAT'), 'rb').read()
    m = K.load(); base = d.find(m[:4096]); recs = K.all_records(m, K.parse(m))
    have = set()
    for p in glob.glob(os.path.join('my files', 'sc_*.tsv')):
        for l in io.open(p, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 8 and c[1] == 'KGALLERY.DAT': have.add(int(c[2], 16))
    out = []
    for r in recs:
        off = base + r['off'] + 8
        if off in have or not r['name'].strip(): continue
        nm = r['name']; pre, _, body = nm.rpartition(' ')
        if body not in KO: print('건너뜀(영문 유지)', nm); continue
        kr = (pre + ' ' if pre else '') + KO[body]
        raw = d[off:d.find(b'\x00', off)]
        assert raw.decode('cp932') == nm
        out.append([str(9600 + len(out) + 1), 'KGALLERY.DAT', '%06X' % off, str(len(raw)), '63', '갤러리-항목명', esc(raw), kr])
    for r in out: print(r[0], r[2], r[6], '→', r[7])
    if not apply_it: print('드라이런 — --apply 로 씀'); return
    np = os.path.join('work', 'tr_extra', 'sc_22.tsv')   # my files 는 사용자 폴더 — 쓰지 않음
    io.open(np, 'w', encoding='utf-8', newline='\n').writelines(['id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n'] + ['\t'.join(r) + '\n' for r in out])
    print('→', np, len(out), '행')


if __name__ == '__main__':
    main('--apply' in sys.argv)
