# -*- coding: utf-8 -*-
r"""소울칼리버 II·III 정식 한글판(PS2 SCKA) 글꼴 해독 (2026-12-11)
  PCSX2 스테이트 GS.bin 의 VRAM 에 올라간 글꼴 텍스처(PSMT4, 시작 블록 13800, 폭 1024, 칸 20×20, 한 줄 51칸)를 잘라
  윈도우 한글 글꼴로 그린 11,172 음절과 모양 대조 — 시트가 가나다순이므로 «순서 보존» 정렬(DP)로 음절을 정한다.
  → work/series/sc23_sheet.tsv (칸 번호 · 음절 · 점수)  · 미리보기 work/series/sc23_sheet.png
  python tools/sc23_font.py <p2s 를 푼 폴더>"""
import os, sys, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r'C:\claude\project\jetdego2-kr-patch\tools')
import gsmem
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CW = CH = 20; NC = 51; DBP = 13800; W = 1024


def sheet(folder, h=4096):
    m = gsmem.mem(folder)
    return gsmem.psmt4(m, DBP, W // 64, W, h).astype(np.float32)


def cells(a):
    nr = a.shape[0] // CH
    out = []
    for r in range(nr):
        for c in range(NC):
            out.append(a[r * CH:(r + 1) * CH, c * CW:(c + 1) * CW])
    return np.array(out)


def norm(v):
    v = v.reshape(len(v), -1).astype(np.float32)
    v = v - v.mean(1, keepdims=True)
    n = np.linalg.norm(v, axis=1, keepdims=True); n[n == 0] = 1
    return v / n


def render_syllables(fontpath, size):
    f = ImageFont.truetype(fontpath, size)
    out = []
    for i in range(11172):
        ch = chr(0xAC00 + i)
        im = Image.new('L', (CW, CH), 0); d = ImageDraw.Draw(im)
        bb = d.textbbox((0, 0), ch, font=f)
        d.text(((CW - (bb[2] - bb[0])) / 2 - bb[0], (CH - (bb[3] - bb[1])) / 2 - bb[1]), ch, fill=255, font=f)
        out.append(np.asarray(im, np.float32))
    return np.array(out)


def blur(x, S=24):
    """잉크 범위만 잘라 S×S 로 늘린 뒤 3×3 평균 — 글자 크기·위치 차이를 없앰"""
    out = np.zeros((len(x), S, S), np.float32)
    for k, g in enumerate(x):
        t = g > (g.max() * 0.3 if g.max() > 0 else 1)
        ys, xs = np.nonzero(t)
        if len(ys) == 0: continue
        c = g[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        c = c / (c.max() or 1)
        im = Image.fromarray((c * 255).astype(np.uint8)).resize((S, S), Image.BILINEAR)
        out[k] = np.asarray(im, np.float32)
    p = np.pad(out, ((0, 0), (1, 1), (1, 1)))
    return sum(p[:, i:i + S, j:j + S] for i in range(3) for j in range(3)) / 9


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    folder = sys.argv[1]
    a = sheet(folder)
    C = cells(a)
    ink = (C > 3).sum((1, 2))
    # 한글 구간 = «가» 이후 잉크 있는 칸. 시작 칸은 sys.argv[2](없으면 자동: 행 3 끝 근처)
    start = int(sys.argv[2]) if len(sys.argv) > 2 else None
    # 각 칸이 한글인지: 오른쪽 아래까지 고르게 잉크 → 일단 잉크 > 25 이고 start 이후
    best = None
    for fp, sz in ((r'C:\Windows\Fonts\gulim.ttc', 18), (r'C:\Windows\Fonts\malgun.ttf', 17), (r'C:\Windows\Fonts\batang.ttc', 18)):
        if not os.path.exists(fp): continue
        R = render_syllables(fp, sz)
        best = (fp, sz, R); break
    fp, sz, R = best
    idx = [i for i in range(len(C)) if ink[i] > 25 and (start is None or i >= start)]
    X = norm(blur(C[idx])); Y = norm(blur(R))
    S = X @ Y.T                                         # 칸 × 음절 유사도
    n, m = S.shape
    # 순서 보존 정렬: 칸 i 는 음절 j_i, j 증가(엄격). DP 누적 최댓값.
    NEG = -1e9
    dp = np.full((n, m), NEG, np.float32); bk = np.zeros((n, m), np.int32)
    dp[0] = S[0]
    for i in range(1, n):
        prev = dp[i - 1]
        cm = np.maximum.accumulate(prev)                # cm[j] = max prev[0..j]
        am = np.zeros(m, np.int32); cur = 0
        best_idx = np.zeros(m, np.int32)
        # argmax 누적
        mx = -1e18
        for j in range(m):
            if prev[j] > mx: mx = prev[j]; cur = j
            best_idx[j] = cur
        dp[i, 1:] = cm[:-1] + S[i, 1:]
        bk[i, 1:] = best_idx[:-1]
    j = int(dp[-1].argmax()); path = [j]
    for i in range(n - 1, 0, -1):
        j = int(bk[i, j]); path.append(j)
    path.reverse()
    os.makedirs(os.path.join(ROOT, 'work', 'series'), exist_ok=True)
    with io.open(os.path.join(ROOT, 'work', 'series', 'sc23_sheet.tsv'), 'w', encoding='utf-8') as f:
        f.write('칸\t음절\t점수\t1등음절\t1등점수\n')
        for k, (ci, j) in enumerate(zip(idx, path)):
            top = int(S[k].argmax())
            f.write('%d\t%s\t%.3f\t%s\t%.3f\n' % (ci, chr(0xAC00 + j), S[k, j], chr(0xAC00 + top), S[k, top]))
    sc = np.array([S[k, j] for k, j in enumerate(path)])
    print('글꼴', fp, sz, '· 한글 후보 칸', n, '· 평균 점수 %.3f' % sc.mean(), '· 0.6 미만', int((sc < 0.6).sum()),
          '· DP=1등 일치', sum(1 for k, j in enumerate(path) if int(S[k].argmax()) == j))
    Image.fromarray(np.clip(a[:CH * 140] * 17, 0, 255).astype(np.uint8)).save(os.path.join(ROOT, 'work', 'series', 'sc23_sheet.png'))


if __name__ == '__main__':
    main()
