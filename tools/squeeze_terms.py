"""미션 브리핑에서 «뜻이 같은 짧은 말»로 바꿔 예산 안에 넣는다.

⚠️일괄 치환의 함정([[feedback_term_substitution_pitfalls]])
  ① 조사가 깨진다 → 치환어는 **조사까지 포함한 형태**로 적는다
  ② 띄어쓴 변형이 샌다 → 필요한 변형을 각각 적는다
  ③ 원문이 고정폭 강제 개행이라 낱말이 쪼개진다 → **먼저 이어 붙였다가 다시 흘린다**

여기서는 ③ 때문에 «줄을 이어 붙인 뒤 치환하고 다시 조판»한다.
치환은 **예산을 넘는 항목에만**, **부족한 만큼만** 적용한다(필요 없으면 원문 그대로).
"""
import io, os, re, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from fill_tsv import ncells, nbytes, split_lines
from fix_pending import reflow, LEADCTL
from squeeze_km import stage1, stage2, stage3, ok
from km_overrides import MULTILINE, BY_ID

# (긴 말, 짧은 말) — 뜻이 같고 문맥을 안 가리는 것만
TERMS = [
    ("등장하는 적을 모두 쓰러뜨려라", "나오는 적을 모두 쳐라"),
    ("등장하는 적을 쓰러뜨려라", "나오는 적을 물리쳐라"),
    ("등장하는 적을 모두", "나오는 적을 모두"),
    ("등장하는", "나오는"),
    ("쓰러뜨려라", "물리쳐라"),
    ("쓰러뜨리고", "물리치고"),
    ("쓰러뜨릴", "물리칠"),
    ("데미지를 받지", "피해를 받지"),
    ("데미지를 입", "피해를 입"),
    ("데미지", "피해"),
    ("이 상황에서, ", "이 상황에서 "),
    ("이 조건 아래에서", "이 조건에서"),
    ("제한 시간 내에", "제한시간 안에"),
    ("스테이지", "무대"),
    ("리타이어", "탈락"),
    ("가운데,", "가운데"),
    ("것이었다", "것이다"),
    ("있었던", "있던"),
    ("하고 있다", "하고 있다"),
    # --- 더 줄여야 할 때 (긴 브리핑용). 뜻이 바뀌지 않는 선에서 ---
    ("그러나 ", "허나 "),
    ("하지만 ", "허나 "),
    ("그리고 ", "또 "),
    ("때문이다", "탓이다"),
    ("때문이었다", "탓이었다"),
    ("대전 상대", "상대"),
    ("되었다", "됐다"),
    ("하였다", "했다"),
    ("것이었다.", "것이다."),
    ("있었던 ", "있던 "),
    ("해야만 한다", "해야 한다"),
    ("수 있었다", "수 있다"),
    ("고 있었다", "고 있다"),
    ("무엇인가?", "무엇인가?"),
    ("이라고 한다", "이란다"),
    ("라고 한다", "란다"),
    ("에 대해서", "에 대해"),
    ("을 위해서", "을 위해"),
    ("때문에 ", "탓에 "),
    # 긴 브리핑을 더 줄여야 할 때 (시제·군더더기)
    ("있었다", "있다"),
    ("없었다", "없다"),
    ("하였", "했"),
    ("되어 ", "돼 "),
    ("에게서 ", "에게 "),
    ("으로부터 ", "에서 "),
    ("이라는 ", "라는 "),
    ("들이 ", "들 "),
    ("당신의 ", "그대 "),
    ("당신은 ", "그대는 "),
    ("당신을 ", "그대를 "),
    ("당신", "그대"),
]


