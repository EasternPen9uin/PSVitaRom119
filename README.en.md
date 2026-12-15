# PSVitaRom119

[한국어](README.md) · [Publishing guide (Korean)](docs/PUBLISHING.ko.md) · [MIT-0](LICENSE)

A Windows GUI for inspecting and repackaging **PS Vita** game archives.

Download the Windows x64 ZIP from GitHub Releases, extract it, and run
`PSVitaRom119.exe`. Python is not required. Keep the license and notice files
with the executable. Windows 10/11 x64 is the target; v0.1.0 is a public preview.

## Features

- Korean/English interface and English-only diagnostic reports.
- Multiple ZIP/VPK inputs; 7z/RAR conversion using existing Windows `tar.exe`.
- Archive signatures and PS Vita SFO metadata validation.
- Vitamin detection, warning before repackaging and `[Vitamin]` output names.
- Separate base, patch and DLC content; flatten nested content roots.
- Structural files.db v3/v4/v5 comparison and missing-directory restoration.
- Block affected content when files are missing or sizes are invalid.
- Optionally exclude files absent from files.db, preserving them in an Extras ZIP.
- Prefer ZIP32 whenever stored content fits; retain ZIP64 for larger content.
- Originals preserved; cancellation and collision-safe output names.

## Use

1. Add archives using **Add files**.
2. Choose **Inspect** and select a row to review findings.
3. Choose an output folder or save fixed copies beside originals.
4. Choose **Inspect & create fixed copies**.

`[Extras].zip` preserves excluded/non-game files and is **not** an installable
game archive. `logs/*.report.json` stores diagnostic messages in English with
original filenames escaped. Reports may contain local paths; redact them before
posting publicly. Settings are stored beside the executable.

Output uses ZIP Stored, so fixed archives may be larger than compressed inputs.
ZIP/VPK processing streams data; 7z/RAR processing also needs temporary extraction
space. The system tar must support the input format. Encrypted, multipart and
link-containing archives are unsupported. RAR has not had real-sample end-to-end
validation in this preview.

## Limits

No decryption, files.db signature verification, Vitamin-to-NoNpDrm conversion,
emulator modification, or reconstruction of missing game files. Structural
repair does not establish successful Vita3K installation or playability.
The executable is unsigned. No ROMs, patches, firmware, game licenses or keys
are provided. Public tests use generated synthetic bytes only.

## Development

Use the Windows x64 Python version in `.python-version`, including Tk.
Application runtime dependencies are from the standard library only.

```powershell
python -m unittest discover -s tests -v
python app.py --self-test build-smoke.json
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe tools/release.py
```

The release script checks pinned tool versions, runs tests, builds the EXE,
smoke-tests the actual bundle, and packages notices, source and SHA-256 checksums
under `dist/v0.1.0/`. Packages use an explicit source allowlist. GitHub Actions
tests push/PR changes and creates a draft prerelease for a matching version tag.

## License

Original application code and documentation: **MIT No Attribution (MIT-0)**.
Commercial use, modification, redistribution and closed-source derivatives are
permitted without requiring attribution for this application's own code.
Third-party runtime components keep their own terms. Distribute binary ZIPs with
`THIRD_PARTY_NOTICES.md` and `licenses/`; the entire bundled executable is not
relicensed as MIT-0. PyInstaller's bootloader exception permits this licensing.

Format references: [Vita3K](https://github.com/Vita3K/Vita3K) and
[psvpfsparser](https://github.com/Vita3K/psvpfsparser). Their C++ parser and emulator
code are not included or linked.
