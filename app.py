"""PSVitaRom119 bilingual desktop prototype (Python/Tk)."""
import json, os, queue, threading, time, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
import core
from version import __version__

HOME=Path(__file__).resolve().parent
if getattr(__import__('sys'),'frozen',False): HOME=Path(__import__('sys').executable).parent
TEXT={
 'ko':{
 'tag':'PS Vita 아카이브 검사 · 구조 정리 · 안전한 재압축', 'add':'파일 추가', 'clear':'목록 비우기',
 'inspect':'검사하기','repair':'검사 후 수정본 만들기','cancel':'취소','browse':'폴더 선택','logs':'로그 폴더 열기',
 'beside':'원본 파일 옆에 [Fixed] 수정본 저장','remove':'files.db에 없는 파일을 수정본에서 제외 (원본 보존)',
 'output':'수정본 저장 폴더','file':'입력 파일','type':'콘텐츠','status':'상태','ready':'대기 중',
 'intro':'ZIP · 7z · RAR  |  원본 보존  |  본편 / 패치 분리  |  ZIP32 우선',
 'detail':'검사 결과','english':'진단 로그 · English only','idle':'파일을 추가한 후 검사를 시작하세요.',
 'busy':'작업 중…','scan':'검사 중','working':'저장 중','done':'검사 완료','fixed':'수정본 저장 완료',
 'failed':'실패 / 수리 불가','warning':'주의 필요','partial':'일부 콘텐츠 수리 불가','cancelled':'취소됨',
 'no_selection':'입력 파일을 먼저 추가하세요.','vitamin':'Vitamin 롬 발견',
 'vitamin_msg':'Vitamin 롬 {n}개가 발견되었습니다.\n구조를 고쳐도 기본 Vita3K에서는 설치·실행되지 않습니다.\nNoNpDrm 변환이나 복호화는 하지 않으며, 파일명에 [Vitamin]을 붙입니다.\n\n수정본 생성을 계속할까요?',
 'base':'본편','patch':'패치','dlc':'추가 콘텐츠','missing':'누락 파일','extra':'DB 외 파일','dirs':'복원할 폴더','sizes':'크기 불일치',
 'unknown':'검증 불가','db':'files.db 구조 대조 완료 (서명·복호화 미검증)',
 'notbase':'본편 없음: 패치/DLC만 존재','zip64':'ZIP64 감지 → ZIP32 가능 시 변환','zip32':'ZIP32 아카이브',
 'outside':'게임 루트 밖의 파일','outputs':'저장한 수정본','unsupported':'누락·손상 파일은 생성하지 않습니다. 설치 및 실행 성공을 보장하지 않습니다.',
 'confirmclose':'작업을 취소하고 종료할까요?','finished':'작업 완료. 결과와 영어 로그를 확인하세요.',
 },
 'en':{
 'tag':'PS Vita archive inspection, cleanup and safe repackaging','add':'Add files','clear':'Clear list',
 'inspect':'Inspect','repair':'Inspect & create fixed copies','cancel':'Cancel','browse':'Choose folder','logs':'Open logs',
 'beside':'Save [Fixed] copies beside original files','remove':'Exclude files absent from files.db in fixed copies (keep originals)',
 'output':'Output folder','file':'Input file','type':'Content','status':'Status','ready':'Queued',
 'intro':'ZIP · 7z · RAR  |  Originals preserved  |  Separate base / patch  |  Prefer ZIP32',
 'detail':'Inspection results','english':'Diagnostic log · English only','idle':'Add archives, then start an inspection.',
 'busy':'Working…','scan':'Inspecting','working':'Writing','done':'Inspected','fixed':'Fixed copies saved',
 'failed':'Failed / unrepairable','warning':'Needs attention','partial':'Some content unrepairable','cancelled':'Cancelled',
 'no_selection':'Add input archives first.','vitamin':'Vitamin dump detected',
 'vitamin_msg':'Found {n} Vitamin dump(s).\nStock Vita3K will reject these even after structural repairs.\nNo NoNpDrm conversion or decryption is performed. Output names include [Vitamin].\n\nContinue creating fixed copies?',
 'base':'Base','patch':'Patch','dlc':'DLC','missing':'Missing files','extra':'Files absent from DB','dirs':'Directories to restore','sizes':'Size mismatch',
 'unknown':'Unverified','db':'files.db structure compared (signatures/decryption not verified)',
 'notbase':'No base game: patch/DLC only','zip64':'ZIP64 detected → convert if ZIP32 fits','zip32':'ZIP32 archive',
 'outside':'Files outside game roots','outputs':'Saved fixed copies','unsupported':'Missing or damaged files are never fabricated. Installation and playability are unverified.',
 'confirmclose':'Cancel current work and exit?','finished':'Finished. Review results and English logs.',
 }}

