# PSVitaRom119

[English](README.en.md) · [릴리즈/배포 방법](docs/PUBLISHING.ko.md) · [MIT-0](LICENSE)

Windows용 PS Vita 아카이브 검사·수리 GUI입니다.

## 실행

GitHub Releases의 `PSVitaRom119-v0.1.0-windows-x64.zip`을 압축 해제하고
`PSVitaRom119.exe`를 실행하세요. Python 설치 없이 실행됩니다. Windows 10/11 x64 대상이며,
실행 파일과 함께 제공되는 라이선스·고지 파일도 보관하세요. 첫 버전은 프리릴리즈입니다.
소스로 실행하려면 Python 3.12와 Tkinter 환경에서 `python app.py` 또는 `PSVitaRom119.bat`를 사용하세요. 별도 Python 패키지는 필요 없습니다.

1. **파일 추가**로 ZIP/VPK/7z/RAR 여러 개를 선택합니다.
2. **검사하기**로 콘텐츠와 문제 목록을 확인합니다. 행을 클릭하면 상세 결과가 나옵니다.
3. 저장 폴더를 선택하거나 **원본 파일 옆에 [Fixed] 수정본 저장**을 체크합니다.
4. **검사 후 수정본 만들기**를 누릅니다. Vitamin이 발견되면 저장 전에 경고합니다.

오른쪽 위에서 한국어/English를 전환할 수 있습니다. 설정은 `settings.json`에 저장됩니다. 작업은 백그라운드에서 실행되고 취소할 수 있습니다. 기존 출력 파일이 있으면 번호를 붙여 보존합니다.

## 검사·수리 동작

- 확장자 대신 실제 파일 시그니처로 ZIP, 7z, RAR를 구분합니다. 암호화 아카이브는 지원하지 않습니다.
- `sce_sys/param.sfo`의 형식, TITLE_ID, CATEGORY로 PS Vita 본편(`gd`), 패치(`gp`), DLC(`ac`)를 구분합니다. appmeta의 SFO는 게임으로 취급하지 않습니다.
- `sce_module/steroid.suprx`를 찾으면 Vitamin으로 경고하고 수정본 이름에 `[Vitamin]`을 붙입니다. 해당 모듈은 제거하지 않습니다. NoNpDrm 변환, DRM 복호화, Vita3K 수정은 수행하지 않습니다.
- 중첩된 게임 루트를 찾아 ZIP 최상위에 `eboot.bin`, `sce_sys` 등이 오도록 정리하고 본편·패치·DLC를 별도 ZIP으로 저장합니다. 패치만 있는 입력은 본편 없음으로 표시합니다.
- files.db v3/v4/v5의 페이지·레코드·부모 디렉터리 관계를 읽어 파일 경로, 크기와 디렉터리를 대조합니다. PFS 파일의 32 KiB 섹터 패딩을 허용합니다. DB의 암호학적 서명이나 복호화 성공은 검증하지 않습니다.
- DB에 명시된 디렉터리가 없으면 수정본에 디렉터리 항목을 복원합니다. **파일이 누락되거나 크기가 잘못되면 해당 콘텐츠의 출력을 차단합니다. DB나 파일 내용을 조작하지 않습니다.**
- 기본으로 DB에 없는 파일·폴더를 게임 수정본에서 제외합니다. 제외한 파일과 게임 루트 밖의 기타 파일은 `[Extras].zip`으로 따로 보존합니다. 이 ZIP은 설치용이 아닙니다. `sce_pfs`와 `sce_sys/package`의 메타데이터·라이선스 파일은 DB 외 파일로 제거하지 않습니다.
- **ZIP32의 용량·항목 수 제한 안에 들어가면 ZIP64 헤더 없는 ZIP32를 생성합니다.** 제한을 넘으면 ZIP64를 유지하고 경고합니다. 입력 ZIP64 자체를 손상으로 단정하지 않습니다. 출력은 예측 가능한 ZIP32 판정을 위해 ZIP Stored(무압축) 방식으로 작성하므로 입력보다 커질 수 있습니다.
- 수정본 생성 과정에서 원본 항목을 끝까지 읽어 CRC를 검사합니다. 쓰기는 임시 파일에 수행하고 완료 시 최종 이름으로 바꿉니다. 취소·실패한 미완성 ZIP은 제거하고, 앞서 완료한 수정본은 유지합니다.

