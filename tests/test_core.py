import io, struct, tempfile, threading, unittest, zipfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *

def sfo(category='gd'):
    keys=b'TITLE_ID\0CATEGORY\0TITLE\0'; values=b'PCSH00163\0'+category.encode()+b'\0Test\0'
    table=b''.join(struct.pack('<HHIII',k,0x204,n,n,o) for k,n,o in [(0,10,0),(9,3,10),(18,5,13)])
    return struct.pack('<5I',0x46535000,0x101,20+len(table),20+len(table)+len(keys),3)+table+keys+values

def db(records):
    data=bytearray(2048);data[:8]=b'SCENGPFS';struct.pack_into('<I',data,8,5);struct.pack_into('<II',data,16,1024,10);struct.pack_into('<Q',data,40,1024)
    struct.pack_into('<4I',data,1024,0xffffffff,1,len(records),0)
    for i,(parent,name,idx,attr,size) in enumerate(records):
        struct.pack_into('<I68s',data,1040+i*72,parent,name.encode());struct.pack_into('<IHHII',data,1688+i*16,idx,attr,0,size,0)
    return data

class CoreTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.folder=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def archive(self, entries, force=False):
    p=self.folder/'input.zip'
    with zipfile.ZipFile(p,'w') as z:
     for n,b in entries.items():
      with z.open(n,'w',force_zip64=force) as f:f.write(b)
    return p
 def basic(self):return {'wrap/app/PCSH00163/sce_sys/param.sfo':sfo(),'wrap/app/PCSH00163/eboot.bin':b'data'}
 def test_forced_zip64_becomes_zip32_and_crc_valid(self):
    p=self.archive(self.basic(),True);self.assertTrue(inspect(p).zip64)
    r=repair(p,self.folder/'out');self.assertEqual(len(r.outputs),1)
    self.assertFalse(inspect(r.outputs[0]).zip64)
    with zipfile.ZipFile(r.outputs[0]) as z:self.assertIsNone(z.testzip());self.assertIn('eboot.bin',z.namelist())
 def test_missing_file_blocks_output(self):
    entries=self.basic();entries['wrap/app/PCSH00163/sce_pfs/files.db']=db([(0,'missing.bin',1,1,4)])
    p=self.archive(entries);r=repair(p,self.folder/'out');self.assertEqual(r.contents[0].missing,['missing.bin']);self.assertFalse(r.outputs)
 def test_empty_folder_restored_extra_quarantined_db_unchanged(self):
    entries=self.basic();entries['wrap/app/PCSH00163/sce_pfs/files.db']=db([(0,'empty',1,0x8000,0),(0,'eboot.bin',2,1,4),(0,'sce_sys',3,0x8006,0),(3,'param.sfo',4,0x4007,len(sfo()))])
    entries['wrap/app/PCSH00163/trash.txt']=b'extra';p=self.archive(entries)
    r=repair(p,self.folder/'out',remove_extra=True);self.assertEqual(len(r.outputs),2)
    with zipfile.ZipFile(r.outputs[0]) as z:
     self.assertIn('empty/',z.namelist());self.assertNotIn('trash.txt',z.namelist());self.assertEqual(z.read('sce_pfs/files.db'),entries['wrap/app/PCSH00163/sce_pfs/files.db'])
    with zipfile.ZipFile(r.outputs[1]) as z:self.assertEqual(z.read('wrap/app/PCSH00163/trash.txt'),b'extra')
 def test_vitamin_label_marker_preserved(self):
    entries=self.basic();entries['wrap/app/PCSH00163/sce_module/steroid.suprx']=b'marker';p=self.archive(entries)
    r=repair(p,self.folder/'out');self.assertTrue(r.contents[0].vitamin);self.assertIn('[Vitamin]',r.outputs[0])
    with zipfile.ZipFile(r.outputs[0]) as z:self.assertEqual(z.read('sce_module/steroid.suprx'),b'marker')
 def test_patch_only(self):
    p=self.archive({'patch/PCSH00163/sce_sys/param.sfo':sfo('gp')});r=inspect(p);self.assertEqual(r.contents[0].kind,'Patch');self.assertTrue(r.warnings)
 def test_explicit_root_directory_not_written_as_empty_path(self):
    entries=self.basic();entries['wrap/app/PCSH00163/']=b'';p=self.archive(entries)
    r=repair(p,self.folder/'out');verified=inspect(r.outputs[0]);self.assertFalse(verified.errors)
    with zipfile.ZipFile(r.outputs[0]) as z:self.assertNotIn('',z.namelist())
 def test_unsafe_duplicate_and_nonvita(self):
    p=self.archive({'../evil':b'x'});self.assertTrue(inspect(p).errors)
    p=self.archive({'game.iso':b'not a Vita game'});self.assertTrue(inspect(p).errors)
    p=self.archive({'x':b'1','X':b'2'});self.assertTrue(inspect(p).errors)
 def test_cancel_no_output(self):
    p=self.archive(self.basic());event=threading.Event();event.set()
    with self.assertRaises(Cancelled):repair(p,self.folder/'out',event)
 def test_bad_db_graph_and_truncation(self):
    with self.assertRaises(RepairError):parse_files_db(db([(9,'x',1,1,1)]))
    with self.assertRaises(RepairError):parse_files_db(db([])[:-1])
 def test_size_mismatch_blocks(self):
    entries=self.basic();entries['wrap/app/PCSH00163/sce_pfs/files.db']=db([(0,'eboot.bin',1,1,99)])
    p=self.archive(entries);r=repair(p,self.folder/'out');self.assertTrue(r.contents[0].size_errors);self.assertFalse(r.outputs)
 def test_original_and_existing_output_preserved(self):
    p=self.archive(self.basic());before=p.read_bytes();r1=repair(p,self.folder/'out');r2=repair(p,self.folder/'out')
    self.assertEqual(p.read_bytes(),before);self.assertNotEqual(r1.outputs,r2.outputs);self.assertTrue(Path(r1.outputs[0]).exists())

if __name__=='__main__':unittest.main()
