# SPDX-License-Identifier: MIT-0
"""Build verified release ZIPs from an explicit allowlist, never the workspace."""
from __future__ import annotations
import ast
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import ssl
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from version import __version__

SOURCE_FILES = (
    'app.py', 'core.py', 'version.py', 'PSVitaRom119.bat', 'PSVitaRom119.spec',
    'README.md', 'README.en.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md',
    'CHANGELOG.md', 'CONTRIBUTING.md', 'requirements-build.txt',
    '.python-version', '.gitignore', '.gitattributes',
)
SOURCE_TREES = ('.github', 'docs', 'licenses', 'packaging', 'tests', 'tools')

def source_files():
    paths = [ROOT / name for name in SOURCE_FILES]
    for name in SOURCE_TREES:
        for p in (ROOT / name).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:
                paths.append(p)
    if any(not p.is_file() or p.is_symlink() for p in paths):
        raise RuntimeError('Missing or symbolic-link source file')
    for p in paths:
        rel = p.relative_to(ROOT)
        if p.suffix.lower() in {'.exe','.dll','.zip','.7z','.rar','.vpk','.pkg','.bin','.rif','.pup','.pyc'}:
            raise RuntimeError(f'Binary/ROM file rejected from source package: {rel}')
        if p.stat().st_size > 1024 * 1024:
            raise RuntimeError(f'Unexpectedly large source file: {rel}')
    return sorted(set(paths))

def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def archive(path, members):
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, value in sorted(members.items()):
            z.writestr(name, value.read_bytes() if isinstance(value, Path) else value)
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise RuntimeError('Release archive CRC failure')

def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)

def inventory():
    toc = ast.literal_eval((ROOT / 'build/release/PSVitaRom119/Analysis-00.toc').read_text(encoding='utf-8'))
    binaries = []
    def visit(value):
        if isinstance(value, (tuple,list)):
            if len(value)==3 and isinstance(value[-1],str) and value[-1] in ('BINARY','EXTENSION'):
                # Do not publish absolute build-machine paths.
                name, source, kind = value
                if Path(name).name.lower().startswith('api-ms-win-') or Path(name).name.lower()=='ucrtbase.dll':
                    return
                binaries.append({'name':name,'kind':kind,'sha256':sha256(source)})
            else:
                for child in value: visit(child)
    visit(toc)
    return sorted(binaries, key=lambda item:item['name'])

def main():
    if os.name!='nt' or struct.calcsize('P')!=8:
        raise SystemExit('Windows x64 Python is required for the release build.')
    if sys.version_info[:3] != tuple(map(int,(ROOT/'.python-version').read_text().strip().split('.'))):
        raise SystemExit('Python version does not match .python-version')
    tag = os.environ.get('GITHUB_REF', '')
    if tag.startswith('refs/tags/') and tag != 'refs/tags/v'+__version__:
        raise SystemExit('Git tag and version.py do not match')
    file_version = (ROOT/'packaging/windows-version.txt').read_text()
    if f"StringStruct('ProductVersion', '{__version__}')" not in file_version:
        raise SystemExit('Windows file version does not match version.py')
    for line in (ROOT/'requirements-build.txt').read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            name, version = line.split(';')[0].strip().split('==')
            if importlib.metadata.version(name) != version:
                raise SystemExit(f'Build dependency version mismatch: {name}')
    run('tools/collect_licenses.py')
    run('-m','unittest','discover','-s','tests','-v')
    out = ROOT/'dist'/('v'+__version__)
    out.mkdir(parents=True,exist_ok=True)
    run('-m','PyInstaller','--noconfirm','--clean','--log-level','WARN',
        '--distpath','build/release-bin','--workpath','build/release','PSVitaRom119.spec')
    exe = ROOT/'build/release-bin/PSVitaRom119.exe'
    with tempfile.TemporaryDirectory(prefix='psv119-smoke-') as tmp:
        result = Path(tmp)/'result.json'
        proc = subprocess.Popen([str(exe),'--self-test',str(result)],cwd=tmp)
        try:
            code = proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill();proc.wait();raise RuntimeError('Bundled GUI smoke test timed out')
        if code or not result.is_file() or json.loads(result.read_text()).get('version')!=__version__:
            raise RuntimeError('Bundled executable smoke test failed')
    source = source_files()
    manifest = {
        'application':'PSVitaRom119','version':__version__,'application_license':'MIT-0',
        'python':platform.python_version(),'platform':'windows-x64',
        'pyinstaller':importlib.metadata.version('pyinstaller'),'openssl':ssl.OPENSSL_VERSION,
        'exe_sha256':sha256(exe),'bundled_gui_smoke_test':'PASS',
        'source_files':{str(p.relative_to(ROOT).as_posix()):sha256(p) for p in source},
        'bundled_binaries':inventory(),
    }
    # No standalone EXE asset: licenses and notices travel in the binary ZIP.
    binary_name=f'PSVitaRom119-v{__version__}-windows-x64.zip'
    members={'PSVitaRom119.exe':exe,'build-info.json':json.dumps(manifest,indent=2).encode()}
    for name in ('LICENSE','THIRD_PARTY_NOTICES.md','README.md','README.en.md','CHANGELOG.md'):
        members[name]=ROOT/name
    for p in (ROOT/'licenses').glob('*.txt'):members['licenses/'+p.name]=p
    archive(out/binary_name,members)
    prefix=f'PSVitaRom119-{__version__}/'
    archive(out/f'PSVitaRom119-v{__version__}-source.zip',
            {prefix+p.relative_to(ROOT).as_posix():p for p in source})
    assets=sorted(out.glob('*.zip'))
    sums=''.join(f'{sha256(p)}  {p.name}\n' for p in assets)
    (out/'SHA256SUMS.txt').write_text(sums,encoding='ascii')
    (out/'build-info.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(f'Release packages ready: {out}')
    print(sums)

if __name__=='__main__':
    main()
