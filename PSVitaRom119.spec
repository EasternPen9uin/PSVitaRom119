# SPDX-License-Identifier: MIT-0
from pathlib import Path

ROOT = Path(SPECPATH)
a = Analysis(
    [str(ROOT / 'app.py')],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / 'LICENSE'), '.'),
           (str(ROOT / 'THIRD_PARTY_NOTICES.md'), '.'),
           (str(ROOT / 'licenses'), 'licenses')],
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[],
    noarchive=False, optimize=0,
)
# Windows 10/11 already provide UCRT and API-set DLLs. Avoid collecting copies
# from unrelated directories on the build machine. Keep Python's VC runtime.
a.binaries = [entry for entry in a.binaries
              if not (Path(entry[0]).name.lower().startswith('api-ms-win-')
                      or Path(entry[0]).name.lower() == 'ucrtbase.dll')]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='PSVitaRom119', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    version=str(ROOT / 'packaging' / 'windows-version.txt'),
    disable_windowed_traceback=False,
)
