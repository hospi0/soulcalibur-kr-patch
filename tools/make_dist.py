# -*- coding: utf-8 -*-
r"""배포 묶음 — dist/<NAME>/ : 트랙 3 xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949)
  (스내처 tools/make_dist.py 를 옮김, 2026-12-10) · 바뀌는 트랙 = 트랙 3 만.
  검증: 원본 트랙 3 → xdelta 적용 → md5 = 빌드(work/disc) 트랙 3 md5. readme «패치md5» = 결과 트랙 md5.
  python tools/make_dist.py · readme 본문 = tools/dist_readme.txt"""
import hashlib, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

VER = 'v0.97'   # 12-11 하스피 «0.01씩 높여»   # 규칙: 같은 버전 안 내용 변경은 해시만 갱신
XDELTA = r'C:\claude\utils\xdelta.exe'
SRC = r'D:\hospi\My Documents\한글패치\DC\dc\Soulcalibur (Japan)\Soulcalibur (Japan) (Track 3).bin'   # 원본(읽기만)
OUT = os.path.join(ROOT, 'work', 'disc', 'Soulcalibur (Japan) (Track 3).bin')   # patch_disc.py 결과
INSTALLED = r'F:\hospi\roms\dc roms\Soulcalibur (Japan)\Soulcalibur (Japan) (Track 3).bin'   # 12-11 F: 원래 폴더 bin
NAME = 'Soulcalibur_KR_' + VER
TITLE = '소울칼리버 (드림캐스트 일본판) 한글 패치 ' + VER


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest().upper()


README = open(os.path.join(HERE, 'dist_readme.txt'), encoding='utf-8').read()
BAT = r"""@echo off
chcp 949 >nul
set "XD=%~dp0xdelta.exe"
set OK=0
if exist "%~dp0{bin}" (
  "%XD%" -d -f -s "%~dp0{bin}" "%~dp0{patch}" "%~dp0{kbin}"
  if errorlevel 1 (
    echo   [오류] 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else (
    echo   완료: "{kbin}"
    set OK=1
  )
)
if "%OK%"=="0" echo   [오류] 원본 트랙 3 파일을 이 폴더에 넣어 주세요 - readme 참고.
pause
"""


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = os.path.join(ROOT, 'dist', NAME)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    b = os.path.basename(SRC)
    patch = NAME + '_Track03.xdelta'; pp = os.path.join(d, patch)
    subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', SRC, OUT, pp], check=True)
    chk = os.path.join(d, '_check.bin')
    subprocess.run([XDELTA, '-d', '-f', '-s', SRC, pp, chk], check=True)
    o, want, got = md5(SRC), md5(OUT), md5(chk)
    os.remove(chk)
    assert got == want, ('패치 적용 결과가 빌드와 다름', got, want)
    if INSTALLED:
        assert md5(INSTALLED) == want, ('F: 설치본과 빌드가 다름', INSTALLED)
    print('트랙 3 원본md5 %s → 패치md5 %s · %s %d B' % (o, want, patch, os.path.getsize(pp)), flush=True)
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    readme = README.format(title=TITLE, line='=' * 60, name=NAME, bin=b, o=o, d=want)
    assert ('패치md5 : ' + want) in readme and md5(pp) not in readme
    open(os.path.join(d, 'readme.txt'), 'wb').write(readme.replace('\n', '\r\n').encode('cp949'))
    open(os.path.join(d, '한글패치_적용.bat'), 'wb').write(BAT.format(bin=b, patch=patch, kbin=b[:-4] + ' [KR].bin').replace('\n', '\r\n').encode('cp949'))
    z = os.path.join(ROOT, 'dist', NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(d)):
            zf.write(os.path.join(d, f), NAME + '/' + f)
    print('✅', d)
    for f in sorted(os.listdir(d)):
        print('  %-56s %12d' % (f, os.path.getsize(os.path.join(d, f))))
    print('  zip %s %d B · md5 %s' % (os.path.basename(z), os.path.getsize(z), md5(z)))


if __name__ == '__main__':
    main()
