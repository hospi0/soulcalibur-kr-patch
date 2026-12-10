# 빌드 파이프라인 (v0.9)

```
my files/sc_*.tsv            번역표 (단일 기준)
        │
        ├─ tools/validate_tsv.py     검사 → my files/문제_미병합.tsv
        │
        ▼
tools/build_all.py           폰트 + 텍스트 → work/build/{4파일}
        │
        ▼
tools/patch_disc.py --write  바깥 Track3 제자리 적용 (EDC/ECC 재계산)
        │
        ▼
xdelta                       patch/soulcalibur_kr_v0.9.xdelta
```

## 1. 슬롯 배정 (`tools/krmap.py`)

원문 글리프를 하나도 지우지 않기 위해 **원문이 쓰지 않는 칸**에만 한글을 넣는다.

```
jis > 0x2840 :  idx = 690 + ((jis-0x3021)>>8)*94 + ((jis-0x3021)&0xFF)
jis <= 0x2840:  idx =       ((jis-0x2121)>>8)*94 + ((jis-0x2121)&0xFF)
```
★★분기값은 **`0x2840`**(구 8 ten 32). `0x3021` 로 잡으면
`0x2840 < jis < 0x3021`(미사용 구 8~15)에서 **뺄셈이 언더플로**해 폰트 밖을 읽는다 →
화면에 노이즈. 그 구간은 슬롯으로 쓸 수 없다.

예약(=쓰면 안 되는 칸)은 **구간 안의 모든 «문자열다운» NUL 청크**에서 모은다.
번역 모집단만 보면 추출기가 걸러낸 줄의 한자가 덮인다.
현재 예약 2,039코드 / 빈 슬롯 5,230칸 / 필요 1,002자.

## 2. 폰트 (`build_all.build_font`)

`Galmuri14.bdf` **BDF 직독** 14×14 → 24×18 셀의 (3,1). 압축은 `sclz.compress`.
결과 218,298 B (원본 233,747 B) — 여유 안.

## 3. 1ST_READ 재배치 (`build_all.build_1st_read`)

개별 문자열 예산에 눌리지 않게 **run 단위로 다시 깐다.**

- **run** = 사이에 NUL 말고 다른 데이터가 없는 연속 항목. run 안은 통째로 다시 써도 안전.
- run 에 안 들어가면 **다른 run 의 남는 자리**로 옮긴다(first-fit).
- 옮긴 문자열을 가리키는 **모든 u32 포인터를 갱신**한다.
- ★**참조를 못 찾은 항목은 «고정»** — 옮기면 그것을 읽는 다른 경로가 깨진다.
  고정 항목은 run 을 끊고, 번역이 제 자리보다 길면 원문을 유지한다(경고).
- ⛔**항목 «중간»을 가리키는 포인터가 있으면 빌드 중단** — 항목 시작이 틀렸다는 뜻.

현재 run 914개 / 옮긴 문자열 4,113개 / 되읽기 검증 4,963 = 4,963.

## 4. 검증

| 검사 | 도구 |
|---|---|
| 표 무결성(예산·글리프 도달·제어코드 색·22칸) | `validate_tsv.py` |
| 글자가 실제로 그려지는가 (게임 경로로) | `check_chars.py` |
| 고정 좌표 UI 줄의 칸 맞춤 | `check_align.py` |
| 추출기가 놓친 문자열 | `find_missed.py` |
| 빌드 되읽기 + run 밖 바이트 무변경 | `build_all.py` 내장 |
| 빌드 바이트를 게임 경로로 렌더 | `verify_build.py` |
| MODE1 EDC/ECC (원본 섹터 404개 자기검산) | `cdsector.py` |

## 5. 디스크 적용 (`tools/patch_disc.py`)

- 대상: 바깥 `Soulcalibur (Japan) (Track 3).bin` **제자리**
- 비교 기준은 «지금 디스크에 든 것» — 재패치 때 불필요해진 섹터도 되돌아간다
- 파일 크기 무변경이라 ISO 디렉터리·LBA 를 안 건드린다
- 섹터마다 user data 교체 + **EDC/P/Q 재계산**

## 2026-12-10 갱신 (v0.96 해시만 갱신)

- 하스피 스샷(갤러리 «No.018「2nd マキシ」» 일본어) → 갤러리 «항목명» 26개가 표에 없었다(짧은 이름이 추출 거름에 걸림).
  `tools/add_missed3.py` = `kgallery.parse` 로 레코드 이름 전부와 표 대조 → 일본어 21개 추가(work/tr_extra/sc_22.tsv, id 9601~). 영문 5개는 캡션처럼 영문 유지.
- ⛔`my files` 는 사용자 폴더 — 내가 만든 표는 `work/tr_extra/`, 검사 보고는 `work/문제_미병합.tsv`. build_all·validate_tsv·check_chars·check_align 이 둘 다 읽음.
- 원본 = `D:\hospi\My Documents\한글패치\DC\dc\Soulcalibur (Japan)`(읽기만, md5 92af6689…). F: 일본판 bin 폴더 없음 → 패치는 `work/disc/` 사본에 적용.
- 빌드 → patch_disc → 트랙 3 md5 ea95769a7660fe01c50b22c6d3404edf · `tools/make_dist.py`(스내처 것 옮김) → dist/Soulcalibur_KR_v0.96.zip(630B70F1…).
  GitHub 공개 릴리즈 v0.96 은 그대로, 새 묶음은 «초안(비공개)» 릴리즈 v0.96-2.
