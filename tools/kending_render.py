# -*- coding: utf-8 -*-
"""엔딩 자막 «그래픽»(640×384 4bpp)에 한글을 그린다.

원문 실측
  줄 12개, 줄 높이 32px, 글자 잉크 높이 28px (y = 32*i + 2)
  글자 전진폭 39.5px (한 줄 15칸 = 592px), 왼쪽 여백 2px
  반각(공백·ASCII)은 절반(19.75px)
  화면에 1:1 로 그려진다.

멤버 ↔ 캐릭터 ↔ 갤러리 캡션 id 는 아래 MAP (자막 그림을 눈으로 대조해 확정).
자막 한 장 = «장면 그룹(2줄)»들을 차례로 이어 붙인 12줄.
"""
import os, sys, io, glob, csv, re
from PIL import Image, ImageDraw, ImageFont

# ★★★자막은 «4bpp(알파 16단계)» 다 — 1bpp 가 아니다.
#   모튼 순서는 배율에 대해 자기유사라, 1bpp 128×128 로 잘못 읽어도 글자가 «읽히긴» 한다.
#   1bpp 의 2×2 블록이 4bpp 픽셀 «하나»에 대응하기 때문이다.
#   그래서 모양은 맞는데 밝기가 4비트 숫자로 뒤바뀌어, 획 주위가 자글거리고
#   세로획에 구멍이 뚫린다. v0.95~v0.98 이 전부 이 하나의 원인이었다.
#   ⛔이진화·디더 금지. 회색조를 16단계로 양자화해 그대로 넣는다.
FONT = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf'
SIZE = 28     # 640×384 = 화면 1:1 크기
SS = 4        # 슈퍼샘플 배수
W, H = 640, 384          # ★4bpp 640x384 — 화면에 1:1
LINEH, TOP, LEFT = 32, 2, 2
ADV = 39.5
NLINE = 12
ESC = re.compile(r'\\x[0-9A-Fa-f]{2}|\\r|\\n|\\t|\\\\')

# 멤버 → (캐릭터, 갤러리 캡션 id 들)
MAP = {
    '001': ('미츠루기', [9424, 9425, 9426]),
    '002': ('성미나',   [9456, 9457]),
    '003': ('타키',     [9427, 9428, 9429]),
    '004': ('막시',     [9421, 9422, 9423]),
    '005': ('볼도',     [9430, 9431, 9432]),
    '006': ('소피티아', [9433, 9434, 9435]),
    '007': ('지크프리트', [9451, 9452, 9453]),
    '008': ('록',       [9454, 9455]),
    '009': ('황',       [9445, 9446]),
    '011': ('아이비',   [9442, 9443, 9444]),
    '012': ('키릭',     [9415, 9416, 9417]),
    '013': ('샹화',     [9418, 9419, 9420]),
    '014': ('리저드맨', [9449, 9450]),
    '015': ('요시미츠', [9447, 9448]),
    '016': ('엣지마스터', [9461, 9462]),
    '017': ('나이트메어', [9439, 9440, 9441]),
    '018': ('아스타로스', [9436, 9437, 9438]),
    '019': ('인페르노', [9463, 9464]),
    '020': ('세르반테스', [9458, 9459, 9460]),
}


def load_rows():
    rows = {}
    for p in sorted(glob.glob(os.path.join('my files', 'sc_*.tsv'))):
        for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'):
            rows[int(r['id'])] = r
    return rows


def caption_lines(kr):
    """kr(이스케이프) → 줄 목록. 앞의 \\xF0 는 떼고 \\r\\n 으로 자른다."""
    parts = kr.split('\\r\\n')
    if parts and parts[-1] == '':
        parts = parts[:-1]
    return [p.replace('\\xF0', '') for p in parts]


def scenes(lines):
    """제목 1줄을 버리고, 빈 줄로 나뉜 «장면 그룹»을 돌려준다."""
    body = lines[1:]
    out, cur = [], []
    for l in body:
        if l.strip():
            cur.append(l)
        else:
            if cur:
                out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def sheet_lines(ids, rows):
    out = []
    for i in ids:
        for g in scenes(caption_lines(rows[i]['kr'])):
            out.extend(g)
            while len(g) < 2:          # 1줄짜리 장면은 빈 줄로 채운다
                out.append(''); g = g + ['']
    return out


def render(lines, font_path=FONT, size=SIZE, ss=SS):
    """640×384 회색조로 그린다. 자막은 «4bpp 알파 16단계» 라 그냥 안티앨리어싱한다.

    ⛔이진화·디더 금지. 4bpp 니까 회색을 그대로 넣으면 된다.
    """
    f = ImageFont.truetype(font_path, size * ss)
    asc, _ = f.getmetrics()
    im = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines[:NLINE]):
        x = LEFT * ss
        base = (TOP + LINEH * i) * ss + asc
        for ch in t:
            adv = (ADV if ord(ch) > 0x2000 else ADV / 2) * ss
            if ch == '・':          # 폰트에 없는 나카구로 — 직접 점을 찍는다
                r = max(1, size * ss // 9)
                cx, cy = x + adv / 2, base - size * ss * 0.33
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
            else:
                bb = f.getbbox(ch)
                cw = bb[2] - bb[0]
                d.text((x + (adv - cw) / 2 - bb[0], base), ch, font=f, fill=255, anchor='ls')
            x += adv
    if ss > 1:
        im = im.resize((W, H), Image.LANCZOS)
    # 4bpp 16단계로 양자화 — 넣는 그림과 게임이 읽는 값을 같게 한다
    return im.point(lambda v: int(v * 15 / 255 + 0.5) * 17)


def main(only=None):
    rows = load_rows()
    os.makedirs(os.path.join('work', 'kending_kr'), exist_ok=True)
    for m, (name, ids) in sorted(MAP.items()):
        if only and only != m:
            continue
        ls = sheet_lines(ids, rows)
        if len(ls) != NLINE:
            print('  ! %s %s  줄 %d (12 아님)' % (m, name, len(ls)))
        im = render(ls)
        p = os.path.join('work', 'kending_kr', '%s.png' % m)
        im.save(p)
        print('%s %-8s %2d줄 → %s' % (m, name, len(ls), p))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
