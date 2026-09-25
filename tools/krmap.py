"""한글 음절 ↔ 게임 JIS 코드(=글리프 슬롯) 배정.

게임은 SJIS→JIS→«산술 인덱스» 라 코드표가 없다. 그래서 **원문이 쓰지 않는 슬롯**에
한글을 넣으면 원문 한자를 하나도 지우지 않고 한글화할 수 있다.

- 후보 = 2바이트 SJIS 로 도달 가능하고, 전 코퍼스가 한 번도 쓰지 않은 슬롯
- 배정표는 빌드마다 파일로 남긴다([[feedback_snapshot_charmap_with_build]])
"""
import glob, io, json, os, sys

sys.path.insert(0, os.path.dirname(__file__))
from extract_text import unesc, is_lead, is_trail

NGLYPH = 7226


def sjis2jis(b0, b1):
    """1ST_READ `0x07CCA0` 를 «명령 단위로» 옮긴 것.

    ★★두 갈래의 하위바이트 처리가 **다르다**.
      lo >= 0x9F : jlo = lo - 0x7E          ← 0x7F 건너뛰기가 **없다**
      lo <  0x9F : jlo = (lo>0x7F ? lo-1 : lo) - 0x1F
    처음에 양쪽 모두 -1 을 넣었다가 «자기들끼리만 맞는» 짝을 만들어
    한글이 전부 한 칸씩 밀렸다(PoC #1 1차). 검산은 반드시 «게임 코드»와 대조할 것.
    """
    hi = b0 - 0xE0 if b0 >= 0xA0 else b0 - 0x81
    if b1 >= 0x9F:
        jhi = hi * 2 + (0x22 if b0 < 0xA0 else 0x60)
        jlo = b1 - 0x7E
    else:
        lo = b1 - 1 if b1 > 0x7F else b1
        jhi = hi * 2 + (0x21 if b0 < 0xA0 else 0x5F)
        jlo = lo - 0x1F
    return (jhi << 8) | jlo


def jis2sjis(jis):
    """sjis2jis 의 역함수. 짝수 구(ku)에는 0x7F 건너뛰기를 «적용하지 않는다»."""
    hi, lo = jis >> 8, jis & 0xFF
    if hi % 2:
        s = (hi - 0x21) // 2 + 0x81
        t = lo + 0x1F
        if t >= 0x7F:
            t += 1
    else:
        s = (hi - 0x22) // 2 + 0x81
        t = lo + 0x7E
    if s >= 0xA0:
        s += 0x40
    return s, t


IDX_SPLIT = 0x2840          # 2바이트 경로의 분기값 (1ST_READ `0x07D160` 의 상수)


def jis2idx(jis):
    """1ST_READ `0x07D0CE`~`0x07D0FA` 그대로.

    ★★분기값은 `0x3021` 이 아니라 **`0x2840`**(구 8 ten 32 = 압축 인덱스의 진짜 경계)다.
      jis >  0x2840 : idx = 690 + ((jis-0x3021)>>8)*94 + ((jis-0x3021)&0xFF)
      jis <= 0x2840 : idx =       ((jis-0x2121)>>8)*94 + ((jis-0x2121)&0xFF)
    ⚠️그래서 `0x2840 < jis < 0x3021`(미사용 구 8~15)은 **뺄셈이 음수로 언더플로**해
      폰트 밖을 읽는다 → 화면에 노이즈. 그 구간은 슬롯으로 쓸 수 없다.
    """
    if jis > IDX_SPLIT:
        d = (jis - 0x3021) & 0xFFFFFFFF
        return 690 + (d >> 8) * 94 + (d & 0xFF)
    d = jis - 0x2121
    return (d >> 8) * 94 + (d & 0xFF)


def usable_jis(jis):
    """언더플로 구간을 뺀다."""
    return jis <= IDX_SPLIT or jis >= 0x3021


def used_jis(tsv_glob="my files/sc_*.tsv"):
    used = set()
    for p in sorted(glob.glob(tsv_glob)):
        for ln, line in enumerate(io.open(p, encoding="utf-8")):
            if ln == 0:
                continue
            raw = unesc(line.rstrip("\n").split("\t")[6])
            i = 0
            while i < len(raw):
                b = raw[i]
                if is_lead(b) and i + 1 < len(raw) and is_trail(raw[i + 1]):
                    used.add(sjis2jis(b, raw[i + 1])); i += 2
                else:
                    i += 1
    return used


