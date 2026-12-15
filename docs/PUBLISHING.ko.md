# GitHub에 첫 버전 올리기

준비된 버전은 **v0.1.0**, 라이선스는 앱 자체 코드 기준 **MIT-0**입니다.
아직 원격 저장소 생성·push·릴리즈 공개는 수행하지 않았습니다.

## 1. 빈 GitHub 저장소 만들기

GitHub에서 **New repository** → 이름 `PSVitaRom119` → Public 선택 → Create repository.
이미 LICENSE·README가 있으므로 GitHub의 README/라이선스/.gitignore 자동 생성은 선택하지 마세요.
저장소 주소는 `https://github.com/내아이디/PSVitaRom119.git` 형태입니다.

## 2. 소스 올리기

권장: `dist/v0.1.0/PSVitaRom119-v0.1.0-source.zip`을 새 폴더에 풀고,
그 안의 `app.py`, `LICENSE`, `.github` 등이 있는 폴더에서 PowerShell을 엽니다.
`.github`와 `.gitignore` 같은 점으로 시작하는 파일도 반드시 포함하세요.

```powershell
git init -b main
git add .
git status --short
git commit -m "Prepare PSVitaRom119 v0.1.0 preview"
git remote add origin https://github.com/내아이디/PSVitaRom119.git
git push -u origin main
```

`내아이디`를 본인 GitHub 아이디로 바꿉니다. GitHub 로그인 요청이 나오면 본인이 로그인합니다.
Git 이름/이메일을 설정하라는 메시지가 나오면 해당 저장소에서 다음을 실행하고 commit을 다시 합니다.

```powershell
git config user.name "내 표시 이름"
git config user.email "GitHub에 등록한 이메일 또는 GitHub noreply 이메일"
```

원래 작업 폴더에서 직접 올려도 되지만, **Roms / vita3k / VitaFirmware / validation /
logs / Fixed / settings.json / EXE / ZIP은 commit 대상이 아니어야 합니다.**
이들은 `.gitignore`에서 제외합니다. 릴리즈 ZIP·EXE를 소스 저장소에 넣지 마세요.

## 3. 자동 릴리즈 초안 만들기

main push 후 GitHub **Actions → Test**가 통과했는지 확인합니다.
다음 명령으로 첫 버전 태그를 올립니다.

```powershell
git tag v0.1.0
git push origin v0.1.0
```

**Actions → Build release**가 테스트, Windows 빌드, 실제 EXE GUI 자체 검사,
소스/배포 ZIP 생성과 SHA-256 계산을 수행합니다. 성공하면 **Releases**에
`PSVitaRom119 v0.1.0` **Draft / Pre-release**가 생깁니다.

초안의 설명·첨부파일을 확인하고 **Publish release**를 누르면 공개됩니다.
기본 `GITHUB_TOKEN`을 사용하므로 개인 토큰을 코드에 넣을 필요가 없습니다.
조직 정책 때문에 작업이 차단되면 저장소/조직의 Actions 허용 정책을 확인하세요.

## 4. 이미 만든 로컬 ZIP으로 수동 배포하기

자동 빌드 대신 배포하려면 위 소스 push까지 마친 뒤 GitHub **Releases →
Draft a new release**에서 태그 `v0.1.0`, 대상 `main`을 선택합니다.
`docs/RELEASE_NOTES_v0.1.0.md` 내용을 설명에 붙여넣고 아래 파일을 첨부합니다.

- `dist/v0.1.0/PSVitaRom119-v0.1.0-windows-x64.zip`
- `dist/v0.1.0/PSVitaRom119-v0.1.0-source.zip`
- `dist/v0.1.0/SHA256SUMS.txt`
- `dist/v0.1.0/build-info.json`

**Set as a pre-release**를 선택하고 Publish release를 누릅니다.
이 방법을 쓰는 경우 명령으로 태그를 별도 push하지 않아도 됩니다. 자동/수동 중 한 방법을 쓰세요.
EXE만 단독 첨부하지 말고 라이선스 고지가 들어 있는 Windows ZIP을 배포하세요.

## 다음 버전

1. `version.py`, `packaging/windows-version.txt`, CHANGELOG와 릴리즈 노트를 갱신합니다.
2. `docs/RELEASE_NOTES_v새버전.md`를 만듭니다.
3. `python tools/release.py`로 로컬 검증 후 소스를 commit/push합니다.
4. `git tag v새버전`, `git push origin v새버전` 후 만들어진 초안을 공개합니다.

Python/라이브러리를 변경한다면 `.python-version`, 고정된 빌드 의존성과
`THIRD_PARTY_NOTICES.md`를 함께 검토합니다. 앱 라이선스는 MIT-0여도
제3자 런타임의 라이선스 고지는 원래 조건대로 유지해야 합니다.
