# SPDX-License-Identifier: MIT-0
"""Refresh exact runtime/build-tool notices from the pinned Windows build env."""
from pathlib import Path
import importlib.metadata
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]

def main():
    expected = tuple(map(int, (ROOT / '.python-version').read_text().strip().split('.')))
    if sys.version_info[:3] != expected:
        raise SystemExit(f'Use Python {expected}; review dependency notices before upgrading.')
    target = ROOT / 'licenses'
    target.mkdir(exist_ok=True)
    base = Path(sys.base_prefix)
    shutil.copyfile(base / 'LICENSE.txt', target / 'Python.txt')
    shutil.copyfile(base / 'tcl/tk8.6/license.terms', target / 'Tk.txt')
    dist = importlib.metadata.distribution('pyinstaller')
    candidates = [dist.locate_file(f) for f in dist.files or [] if str(f).endswith('licenses/COPYING.txt')]
    if len(candidates) != 1:
        raise SystemExit('Cannot locate PyInstaller COPYING.txt')
    shutil.copyfile(candidates[0], target / 'PyInstaller.txt')
    text = Path(candidates[0]).read_text(encoding='utf-8')
    match = re.search(r'(?ms)^ *Apache License\n *Version 2\.0, January 2004.*\Z', text)
    if not match:
        raise SystemExit('Cannot locate complete Apache-2.0 license')
    (target / 'Apache-2.0.txt').write_text(match.group(0), encoding='utf-8')
    print('Collected Python, Tcl/Tk, PyInstaller and Apache-2.0 notices.')

if __name__ == '__main__':
    main()