def reserved_jis():
    """★화면에 나올 수 있는 «모든» 글자의 JIS 를 예약한다.

    ⚠️추출기가 걸러낸 줄도 게임은 그린다. 그 줄이 쓰는 한자 칸에 한글을 넣으면
    원문이 엉뚱한 글자로 바뀐다(`無気味` → `無픽味`).
    → 번역 모집단이 아니라 **구간 안의 모든 «문자열다운» NUL 청크**에서 모은다.
    [[feedback_reserve_fnt_slots_of_untranslated]]
    """
    REG = {
        "1ST_READ.BIN": [(0x0F3C00, 0x100000), (0x10A000, 0x124000)],
        "KMISSION.DAT": [(0x0F0400, 0x103000)],
        "KGALLERY.DAT": [(0x000AC0, 0x155920)],
    }
    used = set()
    for fname, spans in REG.items():
        path = os.path.join("work", "orig", fname)
        if not os.path.exists(path):
            continue
        d = open(path, "rb").read()
        for lo, hi in spans:
            hi = len(d) if hi is None else min(hi, len(d))
            o = lo
            while o < hi:
                e = d.find(b"\x00", o, hi)
                if e < 0:
                    break
                raw = d[o:e]
                o = e + 1
                if len(raw) < 2:
                    continue
                i, ok, codes = 0, True, []
                while i < len(raw):
                    b = raw[i]
                    if is_lead(b) and i + 1 < len(raw) and is_trail(raw[i + 1]):
                        codes.append(sjis2jis(b, raw[i + 1])); i += 2
                    elif 0x01 <= b <= 0x7E or 0xA1 <= b <= 0xDF:
                        i += 1
                    else:
                        ok = False; break
                if ok and codes:
                    used |= set(codes)
    return used


def free_slots():
    """(jis, sjis바이트, idx) 목록 — 도달 가능 + 미사용 + 슬롯 범위 안."""
    used = used_jis() | reserved_jis()
    used_idx = {jis2idx(j) for j in used if usable_jis(j)}
    out = []
    for hi in range(0x21, 0x7F):
        for lo in range(0x21, 0x7F):
            jis = (hi << 8) | lo
            s, t = jis2sjis(jis)
            if not ((0x81 <= s <= 0x9F or 0xE0 <= s <= 0xEF) and 0x40 <= t <= 0xFC and t != 0x7F):
                continue
            if sjis2jis(s, t) != jis:      # 왕복하지 않으면 후보에서 뺀다
                continue
            if not usable_jis(jis):        # 언더플로 구간
                continue
            idx = jis2idx(jis)
            if not (0 <= idx < NGLYPH) or jis in used:
                continue
            if idx in used_idx:            # 다른 JIS 가 같은 칸을 쓰면 그 칸도 못 쓴다
                continue
            out.append((jis, bytes([s, t]), idx))
    return out


def assign(syllables, path="work/charmap.json"):
    """음절 → (jis, sjis, idx). 재현 가능하도록 «정렬된» 음절 순으로 배정."""
    slots = free_slots()
    syl = sorted(set(syllables))
    if len(syl) > len(slots):
        raise SystemExit("빈 슬롯 부족: 필요 %d, 가용 %d" % (len(syl), len(slots)))
    m = {}
    for ch, (jis, sj, idx) in zip(syl, slots):
        m[ch] = {"jis": jis, "sjis": sj.hex(), "idx": idx}
    if path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        io.open(path, "w", encoding="utf-8").write(
            json.dumps(m, ensure_ascii=False, indent=0, sort_keys=True))
    return m


if __name__ == "__main__":
    s = free_slots()
    print("도달 가능 + 미사용 슬롯 %d개" % len(s))
    print("  첫 5:", [(hex(j), b.hex(), i) for j, b, i in s[:5]])
    print("  끝 5:", [(hex(j), b.hex(), i) for j, b, i in s[-5:]])
