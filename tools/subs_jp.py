# -*- coding: utf-8 -*-
r"""일본 한글판에 북미판 «승리·등장 대사 자막» 이식 (2026-12-11) — build_all.py 가 부름
  ① 동작 명령 0xCA(인자 = 음성 번호 1~20): 북미판 HUMAN.DAT 캐릭터 멤버를 옮겨 데이터에 들어감(tools/human_usa.py).
     일본판 명령 처리기(0x8C014640)는 0xCA 가 «범위 밖» → 기본 갈래 리터럴(파일 0x48C4 = 0x8C0166CA, 함수 끝맺음)로 jmp.
     ⇒ 그 리터럴을 SUB_DISPATCH 로 바꿈: r13 == 0x80CA 면 자막 설정(@r15 = 선수, @(4,r15) = 음성 번호) 뒤 원래 끝맺음으로.
  ② 자막 설정(북미 0x8C01E352 와 같은 규칙): 모드(*(0x8C242AF0+116)) 2·3·4·5·16 이면 안 함, 선수 종류(+0x5C30) 19·5·14 면 안 함,
     캐릭터 = *(+0x5D28) − 1, 표 = 종류 16(엣지 마스터) ? 표2 : 표1 → u16 오프셋 → 문자열 →
     일본판 글 칸 0x8C01DFE8(r4 문자열, r5 칸 SLOT, r6 색, fr4 배율) · 타이머 = FRAMES.
  ③ 매 프레임: 대전 그리기 쪽 호출 리터럴(파일 0x13DA4 = 0x8C036D40, 북미판이 바로 뒤에 자막 그리기를 끼운 자리)을
     SUB_TICK 로 바꿈: 원래 함수 호출 → 타이머 감소 → 0 이 되면 칸 상태 = 0(숨김).
  한글 = work/usa/quotes.tsv(북미 표 → 일본 음성 기록 → 번역 표) + work/usa/quotes_kr_manual.tsv(영어 기준 손 번역, 우선).
  ⚠ 칸 번호·배율·위치는 정적 추정(실기 확인 필요)."""
import os, sys, io, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import sh4asm

BASE = 0x8C010000
LIT_DEFAULT = 0x48C4; ORIG_DEFAULT = 0x8C0166CA      # 명령 처리기 «범위 밖» 갈래(끝맺음)
LIT_FRAME = 0x13DA4; ORIG_FRAME = 0x8C036D40          # 대전 매 프레임 호출
GAME = 0x8C242AF0                                     # 상태 구조체(+116 = 모드)
SETTEXT = 0x8C01DFE8; SLOTTAB = 0x8C2313F4            # 글 칸 API · 칸 표(28 B × 32)
SLOT = 29; COLOR = 0xFFE8E8E8; SCALE = 1.0; FRAMES = 150
NCH = 20     # 캐릭터 번호 0~19(북미 표에서 자막 있는 최대 19)