7z/RAR는 Windows의 `tar.exe`(libarchive)로 임시 폴더에 실제 압축 해제 후 ZIP으로 재작성합니다. 시스템 tar가 해당 형식을 지원해야 하며, 임시 공간이 추가로 필요합니다. 링크·경로 탈출·중복 경로 등은 거부합니다. 다중 볼륨/암호화 아카이브는 지원 범위가 아닙니다. ZIP/VPK는 전체 임시 압축 해제 없이 스트리밍합니다.

검사 결과와 실패 진단은 `logs/*.report.json`에 **영어**로 저장됩니다. 원래 파일명은 JSON 유니코드 이스케이프로 기록됩니다. GUI의 진단 로그 탭도 영어 전용입니다. 빠른 검사는 메타데이터와 목록 검사이며, 전체 CRC 읽기는 수정본 생성 시 수행합니다.

## 검증 범위와 제한

합성 데이터 기반 단위 테스트와 로컬 아카이브의 CRC·구조 검사를 수행했습니다.
실제 게임 파일로 ZIP64를 강제한 뒤 ZIP32로 변환하는 검증도 수행했습니다.
그 게임 파일이나 테스트 산출물은 배포하지 않습니다.

DB 외 파일과 다른 콘텐츠의 누락 파일 이름이 같아도 내용을 추측하여 이동하거나 복제하지 않습니다.
설치 실패 원인이 모두 제거됐다고 판단하지 않으며 실제 Vita3K 설치·게임 실행은 별도 확인이 필요합니다.
RAR 실파일 통합 검증은 아직 수행하지 않았습니다. 시스템 tar의 형식 지원에 따라 동작이 달라집니다.
암호화/분할 볼륨 아카이브는 지원하지 않습니다. Windows 실행 파일은 서명되지 않았습니다.

이 저장소와 릴리즈에는 ROM, 패치, 펌웨어, 게임 라이선스/키가 포함되지 않습니다.

## 개발·검증

```powershell
python -m unittest discover -s tests -v
python app.py --self-test build-smoke.json

# Windows x64 배포 ZIP 생성
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe tools/release.py
```

`core.py`는 검사·수리 엔진, `app.py`는 GUI입니다. 단위 테스트는 Vitamin 표시, 강제 ZIP64 → ZIP32, 누락·크기 오류 차단, 빈 폴더 복원, DB 외 파일 보존, 잘못된 경로 거부, 취소, 원본·기존 수정본 보존을 검증합니다. 통합 검증은 제공 샘플을 실제로 재작성하고 모든 출력 항목의 CRC를 읽어 검사합니다.

빌드 환경은 `.python-version`과 `requirements-build.txt`에 고정되어 있습니다.
`dist/v0.1.0/`에 Windows 배포 ZIP, 소스 ZIP, SHA-256 목록과 빌드 정보가 생성됩니다.
소스 ZIP은 허용된 파일 목록으로만 만들어 로컬 ROM·설정·로그를 제외합니다.
GitHub Actions는 push/PR에서 테스트하고, `v0.1.0` 태그 push 시 빌드 후 릴리즈 초안을 만듭니다.

## 라이선스

앱 자체 코드·문서는 **MIT-0(MIT No Attribution)**입니다. 상업적 이용, 수정,
재배포, 비공개 파생물 제작을 허용하며 앱 코드 자체의 고지 보존 의무도 없습니다.
포함된 Python·Tcl/Tk·기타 런타임은 각각의 원래 조건을 유지합니다.
EXE를 재배포할 때는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)와 `licenses/`를 함께 보관하세요.
PyInstaller의 부트로더 예외 때문에 앱 코드를 GPL로 배포할 필요는 없습니다.

참고한 형식과 동작: [Vita3K 설치 안내](https://vita3k.org/quickstart), [Vita3K Vitamin 검사](https://github.com/Vita3K/Vita3K/blob/master/vita3k/interface.cpp), [files.db 구조](https://github.com/Vita3K/psvpfsparser/blob/master/FilesDbParser.h), [PFS 파일 대조 동작](https://github.com/Vita3K/psvpfsparser/blob/master/FilesDbParser.cpp). 이 프로토타입은 해당 C++ 파서를 포함하거나 복호화 기능을 사용하지 않습니다.