class App:
 def __init__(self,root):
  self.root=root; root.title(f'PSVitaRom119 v{__version__} · Preview'); root.geometry('1100x760'); root.minsize(900,700)
  self.settings=HOME/'settings.json'
  try: cfg=json.loads(self.settings.read_text('utf-8'))
  except (OSError,ValueError): cfg={}
  self.lang=tk.StringVar(value=cfg.get('language','ko')); self.beside=tk.BooleanVar(value=cfg.get('beside',False)); self.remove=tk.BooleanVar(value=cfg.get('remove_extra',True))
  self.dest=tk.StringVar(value=cfg.get('output',str(HOME/'Fixed')))
  self.paths=[]; self.reports={}; self.states={}; self.events=queue.Queue(); self.stop=threading.Event(); self.running=False; self.widgets=[]
  style=ttk.Style(); style.theme_use('clam')
  style.configure('.',font=('Malgun Gothic',10),background='#f3f5f9',foreground='#17233c')
  style.configure('TButton',padding=(13,8)); style.configure('Accent.TButton',background='#2463eb',foreground='white')
  style.configure('Title.TLabel',font=('Segoe UI',25,'bold')); style.configure('Treeview',rowheight=33,background='white',fieldbackground='white'); style.configure('Treeview.Heading',padding=8)
  container=ttk.Frame(root,padding=24); container.pack(fill='both',expand=True)
  head=ttk.Frame(container); head.pack(fill='x'); ttk.Label(head,text='PSVitaRom119',style='Title.TLabel').pack(side='left')
  lang=ttk.Combobox(head,values=['한국어','English'],state='readonly',width=12); lang.set('한국어' if self.lang.get()=='ko' else 'English'); lang.pack(side='right'); lang.bind('<<ComboboxSelected>>',lambda e:self.change_lang('ko' if lang.get()=='한국어' else 'en'))
  self.label(container,'tag').pack(anchor='w',pady=(0,12)); self.label(container,'intro').pack(anchor='w',pady=(0,14))
  bar=ttk.Frame(container); bar.pack(fill='x')
  self.buttons=[]
  for key,command in [('add',self.add),('clear',self.clear)]:
   b=self.button(bar,key,command); b.pack(side='left',padx=(0,8)); self.buttons.append(b)
  self.tree=ttk.Treeview(container,columns=('file','type','status'),show='headings',height=4,selectmode='browse')
  for key,width in [('file',640),('type',140),('status',200)]: self.tree.column(key,width=width)
  self.tree.pack(fill='x',pady=12); self.tree.bind('<<TreeviewSelect>>',lambda e:self.show_selection())
  opts=ttk.Frame(container); opts.pack(fill='x')
  self.label(opts,'output').grid(row=0,column=0,sticky='w',padx=(0,12)); self.entry=ttk.Entry(opts,textvariable=self.dest); self.entry.grid(row=0,column=1,sticky='ew')
  self.folder=self.button(opts,'browse',self.choose); self.folder.grid(row=0,column=2,padx=(8,0)); opts.columnconfigure(1,weight=1)
  self.check1=ttk.Checkbutton(opts,variable=self.beside); self.widgets.append((self.check1,'beside')); self.check1.grid(row=1,column=0,columnspan=3,sticky='w',pady=(8,0))
  self.check2=ttk.Checkbutton(opts,variable=self.remove); self.widgets.append((self.check2,'remove')); self.check2.grid(row=2,column=0,columnspan=3,sticky='w',pady=(4,0))
  actions=ttk.Frame(container); actions.pack(fill='x',pady=12)
  for key,fn in [('inspect',lambda:self.start(False)),('repair',lambda:self.start(True))]:
   b=self.button(actions,key,fn,'Accent.TButton' if key=='repair' else 'TButton'); b.pack(side='left',padx=(0,8)); self.buttons.append(b)
  self.cancel=self.button(actions,'cancel',self.stop.set); self.cancel.pack(side='left'); self.cancel.state(['disabled'])
  self.button(actions,'logs',self.open_logs).pack(side='right')
  self.progress=ttk.Progressbar(container,maximum=100); self.progress.pack(fill='x')
  self.status=self.label(container,'idle'); self.status.pack(anchor='w',pady=(6,10))
  self.tabs=ttk.Notebook(container); self.tabs.pack(fill='both',expand=True)
  self.detail=tk.Text(self.tabs,wrap='word',font=('Malgun Gothic',10),background='white',relief='flat',padx=14,pady=10)
  self.log=tk.Text(self.tabs,wrap='word',font=('Consolas',10),background='#142036',foreground='#d5e2f4',relief='flat',padx=14,pady=10)
  self.tabs.add(self.detail);self.tabs.add(self.log)
  self.label(container,'unsupported').pack(anchor='w',pady=(10,0))
  self.translate(); root.after(100,self.poll);root.protocol('WM_DELETE_WINDOW',self.close)
 def t(self,k): return TEXT[self.lang.get()][k]
 def label(self,parent,key):
  w=ttk.Label(parent);self.widgets.append((w,key));return w
 def button(self,parent,key,fn,style='TButton'):
  w=ttk.Button(parent,command=fn,style=style);self.widgets.append((w,key));return w
 def translate(self):
  for w,k in self.widgets:w.configure(text=self.t(k))
  for k in ('file','type','status'):self.tree.heading(k,text=self.t(k))
  self.tabs.tab(0,text=self.t('detail'));self.tabs.tab(1,text=self.t('english'))
  for p in self.paths:self.update_row(p)
  self.show_selection()
 def change_lang(self,value):self.lang.set(value);self.translate();self.persist()
 def persist(self):
  try:self.settings.write_text(json.dumps({'language':self.lang.get(),'beside':self.beside.get(),'remove_extra':self.remove.get(),'output':self.dest.get()},ensure_ascii=False,indent=2),'utf-8')
  except OSError:pass
 def add(self):
  self.add_paths(filedialog.askopenfilenames(filetypes=[('Game archives','*.zip *.vpk *.7z *.rar'),('All files','*.*')]))
 def add_paths(self,paths):
  for value in paths:
   p=str(Path(value).resolve())
   if Path(p).is_file() and p not in self.paths:self.paths.append(p);self.states[p]='ready';self.tree.insert('','end',iid=p);self.update_row(p)
 def clear(self):
  for p in self.paths:self.tree.delete(p)
  self.paths=[];self.reports={};self.states={};self.detail.delete('1.0','end')
 def choose(self):
  p=filedialog.askdirectory(initialdir=self.dest.get())
  if p:self.dest.set(p)
 def update_row(self,p):
  r=self.reports.get(p); kinds='/'.join(self.t(c.kind.lower()) for c in r.contents) if r else '—'
  self.tree.item(p,values=(Path(p).name,kinds,self.t(self.states.get(p,'ready'))))
 def show_selection(self):
  ids=self.tree.selection()
  if not ids:return
  r=self.reports.get(ids[0]); self.detail.delete('1.0','end')
  if not r:return
  lines=[Path(r.source).name, self.t('zip64') if r.zip64 else (self.t('zip32') if r.format=='ZIP' else r.format),'']
  for c in r.contents:
   lines += [f'{c.title_id} · {self.t(c.kind.lower())} · {c.title.strip()}',f'  Root: {c.root or "/"}']
   if c.vitamin:lines += ['  ⚠ Vitamin — '+self.t('vitamin_msg').split('\n')[1]]
   lines += ['  '+(self.t('db') if c.db_checked else self.t('unknown'))]
   for k,values in [('missing',c.missing),('extra',c.extra+c.extra_dirs),('dirs',c.restore_dirs),('sizes',c.size_errors)]:
    if values:lines += [f'  {self.t(k)}: {len(values)}']+['    '+v for v in values]
   lines += ['  '+v for v in c.errors]+['']
  if r.contents and not any(c.kind=='Base' for c in r.contents):lines += [self.t('notbase')]
  if r.extras:lines += [f'{self.t("outside")}: {len(r.extras)}']
  lines+=r.errors
  if r.outputs:lines += ['',self.t('outputs')]+r.outputs
  self.detail.insert('end','\n'.join(lines))
 def lock(self,value):
  self.running=value
  for w in self.buttons+[self.check1,self.check2,self.folder,self.entry]:w.state(['disabled'] if value else ['!disabled'])
  self.cancel.state(['!disabled'] if value else ['disabled'])
 def start(self,fix):
  if self.running:return
  if not self.paths:messagebox.showinfo('PSVitaRom119',self.t('no_selection'));return
  if not self.beside.get() and not self.dest.get().strip():self.choose();return
  self.persist(); self.stop.clear();self.lock(True);self.status.configure(text=self.t('busy'));self.progress.configure(value=0)
  paths=list(self.paths)
  def scan():
   try:
    for p in paths:
     core.check_cancel(self.stop);self.events.put(('state',p,'scan'));r=core.inspect(p,self.stop);self.record(r);self.events.put(('report',p,r,False))
    self.events.put(('scanned',fix,paths))
   except core.Cancelled:self.events.put(('cancelled',))
   except Exception as e:self.events.put(('error',str(e)))
  threading.Thread(target=scan,daemon=True).start()
 def record(self,r):
  target=core.save_report(r,HOME/'logs');self.events.put(('log',json.dumps(r.as_dict(),ensure_ascii=True,indent=2)+'\nReport: '+str(target)+'\n'))
 def begin_repair(self,paths):
  beside=self.beside.get();dest=self.dest.get();remove=self.remove.get()
  def work():
   try:
    for p in paths:
     core.check_cancel(self.stop);self.events.put(('state',p,'working'));last=[0]
     def progress(done,total,name):
      now=time.monotonic()
      if now-last[0]>.15:last[0]=now;self.events.put(('progress',100*done/max(total,1)))
     try:r=core.repair(p,Path(p).parent if beside else dest,self.stop,progress,remove_extra=remove)
     except core.Cancelled:raise
     except Exception as e:r=core.Report(p,errors=[f'{type(e).__name__}: {e}'])
     self.record(r);self.events.put(('report',p,r,True))
    self.events.put(('done',))
   except core.Cancelled:self.events.put(('cancelled',))
   except Exception as e:self.events.put(('error',str(e)))
  threading.Thread(target=work,daemon=True).start()
 def poll(self):
  try:
   while True:
    e=self.events.get_nowait();kind=e[0]
    if kind=='state':self.states[e[1]]=e[2];self.update_row(e[1])
    elif kind=='progress':self.progress.configure(value=e[1])
    elif kind=='log':self.log.insert('end',e[1]+'\n');self.log.see('end')
    elif kind=='report':
     _,p,r,fixed=e;self.reports[p]=r
     bad=r.errors or any(not c.repairable for c in r.contents)
     self.states[p]=('partial' if r.outputs or any(c.repairable for c in r.contents) else 'failed') if bad else ('fixed' if r.outputs else 'warning' if any(c.vitamin or c.extra or c.extra_dirs for c in r.contents) else 'done')
     self.update_row(p)
     if not self.tree.selection():self.tree.selection_set(p)
     self.show_selection()
    elif kind=='scanned':
     _,fix,paths=e
     if self.stop.is_set():self.finish('cancelled');continue
     if fix:
      n=sum(c.vitamin for p in paths for c in self.reports[p].contents)
      if n and not messagebox.askyesno(self.t('vitamin'),self.t('vitamin_msg').format(n=n)):self.finish('cancelled')
      else:self.begin_repair(paths)
     else:self.finish('finished')
    elif kind=='done':self.progress.configure(value=100);self.finish('finished')
    elif kind=='cancelled':
     core.save_report(core.Report('session',warnings=['Operation cancelled. Incomplete output removed; completed copies may remain.']),HOME/'logs')
     self.log.insert('end','Operation cancelled. Incomplete output removed; completed copies may remain.\n');self.finish('cancelled')
    elif kind=='error':
     core.save_report(core.Report('session',errors=[e[1]]),HOME/'logs');self.log.insert('end','ERROR: '+e[1]+'\n');self.finish('failed');messagebox.showerror('PSVitaRom119',e[1])
  except queue.Empty:pass
  self.root.after(100,self.poll)
 def finish(self,state):
  self.lock(False);self.status.configure(text=self.t(state))
  for p in self.paths:
   if self.states[p] in ('scan','working'):self.states[p]='cancelled';self.update_row(p)
 def open_logs(self):
  p=HOME/'logs';p.mkdir(exist_ok=True);os.startfile(p)
 def close(self):
  if self.running:
   if messagebox.askyesno('PSVitaRom119',self.t('confirmclose')):
    self.stop.set();self.root.after(200,self.wait_close)
   return
  self.persist();self.root.destroy()
 def wait_close(self):
  if self.running:self.root.after(200,self.wait_close)
  else:self.persist();self.root.destroy()

def main():
 import sys
 if len(sys.argv)==3 and sys.argv[1]=='--self-test':
  # Used by release validation; no ROMs, user settings or network are needed.
  root=tk.Tk();root.withdraw()
  try:
   app=App(root)
   assert set(TEXT['ko'])==set(TEXT['en'])
   for language in ('ko','en'):
    app.lang.set(language);app.translate();root.update_idletasks()
   assert not any(key=='samples' for _,key in app.widgets)
   Path(sys.argv[2]).write_text(json.dumps({'status':'ok','version':__version__,'languages':['ko','en']}),encoding='utf-8')
  finally:root.destroy()
  return
 root=tk.Tk();App(root);root.mainloop()

if __name__=='__main__':main()
