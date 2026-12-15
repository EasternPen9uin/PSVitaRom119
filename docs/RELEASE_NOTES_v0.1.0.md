# PSVitaRom119 v0.1.0 — Public preview

PS Vita 아카이브의 구조와 files.db 목록을 검사하고 수정본을 만드는 Windows GUI입니다.

- 한국어/English, 여러 파일 처리, 영어 진단 로그
- Vitamin 경고 및 파일명 표시
- 본편·패치·DLC 분리와 중첩 폴더 정리
- 가능한 경우 ZIP64 헤더 없이 ZIP32로 재작성
- 누락 파일은 생성하지 않고 해당 콘텐츠 수리 차단
- 제외 파일은 `[Extras].zip`에 보존

**다운로드:** `PSVitaRom119-v0.1.0-windows-x64.zip`을 압축 해제하고
`PSVitaRom119.exe`를 실행하세요. Python 설치는 필요 없습니다.
`LICENSE`, `THIRD_PARTY_NOTICES.md`, `licenses/`도 함께 보관하세요.

Windows 10/11 x64 대상입니다. 7z/RAR는 시스템 `tar.exe`가 해당 형식을
지원해야 합니다. RAR 실파일 통합 검증은 아직 수행하지 않았습니다.
ROM·펌웨어는 포함하지 않습니다. Vita3K 설치·실행 성공과 Vitamin 호환성은
보장하지 않습니다. 서명되지 않은 프리릴리즈입니다.

Application source: **MIT-0**. Bundled runtimes retain their own licenses.
See `SHA256SUMS.txt` to verify downloaded packages.

English: First Windows x64 preview with bilingual batch archive inspection,
Vitamin detection, content separation, files.db structural comparison and
ZIP32-preferred output. No decryption or missing-file reconstruction.