def rows():
    man = {}
    for l in io.open(os.path.join(ROOT, 'work', 'usa', 'quotes_kr_manual.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 2 and c[1].strip(): man[c[0]] = c[1]
    out = []
    for l in io.open(os.path.join(ROOT, 'work', 'usa', 'quotes.tsv'), encoding='utf-8').read().splitlines()[1:]:
        tb, ch, v, en, jp, kr = (l.split('\t') + [''] * 6)[:6]
        if not en.strip(): continue
        t = man.get(en) or man.get(en.strip()) or kr
        if t: out.append((int(tb), int(ch), int(v), t))
    return out


def syllables():
    return {c for _, _, _, t in rows() for c in t if '가' <= c <= '힣'}


def code(cave):
    return sh4asm.assemble('''
SUB_DISPATCH:
  mov.l #0x80CA,r1
  cmp/eq r1,r13
  bf sd_out
  mov.l @r15,r4
  mov.l @(4,r15),r5
  extu.w r5,r5
  sts.l pr,@-r15
  mov.l #SUB_SET,r0
  jsr @r0
  nop
  lds.l @r15+,pr
sd_out:
  mov.l #%(orig_default)d,r0
  jmp @r0
  nop

SUB_SET:
  mov r5,r0
  cmp/eq #0,r0
  bt ss_ret
  mov #20,r1
  cmp/hi r1,r5
  bt ss_ret
  mov.l #%(game)d,r1
  mov #116,r0
  add r0,r1
  mov.l @r1,r0
  cmp/eq #2,r0
  bt ss_ret
  cmp/eq #3,r0
  bt ss_ret
  cmp/eq #4,r0
  bt ss_ret
  cmp/eq #5,r0
  bt ss_ret
  cmp/eq #16,r0
  bt ss_ret
  mov.l #0x5C30,r0
  add r4,r0
  mov.l @r0,r2
  mov r2,r0
  cmp/eq #19,r0
  bt ss_ret
  cmp/eq #5,r0
  bt ss_ret
  cmp/eq #14,r0
  bt ss_ret
  mov.l #0x5D28,r0
  add r4,r0
  mov.l @r0,r3
  add #-1,r3
  mov #%(nch)d,r1
  cmp/hs r1,r3
  bt ss_ret
  mov.l #SUB_TAB1,r6
  mov r2,r0
  cmp/eq #16,r0
  bf ss_t1
  mov.l #SUB_TAB2,r6
ss_t1:
  mov r3,r0
  shll2 r0
  add r3,r0
  shll2 r0
  add r5,r0
  add #-1,r0
  add r0,r6
  mov.b @r6,r6
  extu.b r6,r6
  mov.l #0xFF,r1
  cmp/eq r1,r6
  bt ss_ret
  shll2 r6
  mov.l #SUB_POOL,r4
  add r6,r4
  mov.l @r4,r4
  sts.l pr,@-r15
  mov.l #SUB_SCALE,r0
  .word 0xF408
  mov #%(slot)d,r5
  mov.l #%(color)d,r6
  mov.l #%(settext)d,r0
  jsr @r0
  nop
  lds.l @r15+,pr
  mov.l #SUB_TIMER,r1
  mov.l #%(frames)d,r2
  mov.l r2,@r1
ss_ret:
  rts
  nop

SUB_TICK:
  sts.l pr,@-r15
  mov.l #%(orig_frame)d,r1
  jsr @r1
  nop
  mov.l r0,@-r15
  mov.l #SUB_TIMER,r1
  mov.l @r1,r2
  tst r2,r2
  bt st_out
  dt r2
  bf/s st_out
  mov.l r2,@r1
  mov.l #%(slotstate)d,r1
  mov #0,r2
  mov.l r2,@r1
st_out:
  mov.l @r15+,r0
  lds.l @r15+,pr
  rts
  nop
  .pool
SUB_TIMER:
  .long 0
SUB_SCALE:
  .long %(scale)d
SUB_TAB1:
  .long 0
SUB_TAB2:
  .long 0
SUB_POOL:
  .long 0
''' % dict(orig_default=ORIG_DEFAULT, game=GAME, nch=NCH, slot=SLOT, color=COLOR, settext=SETTEXT, frames=FRAMES,
           orig_frame=ORIG_FRAME, slotstate=SLOTTAB + 28 * SLOT, scale=struct.unpack('<I', struct.pack('<f', SCALE))[0]), cave)


def labels(cave):
    """어셈블러 라벨 주소를 얻으려고 한 번 더 — sh4asm 은 라벨을 돌려주지 않으므로 끝 5 .long 위치로 계산"""
    b = code(cave)
    n = len(b)
    # 끝 5개 .long: TIMER, SCALE, TAB1, TAB2, POOL(자리표시) — 실제 표·풀은 코드 뒤에 붙임
    return dict(timer=cave + n - 20, scale=cave + n - 16, end=cave + n)


def build(new1, cmap, encode, holes):
    """new1: bytearray(1ST_READ 빌드) · holes: [[start,end],…] 파일 오프셋 빈칸 → (바꾼 리터럴 바이트 목록, 정보)
    배치: 큰 빈칸 하나에 [코드 | 표1 u8×400 | 표2 u8×400 | 문장 주소 u32×n], 문장들은 남는 빈칸에 하나씩(first-fit)."""
    R = rows()
    strs = []; idx = {}
    tab = {1: [0xFF] * (NCH * 20), 2: [0xFF] * (NCH * 20)}
    for tb, ch, v, t in R:
        if ch >= NCH or not (1 <= v <= 20): continue
        if t not in idx:
            idx[t] = len(strs); strs.append(t)
        tab[tb][ch * 20 + v - 1] = idx[t]
    assert len(strs) < 0xFF, len(strs)
    tb1, tb2 = bytes(tab[1]), bytes(tab[2])
    n = len(code(BASE))
    head = n + len(tb1) + len(tb2) + 4 * len(strs)
    holes.sort(key=lambda h: -(h[1] - h[0]))
    h = holes[0]; start = (h[0] + 3) & ~3
    assert h[1] - start >= head, ('자막 머리 덩이를 둘 빈칸이 없다', head, [(hex(a), b - a) for a, b in holes[:5]])
    h[0] = start + head
    cave = BASE + start
    t1 = cave + n; t2 = t1 + len(tb1); ptrs = (t2 + len(tb2) + 3) & ~3
    assert ptrs + 4 * len(strs) <= BASE + h[0] + 3
    h[0] = ptrs - BASE + 4 * len(strs)
    # 문장 배치(긴 것부터 first-fit)
    addr = {}
    for t in sorted(strs, key=lambda t: -len(encode(t, cmap))):
        b_ = encode(t, cmap) + b'\0'
        for hh in sorted(holes, key=lambda x: x[1] - x[0]):
            if hh[1] - hh[0] >= len(b_):
                new1[hh[0]:hh[0] + len(b_)] = b_; addr[t] = BASE + hh[0]; hh[0] += len(b_); break
        else:
            raise SystemExit('자막 문장 «%s» 를 둘 빈칸이 없다' % t)
    c = assemble_fixed(cave, dict(SUB_TAB1=t1, SUB_TAB2=t2, SUB_POOL=ptrs))
    assert len(c) == n
    new1[start:start + n] = c
    new1[t1 - BASE:t1 - BASE + len(tb1)] = tb1
    new1[t2 - BASE:t2 - BASE + len(tb2)] = tb2
    for i, t in enumerate(strs):
        struct.pack_into('<I', new1, ptrs - BASE + 4 * i, addr[t])
    assert struct.unpack_from('<I', new1, LIT_DEFAULT)[0] == ORIG_DEFAULT
    assert struct.unpack_from('<I', new1, LIT_FRAME)[0] == ORIG_FRAME
    struct.pack_into('<I', new1, LIT_DEFAULT, cave)
    struct.pack_into('<I', new1, LIT_FRAME, cave + code_offset('SUB_TICK'))
    print('자막 이식: 코드 @%06X %d B · 표 %d×2 · 문장 %d개(%d B, 빈칸에 흩음) · 칸 %d' % (
        start, n, len(tb1), len(strs), sum(len(encode(t, cmap)) + 1 for t in strs), sum(1 for x in tab[1] + tab[2] if x != 0xFF)))
    return [LIT_DEFAULT + i for i in range(4)] + [LIT_FRAME + i for i in range(4)], dict(cave=cave, start=start, timer=cave + n - 20)


_SRC = None


def assemble_fixed(cave, fix):
    """code() 원문에서 표·풀 라벨을 숫자로 바꿔 어셈블(끝 .long 자리표시는 그대로 둬 길이 같게)"""
    import inspect, re
    src = inspect.getsource(code)
    body = src[src.index("'''") + 3:src.rindex("'''")]
    params = dict(orig_default=ORIG_DEFAULT, game=GAME, nch=NCH, slot=SLOT, color=COLOR, settext=SETTEXT, frames=FRAMES,
                  orig_frame=ORIG_FRAME, slotstate=SLOTTAB + 28 * SLOT, scale=struct.unpack('<I', struct.pack('<f', SCALE))[0])
    txt = body % params
    for k, v in fix.items():
        txt = re.sub(r'(mov\.l\s+#)%s\b' % k, r'\g<1>%d' % v, txt)
    return sh4asm.assemble(txt, cave)


def code_offset(label):
    """라벨 위치 = 그 라벨 앞까지만 어셈블한 길이(앞부분 리터럴 풀이 .pool 뒤에만 있으므로 명령 길이 합)"""
    import inspect
    src = inspect.getsource(code)
    body = src[src.index("'''") + 3:src.rindex("'''")]
    pre = body[:body.index(label + ':')]
    n = 0
    for ln in pre.split('\n'):
        s = ln.split(';')[0].strip()
        if not s or s.endswith(':'): continue
        n += 2
    return n


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    R = rows(); print('자막 칸', len(R), '· 음절', len(syllables()))
    b = code(BASE + 0x100000); print('코드', len(b), 'B · SUB_TICK @', hex(code_offset('SUB_TICK')))
