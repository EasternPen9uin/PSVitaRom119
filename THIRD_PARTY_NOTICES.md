# Third-party notices

The PSVitaRom119 application source is licensed under MIT-0 (see `LICENSE`).
This does **not** relicense the Python interpreter, bundled libraries, build
tools, operating-system components, game files, or other third-party materials.
Keep this file and the `licenses/` directory with binary redistributions.

## Windows executable

| Component | Terms | Included notice |
|---|---|---|
| CPython 3.12.2 and standard library | PSF/Python license history and incorporated-software terms | `licenses/Python.txt` |
| Tcl/Tk 8.6.13 | Tcl/Tk permissive terms | `licenses/Python.txt`, `licenses/Tk.txt` |
| bzip2 1.0.8, libffi, libmpdec and other CPython components | Component terms | `licenses/Python.txt` |
| OpenSSL 3.0.13 / libcrypto | Apache-2.0 | `licenses/Apache-2.0.txt` and copyrights below |
| zlib 1.3.1 | Zlib | `licenses/zlib.txt` |
| XZ Utils 5.2.5 / liblzma library | Public-domain grant; toolchain terms can apply | `licenses/XZ-Utils.txt` |
| Microsoft VC runtime used by the official Windows Python build | Microsoft binary redistribution conditions, not MIT-0 | Windows-build section of `licenses/Python.txt` |
| PyInstaller 6.17.0 bootloader and loader | GPL-2.0-or-later with Bootloader-exception | `licenses/PyInstaller.txt` |
| PyInstaller runtime hooks | Apache-2.0 | `licenses/PyInstaller.txt` |

OpenSSL: Copyright (c) 1998-2024 The OpenSSL Project.
Copyright (c) 1995-1998 Eric A. Young, Tim J. Hudson.
https://github.com/openssl/openssl/tree/openssl-3.0.13

PyInstaller runtime hooks: Copyright (c) 2005-2023, PyInstaller Development Team.
PyInstaller is used without modifications. Its bootloader exception allows the
combined executable to be distributed under the application's chosen license,
subject to the separate terms of the other included components.
https://pyinstaller.org/en/v6.17.0/license.html

CPython and the libraries above are bundled without source modifications.
The Python `zipfile.ZIP64_LIMIT` value is adjusted in the application process;
this is an application runtime setting, not a modified Python distribution.
The build inventory (`build-info.json` in the binary ZIP) records actual versions
and bundled binary names. System UCRT/API-set DLLs are not redistributed.
Microsoft components remain subject to their original terms. Do not remove
their notices, imply Microsoft endorsement, or redistribute them for non-Microsoft
platforms or in malicious/deceptive/unlawful programs. These conditions apply
to those components, not to the independently licensed PSVitaRom119 source.

## Build tools and external tools

`requirements-build.txt` contains build tools only. They are not imported by the
application. No PyQt, PySide, 7-Zip, WinRAR or Vita3K code is bundled.

For 7z/RAR input the application invokes the user's existing Windows `tar.exe`
(libarchive). That executable is not distributed with this project; its own
license and supported archive formats apply.

The PS Vita structures and interoperability behavior were consulted in the
[Vita3K project](https://github.com/Vita3K/Vita3K) and
[psvpfsparser](https://github.com/Vita3K/psvpfsparser). This project does not
include or link their C++ parser, decryption engine or emulator. References
are acknowledgements of format documentation, not a claim to their work.

No ROMs, patches, firmware, licenses/keys from games, or game-derived test
fixtures are included. Unit-test fixtures are generated synthetic bytes.
