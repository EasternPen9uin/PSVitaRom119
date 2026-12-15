# Contributing

Application code and original documentation contributions are accepted under
MIT-0, matching `LICENSE`. Third-party notices retain their original terms.

Use Python 3.12.2 x64 with Tk. Runtime code uses the standard library only.

```powershell
python -m unittest discover -s tests -v
python app.py --self-test build-smoke.json
```

For Windows packaging, install `requirements-build.txt` in a virtual environment
and run `python tools/release.py`. The release script checks dependency versions,
collects notices, tests, builds and smoke-tests the actual bundled EXE.

Use synthetic fixtures in public tests. Do not commit or upload ROMs, firmware,
game-derived binaries, decryption keys, personal settings or private logs.
Keep original inputs intact, never fabricate missing files, and report partial
results honestly. Do not label structural repair as verified emulator support.
