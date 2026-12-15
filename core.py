"""Non-destructive PS Vita archive inspection and repackaging. No decryption."""
from __future__ import annotations
import contextlib, dataclasses, json, os, re, shutil, struct, subprocess, tempfile, threading, zipfile
from pathlib import Path, PurePosixPath

# Python defaults to a conservative 2 GiB boundary. ZIP32's fields are unsigned 32-bit.
zipfile.ZIP64_LIMIT = 0xffffffff - 1

class RepairError(Exception): pass
class Cancelled(RepairError): pass

def safe_name(name):
    name = name.replace('\\', '/')
    parts = name.rstrip('/').split('/')
    if not name or name.startswith('/') or any(p in ('', '.', '..') or any(c in p for c in ':\x00<>"|?*') or p.endswith((' ','.')) or re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?',p,re.I) for p in parts):
        raise RepairError('Unsafe archive path: ' + repr(name))
    return name

def read_small(z, info, limit=16*1024*1024):
    if info.file_size > limit: raise RepairError('Metadata exceeds size limit: ' + info.filename)
    return z.read(info)

def parse_sfo(data):
    if len(data) < 20 or data[:4] != b'\x00PSF': raise RepairError('Invalid param.sfo signature')
    _, _, keys, values, count = struct.unpack_from('<5I', data)
    if count > 4096 or 20 + 16*count > len(data): raise RepairError('Invalid SFO index')
    result = {}
    for i in range(count):
        key, fmt, size, maximum, offset = struct.unpack_from('<HHIII', data, 20+i*16)
        start = keys+key
        end = data.find(b'\0', start)
        if start >= len(data) or end < start or values+offset+size > len(data): raise RepairError('Invalid SFO bounds')
        name = data[start:end].decode('utf-8', 'strict')
        raw = data[values+offset:values+offset+size]
        result[name] = struct.unpack('<I', raw)[0] if fmt == 0x404 and size == 4 else raw.rstrip(b'\0').decode('utf-8', 'replace')
    return result

def parse_files_db(data):
    """Read structural records only. Cryptographic authenticity is not verified."""
    if len(data) < 1024 or data[:8] != b'SCENGPFS': raise RepairError('Invalid files.db signature')
    version = struct.unpack_from('<I', data, 8)[0]
    page, order = struct.unpack_from('<II', data, 16)
    tail = struct.unpack_from('<Q', data, 40)[0]
    if version not in (3,4,5) or page != 1024 or order != 10 or tail != len(data)-1024 or tail % 1024:
        raise RepairError('Unsupported or truncated files.db layout')
    records = {}; dirs = {}
    for base in range(1024, len(data), 1024):
        parent_page, typ, count, pad = struct.unpack_from('<4I', data, base)
        if typ not in (0,1) or count > 9 or pad: raise RepairError('Invalid files.db page')
        for i in range(count):
            parent = struct.unpack_from('<I', data, base+16+i*72)[0]
            raw = data[base+20+i*72:base+88+i*72]
            name = raw.split(b'\0',1)[0].decode('utf-8', 'strict')
            if '/' in name or '\\' in name: raise RepairError('Invalid files.db component')
            safe_name(name)
            idx, attr, pad0, size, pad1 = struct.unpack_from('<IHHII', data, base+664+i*16)
            if attr not in (0,1,0x8000,0x8006,0x4006,6,0x4007,7,0x9004) or pad0 or pad1:
                raise RepairError('Invalid files.db record')
            if attr == 0 and size == 0: continue
            if idx == 0xffffffff or idx in records: raise RepairError('Duplicate or invalid files.db index')
            rec = (parent, name, bool(attr & 0x8000), size)
            records[idx] = rec
            if rec[2]: dirs[idx] = rec
    def path_for(idx):
        parent, name, isdir, size = records[idx]; parts = [name]; seen = {idx}
        while parent:
            if parent in seen or parent not in dirs: raise RepairError('Broken files.db directory graph')
            seen.add(parent); parent, name, _, _ = dirs[parent]; parts.append(name)
        return '/'.join(reversed(parts))
    files = {}; directories = set(); seen = set()
    for idx, (_, _, isdir, size) in records.items():
        name = path_for(idx)
        if name.casefold() in seen: raise RepairError('Ambiguous files.db path')
        seen.add(name.casefold())
        if isdir: directories.add(name)
        else: files[name] = size
    return files, directories

def excluded(path):
    p = path.casefold()
    return p == 'sce_pfs' or p.startswith('sce_pfs/') or p == 'sce_sys/package' or p.startswith('sce_sys/package/')

@dataclasses.dataclass
class Content:
    root: str
    title_id: str
    title: str
    kind: str
    vitamin: bool = False
    members: dict = dataclasses.field(default_factory=dict)
    missing: list = dataclasses.field(default_factory=list)
    extra: list = dataclasses.field(default_factory=list)
    extra_dirs: list = dataclasses.field(default_factory=list)
    restore_dirs: list = dataclasses.field(default_factory=list)
    size_errors: list = dataclasses.field(default_factory=list)
    warnings: list = dataclasses.field(default_factory=list)
    errors: list = dataclasses.field(default_factory=list)
    db_checked: bool = False
    @property
    def repairable(self): return not (self.errors or self.missing or self.size_errors)

@dataclasses.dataclass
class Report:
    source: str
    format: str = ''
    zip64: bool = False
    contents: list = dataclasses.field(default_factory=list)
    extras: list = dataclasses.field(default_factory=list)
    warnings: list = dataclasses.field(default_factory=list)
    errors: list = dataclasses.field(default_factory=list)
    outputs: list = dataclasses.field(default_factory=list)
    def as_dict(self):
        d = dataclasses.asdict(self)
        for c in d['contents']: c.pop('members', None)
        return d

def check_cancel(event):
    if event and event.is_set(): raise Cancelled('Operation cancelled')

def archive_format(path):
    with open(path, 'rb') as f: magic = f.read(8)
    if magic[:4] in (b'PK\x03\x04',b'PK\x05\x06'): return 'ZIP'
    if magic.startswith(b'7z\xbc\xaf\x27\x1c'): return '7z'
    if magic.startswith(b'Rar!\x1a\x07'): return 'RAR'
    raise RepairError('Unsupported archive signature (not ZIP, 7z or RAR)')

@contextlib.contextmanager
def open_archive(path, engine='', cancel=None):
    fmt = archive_format(path)
    if fmt == 'ZIP':
        with zipfile.ZipFile(path) as z: yield z, fmt
        return
    # Use Windows' libarchive tar. Extract only after validating all paths and types.
    tar = engine or shutil.which('tar')
    if not tar: raise RepairError('7z/RAR conversion requires Windows tar.exe (libarchive)')
    flags = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    names = subprocess.run([tar,'-tf',str(path)],capture_output=True,**flags)
    verbose = subprocess.run([tar,'-tvf',str(path)],capture_output=True,**flags)
    if names.returncode or verbose.returncode: raise RepairError('Archive listing failed; encrypted/unsupported 7z or RAR')
    listed = names.stdout.decode('utf-8','strict').splitlines()
    for name in listed: safe_name(name)
    for line in verbose.stdout.decode('utf-8','strict').splitlines():
        if line and line[0] not in ('-', 'd'): raise RepairError('Links and special archive entries are not supported')
    check_cancel(cancel)
    with tempfile.TemporaryDirectory(prefix='PSVitaRom119-') as tmp:
        extracted=Path(tmp)/'content'; extracted.mkdir()
        proc = subprocess.Popen([tar,'-xf',str(Path(path).resolve()),'-C',str(extracted)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,**flags)
        while True:
            try:
                _, err = proc.communicate(timeout=.2); break
            except subprocess.TimeoutExpired:
                if cancel and cancel.is_set(): proc.kill(); proc.communicate(); raise Cancelled('Operation cancelled')
        if proc.returncode: raise RepairError('7z/RAR extraction failed')
        converted = Path(tmp)/'converted.zip'
        with zipfile.ZipFile(converted,'w',compression=zipfile.ZIP_STORED) as out:
            for p in extracted.rglob('*'):
                check_cancel(cancel)
                if p == converted: continue
                if p.is_symlink(): raise RepairError('Archive link rejected')
                out.write(p,p.relative_to(extracted).as_posix()+('/' if p.is_dir() else ''))
        with zipfile.ZipFile(converted) as z: yield z, fmt

def has_zip64(z):
    def extra64(b):
        i=0
        while i+4<=len(b):
            tag,n=struct.unpack_from('<HH',b,i)
            if tag==1:return True
            i+=4+n
        return False
    for info in z.infolist():
        if extra64(info.extra) or info.file_size >= 0xffffffff or info.header_offset >= 0xffffffff: return True
        z.fp.seek(info.header_offset); header=z.fp.read(30)
        if len(header)!=30: raise RepairError('Truncated ZIP local header')
        fields=struct.unpack('<IHHHHHIIIHH',header)
        z.fp.seek(fields[-2],1)
        if extra64(z.fp.read(fields[-1])): return True
    z.fp.seek(max(0,z.start_dir-76)); return b'PK\x06\x06' in z.fp.read(76)

def inspect_zip(z, source, fmt='ZIP', cancel=None):
    report=Report(str(source),fmt,has_zip64(z)); members={}; folded=set()
    for info in z.infolist():
        check_cancel(cancel); name=safe_name(info.filename)
        if info.flag_bits & 1: raise RepairError('Encrypted ZIP entries are not supported')
        if (info.external_attr >> 16) & 0o170000 == 0o120000: raise RepairError('Symbolic link rejected')
        key=name.rstrip('/').casefold()
        if key in folded: raise RepairError('Duplicate or case-colliding ZIP path: '+name)
        folded.add(key); members[name]=info
    candidates=[n[:-len('sce_sys/param.sfo')] for n in members if n.casefold().endswith('sce_sys/param.sfo')]
    roots=[]
    for root in candidates:
        parts=PurePosixPath(root).parts
        if any(p.casefold() in ('appmeta','license','savedata') for p in parts): continue
        roots.append(root)
    for root in roots:
        check_cancel(cancel)
        local={n[len(root):]:i for n,i in members.items() if n != root and n.startswith(root) and not any(other!=root and other.startswith(root) and n.startswith(other) for other in roots)}
        lookup={n.casefold():n for n in local}
        try:
            sfo=parse_sfo(read_small(z,local[lookup['sce_sys/param.sfo']]))
            tid=sfo.get('TITLE_ID',''); category=sfo.get('CATEGORY','')
            if not isinstance(tid,str) or not re.fullmatch(r'[A-Z]{4}\d{5}',tid): raise RepairError('Invalid PS Vita title ID')
            kind={'gd':'Base','gp':'Patch','ac':'DLC'}.get(category)
            if not kind: raise RepairError('Not recognized PS Vita game content; category='+str(category))
            c=Content(root,tid,str(sfo.get('TITLE',tid)),kind,members=local)
            report.contents.append(c)
            c.vitamin='sce_module/steroid.suprx' in lookup
            if c.vitamin: c.warnings.append('Vitamin dump: stock Vita3K rejects it even after repackaging. No conversion or decryption is performed.')
            if kind=='Base' and 'eboot.bin' not in lookup: c.errors.append('Base game eboot.bin is missing')
            if root: c.warnings.append('Nested content root will be removed: '+root)
            if 'sce_pfs/files.db' in lookup:
                try:
                    expected, dirs=parse_files_db(read_small(z,local[lookup['sce_pfs/files.db']]))
                    c.db_checked=True
                    actual={n.casefold():n for n,i in local.items() if not i.is_dir() and not excluded(n)}
                    actual_dirs={n.rstrip('/').casefold() for n,i in local.items() if i.is_dir()}
                    for n in local:
                        actual_dirs.update(str(p).casefold() for p in PurePosixPath(n).parents if str(p)!='.')
                    expected_fold={n.casefold() for n in expected}
                    c.missing=[n for n in expected if n.casefold() not in actual]
                    c.extra=[n for k,n in actual.items() if k not in expected_fold]
                    dir_fold={n.casefold() for n in dirs}
                    c.extra_dirs=sorted(n for n in actual_dirs if not excluded(n) and n not in dir_fold)
                    c.restore_dirs=[n for n in dirs if n.casefold() not in actual_dirs]
                    for n,size in expected.items():
                        if n.casefold() in actual:
                            actual_size=local[actual[n.casefold()]].file_size
                            # PFS ciphertext can be sector padded. Never truncate or synthesize data.
                            if actual_size!=size and actual_size != (size+32767)//32768*32768:
                                c.size_errors.append(f'{n}: expected {size}, found {actual_size}')
                    c.warnings.append('files.db paths checked; cryptographic signatures and decryption were not verified.')
                except (RepairError,UnicodeError,struct.error) as e: c.errors.append('files.db cannot be safely parsed: '+str(e))
            else: c.warnings.append('No files.db: PFS consistency cannot be checked (may be a decrypted dump).')
        except (RepairError,KeyError,struct.error) as e: report.errors.append(root+': '+str(e))
    report.extras=[n for n,i in members.items() if not i.is_dir() and not any(n.startswith(c.root) for c in report.contents)]
    if not report.contents: report.errors.append('No recognized PS Vita base game, patch or DLC found. PSP ISO/CSO is not PS Vita content.')
    elif not any(c.kind=='Base' for c in report.contents): report.warnings.append('No base game: this archive contains only patch/DLC content.')
    return report

def inspect(path, cancel=None, engine=''):
    try:
        with open_archive(path,engine,cancel) as (z,fmt): return inspect_zip(z,path,fmt,cancel)
    except Cancelled: raise
    except Exception as e: return Report(str(path), errors=[f'{type(e).__name__}: {e}'])

def unique_path(directory, name):
    path=Path(directory)/name; stem=path.stem; ext=path.suffix; i=2
    while path.exists(): path=Path(directory)/f'{stem} ({i}){ext}'; i+=1
    return path

def repair(path, destination, cancel=None, progress=lambda *args:None, engine='', remove_extra=False):
    with open_archive(path,engine,cancel) as (z,fmt):
        report=inspect_zip(z,path,fmt,cancel)
        if report.errors: return report
        destination=Path(destination); destination.mkdir(parents=True,exist_ok=True)
        quarantined={n:i for n,i in ((i.filename,i) for i in z.infolist()) if n in report.extras}
        for c in report.contents:
            check_cancel(cancel)
            if not c.repairable: continue
            suffix=' [Vitamin]' if c.vitamin else ''
            output=unique_path(destination,f'{Path(path).stem} [Fixed]{suffix} [{c.title_id}] [{c.kind}].zip')
            extras=set(c.extra) if remove_extra and c.db_checked else set()
            extra_dirs=set(c.extra_dirs) if remove_extra and c.db_checked else set()
            selected={n:i for n,i in c.members.items() if n not in extras and n.rstrip('/').casefold() not in extra_dirs}
            for n in extras: quarantined[c.root+n]=c.members[n]
            total=sum(i.file_size for i in selected.values()); done=0
            # Conservative ZIP32 fit estimate with stored output. No recompression uncertainty.
            overhead=sum(98+2*len(n.encode('utf-8')) for n in selected)+len(c.restore_dirs)*256+22
            zip32=len(selected)+len(c.restore_dirs)<65535 and total+overhead<0xffffffff and all(i.file_size<0xffffffff for i in selected.values())
            if not zip32: c.warnings.append('Content exceeds conservative ZIP32 limits; ZIP64 retained. Installation compatibility is unverified.')
            fd,tmp=tempfile.mkstemp(prefix='.psv119-',suffix='.partial',dir=destination); os.close(fd)
            try:
                with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=not zip32) as out:
                    names=set()
                    for n,info in selected.items():
                        check_cancel(cancel); names.add(n.rstrip('/').casefold())
                        zi=zipfile.ZipInfo(n,info.date_time); zi.compress_type=zipfile.ZIP_STORED
                        # Seekable output patches exact sizes on close. Avoid zipfile's
                        # 5% speculative margin forcing ZIP64 for a known-size ZIP32 file.
                        zi.file_size=0 if zip32 else info.file_size
                        zi.external_attr=(0o40755 if info.is_dir() else 0o100644)<<16
                        if info.is_dir(): out.writestr(zi,b''); continue
                        with z.open(info) as src, out.open(zi,'w',force_zip64=not zip32 and info.file_size>=zipfile.ZIP64_LIMIT) as dst:
                            while chunk:=src.read(1024*1024):
                                check_cancel(cancel); dst.write(chunk); done+=len(chunk); progress(done,total,n)
                    for n in c.restore_dirs:
                        if n.casefold() not in names: out.writestr(n+'/',b'')
                # All input members were read to EOF (CRC checked). Verify the produced central directory.
                with zipfile.ZipFile(tmp) as verify:
                    if zip32 and has_zip64(verify): raise RepairError('ZIP32 output unexpectedly contains ZIP64 metadata')
                os.rename(tmp,output); report.outputs.append(str(output))
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
        if quarantined:
            output=unique_path(destination,f'{Path(path).stem} [Extras].zip')
            fd,tmp=tempfile.mkstemp(prefix='.psv119-',suffix='.partial',dir=destination);os.close(fd)
            try:
                with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED) as out:
                    for n,info in quarantined.items():
                        zi=zipfile.ZipInfo(n);zi.file_size=info.file_size
                        with z.open(info) as src,out.open(zi,'w',force_zip64=info.file_size>=zipfile.ZIP64_LIMIT) as dst:
                            while chunk:=src.read(1024*1024):check_cancel(cancel);dst.write(chunk)
                os.rename(tmp,output);report.outputs.append(str(output))
                report.warnings.append('Extras archive is for preservation only; do not install it as a game.')
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
        return report

def save_report(report, directory):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    target=unique_path(directory,Path(report.source).stem+'.report.json')
    # Diagnostic messages and field names are always English; original names are preserved.
    target.write_text(json.dumps(report.as_dict(),ensure_ascii=True,indent=2),encoding='utf-8')
    return target
