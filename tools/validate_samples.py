"""Run explicit integration validation without invoking or modifying Vita3K."""
import sys, json, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import core

def main():
 base=Path(__file__).resolve().parents[1];out=base/'validation';out.mkdir(exist_ok=True)
 results=[]
 for p in sorted((base/'Roms').glob('*.zip')):
  print('Repairing',p.name.encode('ascii','backslashreplace').decode(),flush=True)
  r=core.repair(p,out/'Fixed',remove_extra=True);core.save_report(r,out/'reports')
  checks=[]
  for output in r.outputs:
   if '[Fixed]' in Path(output).name:
    verified=core.inspect(output)
    assert not verified.errors and all(c.repairable for c in verified.contents), verified.as_dict()
   with zipfile.ZipFile(output) as z:
    bad=z.testzip()
    if bad:raise RuntimeError('CRC failure: '+bad)
    checks.append({'output':output,'crc':'PASS','zip64':core.has_zip64(z)})
  results.append({'source':p.name,'report':r.as_dict(),'checks':checks})
 # Force real ZIP64 local headers on every member of a real, ZIP32-sized game.
 source=base/'Roms'/'Senran Kagura - Estival Versus (Korea).zip'
 forced=out/'Senran-derived-forced-ZIP64.zip'
 print('Creating intentional ZIP64 from real sample',flush=True)
 with zipfile.ZipFile(source) as src,zipfile.ZipFile(forced,'w',compression=zipfile.ZIP_STORED) as dst:
  for info in src.infolist():
   zi=zipfile.ZipInfo(info.filename);zi.file_size=info.file_size
   with src.open(info) as inp,dst.open(zi,'w',force_zip64=True) as target:
    while chunk:=inp.read(1024*1024):target.write(chunk)
 assert core.inspect(forced).zip64
 r=core.repair(forced,out/'ZIP32-test',remove_extra=True)
 for p in r.outputs:
  with zipfile.ZipFile(p) as z:
   assert not core.has_zip64(z), 'ZIP64 remained despite ZIP32 fitting'
   assert z.testzip() is None
 core.save_report(r,out/'reports')
 results.append({'forced_zip64':str(forced),'detected':True,'repaired_zip32':True,'crc':'PASS','report':r.as_dict()})
 (out/'summary.json').write_text(json.dumps(results,ensure_ascii=True,indent=2),'utf-8')
 print('PASS: sample reports, CRC checks, and real-sample ZIP64 -> ZIP32 conversion',flush=True)

if __name__=='__main__':main()
