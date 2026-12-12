# -*- coding: utf-8 -*-
r"""3편 글꼴 시트 → 2편 판독표로 옮기기 (2026-12-11)
  3편 VRAM 글꼴(PSMT4 시작 블록 14320, 폭 1024, 칸 20×20, 51칸/줄)의 칸 그림을 2편 시트 칸과 화소 비교 → 같은 글자.
  → work/series/sc3_sheet.npy · work/series/sc3_sheet_auto.tsv (칸 · 글자 · 방식)
  python tools/sc3_sheet_map.py <3편 p2s 폴더>"""
import os, sys, io
import numpy as np
sys.path.insert(0, r'C:\claude\project\jetdego2-kr-patch\tools')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsmem, sc23_decode as D
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cells(a):
    return [a[r * 20:(r + 1) * 20, c * 20:(c + 1) * 20] for r in range(a.shape[0] // 20) for c in range(51)]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    m = gsmem.mem(sys.argv[1])
    a3 = gsmem.psmt4(m, 14320, 16, 1024, 20 * 40).astype(np.float32)
    np.save(os.path.join(ROOT, 'work', 'series', 'sc3_sheet.npy'), a3)
    a2 = np.load(os.path.join(ROOT, 'work', 'series', 'sc2_sheet.npy'))
    M2 = D.load_sheet('sc2')
    C2 = cells(a2[:20 * 25]); C3 = cells(a3)
    idx2 = {}
    for i, g in enumerate(C2):
        if i in M2 and g.max() > 0: idx2.setdefault(g.astype(np.uint8).tobytes(), i)
    out = {}; near = 0
    keys = [i for i in range(len(C2)) if i in M2 and C2[i].max() > 0]

    def feat(gs):
        X = []
        for g in gs:
            # 위치 차이 흡수: 잉크 무게중심을 칸 가운데로 옮김
            ys, xs = np.nonzero(g > 2)
            if len(ys) == 0: X.append(np.zeros(400)); continue
            dy = int(round(9.5 - ys.mean())); dx = int(round(9.5 - xs.mean()))
            h = np.roll(np.roll(g, dy, 0), dx, 1).astype(np.float32).flatten()
            h -= h.mean(); n = np.linalg.norm(h) or 1
            X.append(h / n)
        return np.array(X, np.float32)
    F2 = feat([C2[i] for i in keys])
    F3 = feat(C3)
    S = F3 @ F2.T
    for j, g in enumerate(C3):
        if g.max() == 0: continue
        b = int(S[j].argmax())
        out[j] = (M2[keys[b]], '%.3f' % S[j, b])
    with io.open(os.path.join(ROOT, 'work', 'series', 'sc3_sheet_auto.tsv'), 'w', encoding='utf-8') as f:
        f.write('칸\t글자\t방식\n')
        for j in sorted(out): f.write('%d\t%s\t%s\n' % (j, out[j][0], out[j][1]))
    hang = sorted(j for j, (ch, _) in out.items() if '가' <= ch <= '힣')
    print('3편 칸', len(C3), '· 옮김', len(out), '(근접', near, ') · 한글', len(hang), hang[:3], hang[-3:])
    # 순서 검사
    bad = [(a, b) for a, b in zip(hang, hang[1:]) if out[a][0] >= out[b][0]]
    print('가나다순 어긋남', len(bad), bad[:10])


if __name__ == '__main__':
    main()