# 예산·조판 안에 안 들어가 «손으로 줄인» 문구. 같은 문구가 여러 항목에 반복되므로
# 텍스트 단위로 적는다(예: 스테이지 이름 4종이 한 줄로 해결된다).
OVERRIDE = {
    "邪敎": "邪教",
    "터키의 지하미궁　～죽은 자의 방～": "터키 지하미궁　～죽은자의방～",
    "오스트라인스부르크 공성전 유적": "오스트라인스부르크 공성터",
    "고대 투기장 유적": "고대투기장터",
    "에이드리언 호와 해안 요새": "에이드리안호 해안요새",
    "에이드리안호와 해안 요새": "에이드리안호 해안요새",
    "검성의 석굴": "검성의석굴",
    "인도의 항구도시": "인도항구거리",
    "계속 움직이지 않으면 체력을 소모해, 파묻혀 버린다!":
        "달리지 않으면 체력을 잃고 파묻힌다!",
    "이 상황에서, 등장하는 괴물들을 쓰러뜨려라!":
        "이 상황에서 나오는 괴물들을 물리쳐라!",
    "이길 때마다 상금이 두 배가 된다. 자신의 역량을 가늠하며":
        "이길 때마다 상금이 두 배。역량을 가늠하며",
    "연이어 등장하는 적을 쓰러뜨리고, 상금을 획득하라!":
        "잇따라 나오는 적을 물리치고 상금을 얻어라!",
    "적에게 이길 때마다 상금이 두 배가 된다.": "이길 때마다 상금이 두 배가 된다.",
    "체력 바를 기준으로, 자신의 역량을 가늠하며,": "체력 바로 역량을 가늠하며,",
    "적과의 사이에 반발력이 있어 스테이지 끝에서": "적과 반발력이 있어 무대 끝에서",
    "버틸 수 없는 상황에서, 베어 날리는 위력이": "못 버틴다。베는 위력이",
    "버틸 수 없는 가운데, 베어 날리는 위력이": "못 버틴다。베는 위력이",
    "강해진 적을 쓰러뜨려라!": "강해진 적을 물리쳐라!",
    "강해진 적을 모두 쓰러뜨려라": "강해진 적을 모두 물리쳐라",
    "소울 차지 상태에서의 공격을 대전 상대에게 맞혀라!":
        "소울 차지 상태의 공격을 상대에게 맞혀라!",
}


def apply_override(kr):
    for a, b in MULTILINE.items():
        kr = kr.replace(a, b)
    for a, b in OVERRIDE.items():
        kr = kr.replace(a, b)
    return kr


def apply_terms(kr, need):
    """부족한 바이트(need)만큼만 줄인다."""
    cur = kr
    for a, b in TERMS:
        if nbytes(cur) <= nbytes(kr) - need:
            break
        if a in cur:
            cur = cur.replace(a, b)
    return cur


def squeeze(kr, bud, orig):
    cap = len(split_lines(orig)) if bud == 127 else None
    kr = apply_override(kr)
    base = [kr, stage1(kr)]
    base.append(stage2(base[-1]))
    base.append(stage3(base[-1]))
    for c in base:
        for v in (c, reflow(c, cap) or c):
            if ok(v, bud, orig):
                return v, False
    # 용어 축약 — 줄을 이어 붙인 형태에서 치환한 뒤 다시 흘린다
    for c in base:
        need = nbytes(c) - bud
        t = apply_terms(c, max(need, 1))
        for v in (t, reflow(t, cap) or t):
            if ok(v, bud, orig):
                return v, True
    return None, False


def main(apply_it=False):
    rows, order = {}, {}
    for p in sorted(glob.glob(os.path.join("my files", "sc_*.tsv"))):
        for l in list(io.open(p, encoding="utf-8"))[1:]:
            c = l.rstrip("\n").split("\t")
            rows[int(c[0])] = c
            order[int(c[0])] = p
    pend = [l.rstrip("\n").split("\t")
            for l in list(io.open(os.path.join("my files", "문제_미병합.tsv"),
                                  encoding="utf-8"))[1:]]
    fixed, termed, stuck = {}, 0, []
    for r in pend:
        if r[1] != "미션-브리핑" or not r[5].strip():
            continue
        rid, bud, orig, kr = int(r[0]), int(r[2]), r[4], r[5]
        if rid in BY_ID:
            kr = BY_ID[rid]
        got, used = squeeze(kr, bud, orig)
        if got is None:
            stuck.append((rid, r[3], kr))
        else:
            fixed[rid] = got
            termed += used
    print("해결 %d (그중 용어 축약 %d) / 남는 것 %d" % (len(fixed), termed, len(stuck)))
    for rid, why, kr in stuck[:20]:
        print("   id %d — %s | %s" % (rid, why, kr[:46]))
    if not apply_it:
        print("\n드라이런 — 쓰지 않았다. 적용하려면 --apply")
        return
    for rid, kr in fixed.items():
        rows[rid][7] = kr
    hdr = "id\tfile\toffset\tlen\tbudget\tgroup\torig\tkr\n"
    for p in sorted(set(order.values())):
        ids = [int(l.split("\t")[0]) for l in list(io.open(p, encoding="utf-8"))[1:]]
        io.open(p, "w", encoding="utf-8", newline="\n").writelines(
            [hdr] + ["\t".join(rows[i]) + "\n" for i in ids])
    print("적용 완료 — %d행" % len(fixed))


if __name__ == "__main__":
    main("--apply" in sys.argv)
