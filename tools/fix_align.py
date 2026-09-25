"""고정 위치 UI 줄의 «칸 수»를 원문과 맞춘다.

아이콘·하이라이트·표 열이 고정 좌표에 그려지므로 **각 토막의 시작 칸**이 원문과 같아야 한다.
전체 길이가 아니라 «경계 위치»가 기준이다.
"""
import io, os, sys, glob

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
from fill_tsv import ncells

FIX = {
    # 탭 — 원문이 «한 글자씩» 11칸이다. 한글도 한 음절로.
    "4877": "Ａ　Ｂ　Ｋ　달　잡　특",
    # 범례 — 둘째 토막이 10번째 칸에서 시작해야 한다
    "4876": "홀드입력　　　　　　슬라이드입력",
    "9008": "홀드입력　　　　  방향버튼 뉴트럴",
    "9007": "채찍상태로            달리는중",
    "2086": "   뒤로    → Ｂ버튼　　　　",
    # 기술 조건 열 — 원문과 같은 칸에서 끊겨야 한다
    "2287": "이아이자세중　　",
    "2290": "이아이자세중　　　　 (조금 짧게 최대)",
    "2293": "이아이자세중　　　　 (조금 길게)",
    "4399": "웅크린자세　　　　　 (살짝 홀드)",
    "4402": "웅크린자세　　　　　 (최대 홀드)",
    "4405": "웅크린자세　　　　　 중에 방향버튼",
    "4408": "웅크린자세　　　　　 중에 버튼 떼기",
    "4533": "방향달리기중　　　　 중에 방향버튼",
    "4534": "방향달리기중　　　　 중에 버튼 떼기",
    "5025": "예…     아니요…",
}


def main(apply_it=False):
    files = sorted(glob.glob(os.path.join("my files", "sc_*.tsv")))
    rows = {p: [l.rstrip("\n").split("\t") for l in io.open(p, encoding="utf-8")]
            for p in files}
    n = 0
    for p in files:
        for c in rows[p][1:]:
            if c[0] not in FIX:
                continue
            new = FIX[c[0]]
            print("id%-5s %2d칸(원문) : %-24r → %-24r %d칸" % (
                c[0], ncells(c[6]), c[7][:24], new[:24], ncells(new)))
            c[7] = new; n += 1
    if not apply_it:
        print("\n드라이런 — 쓰지 않았다. 적용하려면 --apply")
        return
    for p in files:
        io.open(p, "w", encoding="utf-8", newline="\n").writelines(
            ["\t".join(c) + "\n" for c in rows[p]])
    print("적용 %d행" % n)


if __name__ == "__main__":
    main("--apply" in sys.argv)
