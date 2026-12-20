"""Ebubekir Bastama | AMD otomatik kurulumu.
Python 3.10+ ve Windows 64 bit gerekir.
İlk açılışta bağımlılıkları; ilk video seçiminde doğrulanmış Vulkan motorunu
ve seçilmiş GGML modelini yerel önbelleğe otomatik kurar.
Motor: üçüncü taraf eviscerations/whisper-windows-mcp v1.4.0 (yalnız CLI/DLL).
Arşivin SHA-256 değeri sabittir; uyuşmazsa kesinlikle çalıştırılmaz.
"""
import base64
import io
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
import sys
import zipfile
import stat
import importlib.util
from pathlib import PurePosixPath
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

BASE = Path(__file__).resolve().parent
CACHE_ROOT = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.cache')))
DATA = CACHE_ROOT / 'EbubekirBastama-AI'
# Keep the preceding version's downloads if they already exist.
LEGACY = CACHE_ROOT / 'CUMHA-AMD'
if not DATA.exists() and LEGACY.is_dir(): DATA = LEGACY
DATA.mkdir(parents=True, exist_ok=True)
CONFIG = DATA / 'config.json'
MODELS = {
    'Large V3 — en yüksek kalite': ('ggml-large-v3.bin', '64d182b440b98d5203c4f9bd541544d84c605196c4f7b845dfa11fb23594d1e2'),
    'Large V3 Q5 — daha az VRAM': ('ggml-large-v3-q5_0.bin', 'd75795ecff3f83b5faa89d1900604ad8c780abd5739fae406de19f23ecd98ad1'),
    'Large V3 Turbo Q5 — hızlı': ('ggml-large-v3-turbo-q5_0.bin', '394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2'),
}
MODEL_URL = 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/'
ENGINE_URL = 'https://github.com/eviscerations/whisper-windows-mcp/releases/download/v1.4.0/whisper-vulkan-win-x64.zip'
ENGINE_HASH = '8913366b0d97764767bacaf73b23e433563ab97dee6ce9550460a54215669ddb'
ENGINE_DIR = DATA / 'vulkan-v1.4.0'
ENGINE_LIMIT = 1024 * 1024 * 1024
ENGINE_REQUIRED = {'whisper-cli.exe','ggml-vulkan.dll','ggml.dll','ggml-base.dll','ggml-cpu.dll','whisper.dll'}

def validated_cli(folder):
    if not folder.is_dir(): return None
    files={p.name.lower():p for p in folder.iterdir() if p.is_file()}
    return files.get('whisper-cli.exe') if ENGINE_REQUIRED <= files.keys() else None

def extract_engine(archive, destination):
    # Only the required CLI and neighboring Windows DLL files; no scripts or MCP service.
    with zipfile.ZipFile(archive) as z:
        members={}
        total=0
        for info in z.infolist():
            rel=PurePosixPath(info.filename.replace(chr(92),'/'))
            if rel.is_absolute() or '..' in rel.parts or ':' in str(rel) or stat.S_ISLNK(info.external_attr >> 16):
                raise RuntimeError('Vulkan arşivinde güvensiz dosya yolu bulundu.')
            if info.is_dir():continue
            total+=info.file_size
            if total>ENGINE_LIMIT:raise RuntimeError('Vulkan arşivi beklenenden büyük.')
            key=(str(rel.parent),rel.name.lower())
            if key in members:raise RuntimeError('Vulkan arşivinde yinelenen dosya bulundu.')
            members[key]=info
        roots=[parent for (parent,name) in members if name=='whisper-cli.exe' and all((parent,n) in members for n in ENGINE_REQUIRED)]
        if len(roots)!=1:raise RuntimeError('Vulkan CLI veya gerekli DLL dosyaları arşivde bulunamadı.')
        parent=roots[0]
        destination.mkdir(parents=True,exist_ok=True)
        for (directory,name),info in members.items():
            if directory==parent and (name=='whisper-cli.exe' or name.endswith('.dll')):
                with z.open(info) as src,(destination/name).open('wb') as dst:shutil.copyfileobj(src,dst)
    cli=validated_cli(destination)
    if cli is None:raise RuntimeError('Vulkan motoru tamamlanamadı.')
    return cli

def engine_file(notify,cancel):
    cli=validated_cli(ENGINE_DIR)
    if cli is not None:return cli
    notify('status','İlk kurulum: AMD Vulkan motoru otomatik indiriliyor…')
    with tempfile.TemporaryDirectory(prefix='engine-',dir=DATA) as d:
        stage=Path(d);archive=stage/'whisper.zip'
        digest=hashlib.sha256()
        req=urllib.request.Request(ENGINE_URL,headers={'User-Agent':'EbubekirBastama-Desifre/3.0'})
        with urllib.request.urlopen(req,timeout=60) as response,archive.open('wb') as out:
            total=int(response.headers.get('Content-Length') or 0);count=0
            if total>ENGINE_LIMIT:raise RuntimeError('Motor arşivi beklenenden büyük.')
            while True:
                if cancel.is_set():raise Cancelled()
                chunk=response.read(1024*1024)
                if not chunk:break
                count+=len(chunk)
                if count>ENGINE_LIMIT:raise RuntimeError('Motor arşivi beklenenden büyük.')
                digest.update(chunk);out.write(chunk)
                if total:notify('progress',(min(99,int(count/total*100)),f'AMD Vulkan motoru indiriliyor: {count/1e6:.1f} / {total/1e6:.1f} MB'))
        if digest.hexdigest()!=ENGINE_HASH:
            raise RuntimeError('Vulkan arşivi SHA-256 doğrulaması başarısız; güvenlik için çalıştırılmadı.')
        extract_engine(archive,stage/'verified')
        if cancel.is_set():raise Cancelled()
        if ENGINE_DIR.exists():
            # Never delete an existing folder that might have user files.
            raise RuntimeError(f'Motor klasörü eksik veya hasarlı: {ENGINE_DIR}. Klasörü yeniden adlandırıp tekrar deneyin.')
        (stage/'verified').replace(ENGINE_DIR)
    return validated_cli(ENGINE_DIR)

MEDIA = {'.mp4','.mkv','.mov','.avi','.webm','.m4v','.mpeg','.mpg','.ts','.wmv','.mp3','.wav','.flac','.aac','.m4a','.ogg','.opus','.wma'}
HIDE = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
class Cancelled(Exception): pass

def model_file(choice, notify, cancel):
    filename, expected = MODELS[choice]
    cache = DATA / 'models'
    cache.mkdir(exist_ok=True)
    for path in (BASE/'models'/filename, BASE/filename, cache/filename):
        if path.is_file():
            notify('status', 'Mevcut model doğrulanıyor…')
            digest = hashlib.sha256()
            with path.open('rb') as f:
                for chunk in iter(lambda:f.read(8*1024*1024), b''):
                    if cancel.is_set(): raise Cancelled()
                    digest.update(chunk)
            if digest.hexdigest() == expected: return path
    target = cache / filename
    part = cache / (filename + '.part')
    notify('status', 'Model indiriliyor. Bu işlem yalnızca ilk kullanımda yapılır.')
    req = urllib.request.Request(MODEL_URL+filename, headers={'User-Agent':'EbubekirBastama-Desifre/3.0'})
    digest = hashlib.sha256()
    try:
        with urllib.request.urlopen(req, timeout=30) as response, part.open('wb') as f:
            total = int(response.headers.get('Content-Length') or 0)
            count = 0
            while True:
                if cancel.is_set(): raise Cancelled()
                chunk = response.read(1024*1024)
                if not chunk: break
                f.write(chunk); digest.update(chunk); count += len(chunk)
                if total:
                    notify('progress', (min(99, int(count/total*100)), f'Model indiriliyor: {count/1e9:.2f} / {total/1e9:.2f} GB'))
                else: notify('status', f'Model indiriliyor: {count/1e9:.2f} GB')
        if digest.hexdigest() != expected:
            raise RuntimeError('Model SHA-256 doğrulaması başarısız. Tekrar indirmeyi deneyin.')
        part.replace(target)
        return target
    finally:
        if part.exists(): part.unlink()

def parse_srt(text):
    pattern = r'(\d{2,}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2,}:\d{2}:\d{2}[,.]\d{3})'
    def seconds(s):
        h,m,ss=s.replace(',','.').split(':')
        return int(h)*3600+int(m)*60+float(ss)
    segments=[]
    for block in re.split(r'\n\s*\n',text.strip()):
        lines=block.splitlines()
        for idx,line in enumerate(lines):
            hit=re.search(pattern,line)
            if hit:
                segments.append({'start':seconds(hit[1]),'end':seconds(hit[2]),'text':' '.join(x.strip() for x in lines[idx+1:] if x.strip())})
                break
    return segments

def stamp(value):
    ms=round(value*1000); hh,ms=divmod(ms,3600000); mm,ms=divmod(ms,60000); ss,ms=divmod(ms,1000)
    return f'{hh:02}:{mm:02}:{ss:02}.{ms:03}'

def export_results(source, srt_path, model, device):
    srt=srt_path.read_text(encoding='utf-8-sig')
    segments=parse_srt(srt)
    if srt.strip() and not segments: raise RuntimeError('Altyazı çıktı biçimi çözümlenemedi.')
    transcript='\n'.join(x['text'] for x in segments)
    base=source.parent / f'{source.stem}_desifre_{datetime.now():%Y%m%d_%H%M%S}'
    out=base; i=1
    while out.exists():
        out=base.with_name(f'{base.name}_{i}'); i+=1
    out.mkdir()
    (out/'desifre.txt').write_text(transcript+'\n',encoding='utf-8-sig')
    (out/'altyazi.srt').write_text(srt,encoding='utf-8-sig')
    (out/'zaman_kodlu.txt').write_text('\n'.join(f"[{stamp(x['start'])} - {stamp(x['end'])}] {x['text']}" for x in segments)+'\n',encoding='utf-8-sig')
    (out/'desifre.json').write_text(json.dumps({'video':source.name,'model':model,'donanim':device,'language':'tr','text':transcript,'segments':segments},ensure_ascii=False,indent=2),encoding='utf-8')
    return out,transcript

def find_cli():
    return validated_cli(ENGINE_DIR)

def get_ffmpeg():
    path=shutil.which('ffmpeg')
    if path: return path
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError('FFmpeg bulunamadı. CMD içinde: py -m pip install imageio-ffmpeg') from exc

LOGO_WEBP = (
    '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'
    'AAAA'
)

# Interface palette and embedded brand image.
BG='#080f1b'; PANEL='#111d2d'; CARD='#15263a'; EDGE='#2a4057'
TEXT='#edf5ff'; MUTED='#a0b5ca'; CYAN='#41d9f6'; RED='#d44c62'

def make_logo(master, size):
    """Display the supplied logo from its embedded original WebP bytes."""
    from PIL import Image, ImageTk
    original=Image.open(io.BytesIO(base64.b64decode(LOGO_WEBP)))
    original.thumbnail((size,size),Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(original,master=master)

def mix(a,b,t):
    x=tuple(int(a[i:i+2],16) for i in (1,3,5));y=tuple(int(b[i:i+2],16) for i in (1,3,5))
    return '#'+''.join(f'{round(c+(d-c)*t):02x}' for c,d in zip(x,y))

class GlowButton(tk.Canvas):
    """Keyboard-accessible rounded button with smooth hover and press transitions."""
    def __init__(self,parent,label,command,primary=False,danger=False,width=None):
        self.label=label;self.command=command
        self.normal=('#126d91' if primary else '#51283a' if danger else '#21374e')
        self.hover=('#1593b7' if primary else '#914356' if danger else '#34536e')
        self.pressed=('#095373' if primary else '#3d2230' if danger else '#192b3e')
        self.border=CYAN if primary else RED if danger else '#3c5c77'
        self.current=self.normal;self.disabled=False;self.inside=False;self.down=False;self.focused=False
        self.timer=None
        self.w=width or max(125,len(label)*8+38)
        super().__init__(parent,width=self.w,height=42,background=parent.cget('bg'),highlightthickness=0,bd=0,cursor='hand2',takefocus=1)
        self.bind('<Enter>',self.enter);self.bind('<Leave>',self.leave)
        self.bind('<ButtonPress-1>',self.press);self.bind('<ButtonRelease-1>',self.release)
        self.bind('<FocusIn>',lambda e:self.focus(True));self.bind('<FocusOut>',lambda e:self.focus(False))
        self.bind('<Return>',self.key);self.bind('<space>',self.key);self.draw()
    def rounded(self,x1,y1,x2,y2,r,**kw):
        coords=[x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1]
        self.create_polygon(coords,smooth=True,splinesteps=24,**kw)
    def draw(self):
        self.delete('all')
        if self.inside and not self.disabled:
            self.rounded(1,1,self.w-1,41,12,fill=mix(BG,self.border,.28),outline='')
        self.rounded(3,3,self.w-3,39,10,fill=self.current,outline='#29394c' if self.disabled else self.border if self.inside or self.focused else mix(self.border,self.normal,.55),width=2 if self.focused else 1)
        self.create_text(self.w/2,20,text=self.label,fill='#60798f' if self.disabled else TEXT,font=('Segoe UI',10,'bold'))
    def motion(self,target):
        if self.timer is not None:self.after_cancel(self.timer);self.timer=None
        start=self.current
        def step(i):
            self.current=mix(start,target,i/6);self.draw()
            self.timer=self.after(17,lambda:step(i+1)) if i<6 else None
        step(1)
    def enter(self,event):
        self.inside=True
        if not self.disabled:self.motion(self.pressed if self.down else self.hover)
    def leave(self,event):
        self.inside=False
        if not self.disabled:self.motion(self.normal)
    def press(self,event):
        if self.disabled:return
        self.down=True;self.focus_set();self.motion(self.pressed)
    def release(self,event):
        if self.disabled:return
        active=self.down and 0<=event.x<self.w and 0<=event.y<42
        self.down=False;self.motion(self.hover if self.inside else self.normal)
        if active:self.command()
    def key(self,event):
        if not self.disabled:self.command()
        return 'break'
    def focus(self,flag):
        self.focused=flag;self.draw()
    def config(self,cnf=None,**kw):
        state=kw.pop('state',None)
        if state is not None:
            self.disabled=state=='disabled';self.down=False
            super().configure(cursor='arrow' if self.disabled else 'hand2',takefocus=0 if self.disabled else 1)
            self.motion('#1a2738' if self.disabled else self.hover if self.inside else self.normal)
        if cnf is not None or kw:return super().configure(cnf,**kw)
    configure=config

class App:
    def __init__(self,root,drag):
        self.root=root;self.q=queue.Queue();self.cancel=threading.Event()
        self.proc=None;self.lock=threading.Lock();self.busy=False;self.closing=False
        self.cli=find_cli();self.source=None;self.folder=None
        self.model=tk.StringVar(value=next(iter(MODELS)));self.device=tk.StringVar(value='AMD Vulkan (otomatik CPU yedek)')
        self.status=tk.StringVar(value='Video seçin; deşifre otomatik başlayacak.')
        self.filename=tk.StringVar(value='MP4, MOV, MKV, MP3, WAV ve diğerleri')
        self.engine=tk.StringVar(value='Motor hazır' if self.cli else 'İlk videoda otomatik kurulum')
        self.percent=tk.StringVar(value='0%')
        root.title('Ebubekir Bastama | AI Deşifre');root.geometry('1050x740');root.minsize(820,660);root.configure(bg=BG)
        style=ttk.Style(root);style.theme_use('clam')
        style.configure('TProgressbar',troughcolor='#223349',background=CYAN,lightcolor=CYAN,darkcolor=CYAN,bordercolor=BG,thickness=8)
        style.configure('TCombobox',fieldbackground=CARD,background='#243b52',foreground=TEXT,arrowcolor=CYAN,bordercolor=EDGE,lightcolor=EDGE,darkcolor=EDGE,padding=7)
        style.map('TCombobox',fieldbackground=[('readonly',CARD),('disabled','#172535')],foreground=[('readonly',TEXT),('disabled',MUTED)],selectbackground=[('readonly',CARD)],selectforeground=[('readonly',TEXT)])
        root.option_add('*TCombobox*Listbox.background',CARD);root.option_add('*TCombobox*Listbox.foreground',TEXT)
        root.option_add('*TCombobox*Listbox.selectBackground','#126d91');root.option_add('*TCombobox*Listbox.selectForeground',TEXT)
        style.configure('Vertical.TScrollbar',background='#2b4760',troughcolor=PANEL,bordercolor=PANEL,arrowcolor=MUTED)
        header=tk.Frame(root,bg=PANEL,padx=24,pady=8);header.pack(fill='x')
        self.logo=make_logo(root,105);root.iconphoto(True,self.logo)
        tk.Label(header,image=self.logo,bg=PANEL).pack(side='left',padx=(0,17))
        brand=tk.Frame(header,bg=PANEL);brand.pack(side='left',fill='x',expand=True,pady=10)
        tk.Label(brand,text='EBUBEKİR BASTAMA',font=('Segoe UI',22,'bold'),bg=PANEL,fg=TEXT).pack(anchor='w')
        tk.Label(brand,text='AI DEŞİFRE',font=('Segoe UI',12,'bold'),bg=PANEL,fg=CYAN).pack(anchor='w',pady=(3,0))
        tk.Label(header,text='AMD RX 580  /  VULKAN',font=('Segoe UI',10,'bold'),bg=CARD,fg=CYAN,padx=13,pady=9).pack(side='right')
        tk.Frame(root,bg='#1b7597',height=2).pack(fill='x')
        body=tk.Frame(root,bg=BG,padx=24,pady=17);body.pack(fill='both',expand=True)
        tk.Label(body,textvariable=self.engine,bg=BG,fg=MUTED,font=('Segoe UI',10),justify='left').pack(anchor='w')
        box=tk.Frame(body,bg=PANEL,highlightthickness=2,highlightbackground=EDGE,padx=15,pady=10);box.pack(fill='x',pady=(8,13))
        title=tk.Label(box,text='Videoyu buraya sürükle' if drag else 'Video veya ses dosyası seç',font=('Segoe UI',16,'bold'),fg=TEXT,bg=PANEL);title.pack()
        filename=tk.Label(box,textvariable=self.filename,font=('Segoe UI',10),fg=MUTED,bg=PANEL,wraplength=740);filename.pack(pady=(4,8))
        self.selectbtn=GlowButton(box,'＋  Dosya seç',self.browse,primary=True,width=170);self.selectbtn.pack()
        if drag:
            from tkinterdnd2 import DND_FILES
            def over(e):
                if not self.busy:box.config(highlightbackground=CYAN)
                return e.action
            def leave(e):box.config(highlightbackground=EDGE);return e.action
            def drop(e):box.config(highlightbackground=EDGE);self.drop(e);return e.action
            for widget in (box,title,filename,self.selectbtn):
                widget.drop_target_register(DND_FILES);widget.dnd_bind('<<DropEnter>>',over);widget.dnd_bind('<<DropLeave>>',leave);widget.dnd_bind('<<Drop>>',drop)
        opts=tk.Frame(body,bg=BG);opts.pack(fill='x',pady=(0,11))
        left=tk.Frame(opts,bg=BG);left.pack(side='left',fill='x',expand=True,padx=(0,12))
        right=tk.Frame(opts,bg=BG);right.pack(side='left',fill='x',expand=True)
        tk.Label(left,text='Yapay zekâ modeli',bg=BG,fg=MUTED,font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(0,4))
        tk.Label(right,text='Donanım',bg=BG,fg=MUTED,font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(0,4))
        self.modelbox=ttk.Combobox(left,textvariable=self.model,values=list(MODELS),width=29,state='readonly',font=('Segoe UI',10));self.modelbox.pack(fill='x')
        self.devicebox=ttk.Combobox(right,textvariable=self.device,values=['AMD Vulkan (otomatik CPU yedek)','Yalnız CPU'],width=30,state='readonly',font=('Segoe UI',10));self.devicebox.pack(fill='x')
        actions=tk.Frame(body,bg=BG);actions.pack(fill='x')
        self.startbtn=GlowButton(actions,'Yeniden başlat',self.begin,primary=True,width=145);self.startbtn.pack(side='left');self.startbtn.config(state='disabled')
        self.stopbtn=GlowButton(actions,'Durdur',self.stop,danger=True,width=105);self.stopbtn.pack(side='left',padx=7);self.stopbtn.config(state='disabled')
        self.folderbtn=GlowButton(actions,'Çıktı klasörü',self.open_folder,width=138);self.folderbtn.pack(side='right');self.folderbtn.config(state='disabled')
        self.copybtn=GlowButton(actions,'Metni kopyala',self.copy,width=145);self.copybtn.pack(side='right',padx=7);self.copybtn.config(state='disabled')
        progressrow=tk.Frame(body,bg=BG);progressrow.pack(fill='x',pady=(9,2))
        tk.Label(progressrow,textvariable=self.status,bg=BG,fg=MUTED,font=('Segoe UI',10),wraplength=700,justify='left').pack(side='left',fill='x',expand=True)
        tk.Label(progressrow,textvariable=self.percent,bg=BG,fg=CYAN,font=('Segoe UI',13,'bold')).pack(side='right',padx=(8,0))
        self.bar=ttk.Progressbar(body,maximum=100);self.bar.pack(fill='x',pady=(3,12))
        f=tk.Frame(body,bg=PANEL,highlightbackground=EDGE,highlightthickness=1);f.pack(fill='both',expand=True)
        tk.Label(f,text='DEŞİFRE METNİ',font=('Segoe UI',10,'bold'),fg=CYAN,bg=PANEL,padx=13,pady=7).pack(fill='x',anchor='w')
        tk.Frame(f,bg=EDGE,height=1).pack(fill='x')
        text_frame=tk.Frame(f,bg=PANEL);text_frame.pack(fill='both',expand=True)
        scroll=ttk.Scrollbar(text_frame);scroll.pack(side='right',fill='y')
        self.text=tk.Text(text_frame,wrap='word',font=('Segoe UI',11),bg=PANEL,fg=TEXT,insertbackground=CYAN,selectbackground='#126d91',selectforeground=TEXT,relief='flat',padx=15,pady=10,yscrollcommand=scroll.set,state='disabled',highlightthickness=0);self.text.pack(fill='both',expand=True);scroll.config(command=self.text.yview)
        root.protocol('WM_DELETE_WINDOW',self.close);root.after(100,self.poll)

    def drop(self,event):
        paths=self.root.tk.splitlist(event.data)
        if paths:self.select(paths[0])
    def browse(self):
        p=filedialog.askopenfilename(filetypes=[('Video ve ses',' '.join('*'+e for e in sorted(MEDIA))),('Tüm dosyalar','*.*')])
        if p:self.select(p)
    def select(self,path):
        if self.busy:return
        p=Path(path)
        if not p.is_file() or p.suffix.lower() not in MEDIA:
            messagebox.showerror('Dosya','Desteklenen bir video veya ses dosyası seçin.');return
        self.source=p.resolve();self.filename.set(p.name);self.startbtn.config(state='normal');self.begin()
    def set_text(self,text,append=False):
        self.text.config(state='normal')
        if not append:self.text.delete('1.0','end')
        self.text.insert('end',text);self.text.see('end');self.text.config(state='disabled')
    def copy(self):
        self.root.clipboard_clear();self.root.clipboard_append(self.text.get('1.0','end-1c'));self.status.set('Metin panoya kopyalandı.')
    def open_folder(self):
        if self.folder:
            if os.name=='nt':os.startfile(self.folder)
            else:subprocess.Popen(['xdg-open',str(self.folder)])
    def begin(self):
        if self.busy or not self.source:return
        self.cancel.clear();self.busy=True;self.folder=None;self.set_text('');self.percent.set('…')
        for b in (self.selectbtn,self.startbtn,self.copybtn,self.folderbtn,self.modelbox,self.devicebox):b.config(state='disabled')
        self.stopbtn.config(state='normal');self.bar.config(mode='indeterminate');self.bar.start(10)
        threading.Thread(target=self.work,args=(self.source,self.cli,self.model.get(),self.device.get()),daemon=True).start()
    def notify(self,k,v):self.q.put((k,v))
    def check(self):
        if self.cancel.is_set():raise Cancelled()
    def execute(self,cmd,cwd=None,on_line=None):
        self.check();tail=[]
        with self.lock:
            self.check()
            self.proc=subprocess.Popen([str(x) for x in cmd],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace',text=True,creationflags=HIDE)
            proc=self.proc
        try:
            for line in proc.stdout:
                self.check();line=line.strip();tail=(tail+[line])[-18:]
                if on_line:on_line(line)
            code=proc.wait();self.check()
            if code:raise RuntimeError(f'İşlem çıkış kodu {code}\n'+'\n'.join(tail))
            return tail
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            proc.stdout.close()
            with self.lock:self.proc=None
    def work(self,source,cli,choice,device):
        try:
            cli=engine_file(self.notify,self.cancel)
            self.notify('engine','Vulkan motoru hazır · yerel çalışıyor')
            model=model_file(choice,self.notify,self.cancel);self.check()
            self.notify('status','Videodan ses çıkarılıyor…')
            with tempfile.TemporaryDirectory(prefix='eb-desifre-') as temp:
                temp=Path(temp);wav=temp/'audio.wav';result=temp/'result'
                self.execute([get_ffmpeg(),'-nostdin','-hide_banner','-loglevel','error','-y','-i',source,'-map','0:a:0','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',wav])
                wanted=['cpu'] if device=='Yalnız CPU' else ['gpu','cpu']
                for mode in wanted:
                    self.check()
                    self.notify('phase','Vulkan GPU ile model çalıştırılıyor…' if mode=='gpu' else 'CPU ile çözümleme yapılıyor…')
                    started=time.monotonic();gpu_seen=False;first_progress=None
                    def log(line):
                        nonlocal gpu_seen,first_progress
                        low=line.lower()
                        if ('using' in low and ('vulkan' in low or 'radeon' in low)) or ('backend' in low and 'vulkan' in low):
                            gpu_seen=True
                        match=re.search(r'progress\s*=\s*(\d+)\s*%',line,re.I)
                        if match:
                            pct=min(99,int(match[1]))
                            now=time.monotonic()
                            if first_progress is None:first_progress=(pct,now)
                            p0,t0=first_progress
                            remains=(now-t0)*(100-pct)/(pct-p0) if pct>p0 else None
                            eta=f' · Tahmini kalan {int(remains//60)} dk {int(remains%60)} sn' if remains is not None else ''
                            self.notify('progress',(pct,f'Deşifre %{pct}'+eta))
                        elif re.match(r'^\[\d{2}:\d{2}:\d{2}',line):
                            self.notify('line',line+'\n')
                    cmd=[cli,'-m',model,'-f',wav,'-l','tr','-t','4','-bs','5','-nfa','-pp','-osrt','-of',result]
                    if mode=='cpu':cmd.append('-ng')
                    try:
                        srt=result.with_suffix('.srt')
                        if srt.exists():srt.unlink()
                        self.execute(cmd,cwd=cli.parent,on_line=log)
                        if not srt.exists():raise RuntimeError('Whisper altyazı dosyası oluşturmadı.')
                        actual='CPU' if mode=='cpu' else ('Vulkan' if gpu_seen else 'GPU modu (Vulkan kullanımı doğrulanamadı)')
                        folder,transcript=export_results(source,srt,model.name,actual)
                        self.notify('done',(folder,transcript,actual));return
                    except Cancelled:raise
                    except Exception as exc:
                        if mode=='gpu':
                            self.notify('phase','GPU işlemi başarısız. Aynı model CPU ile deneniyor (yavaş olabilir)…')
                            continue
                        raise
        except Cancelled:self.notify('cancelled',None)
        except Exception as exc:self.notify('error',str(exc))
    def stop(self):
        self.cancel.set();self.status.set('Durduruluyor…')
        with self.lock:
            if self.proc is not None and self.proc.poll() is None:self.proc.kill()
    def finish(self):
        self.busy=False;self.bar.stop();self.bar.config(mode='determinate')
        for b in (self.selectbtn,self.startbtn):b.config(state='normal')
        self.modelbox.config(state='readonly');self.devicebox.config(state='readonly');self.stopbtn.config(state='disabled')
    def poll(self):
        try:
            for _ in range(200):
                k,v=self.q.get_nowait()
                if k=='status':self.status.set(v)
                elif k=='engine':self.engine.set(v)
                elif k=='phase':
                    self.percent.set('…');self.set_text('');self.bar.config(mode='indeterminate');self.bar.start(10);self.status.set(v)
                elif k=='progress':
                    self.bar.stop();self.bar.config(mode='determinate');self.bar['value']=v[0];self.percent.set(f'{v[0]}%');self.status.set(v[1])
                elif k=='line':self.set_text(v,True)
                elif k=='done':
                    self.finish();self.folder=v[0];self.set_text(v[1]);self.bar['value']=100;self.percent.set('100%')
                    self.status.set('Tamamlandı · '+v[2]+' · TXT, SRT, JSON kaydedildi.')
                    self.copybtn.config(state='normal');self.folderbtn.config(state='normal')
                elif k=='error':
                    self.finish();self.status.set('Deşifre başarısız.');self.bar['value']=0;self.percent.set('0%')
                    if not self.closing:messagebox.showerror('Hata',v)
                elif k=='cancelled':
                    self.finish();self.status.set('Durduruldu.');self.bar['value']=0;self.percent.set('0%')
        except queue.Empty:pass
        if self.closing and not self.busy:self.root.destroy()
        else:self.root.after(100,self.poll)
    def close(self):
        if self.busy:
            if messagebox.askyesno('Çıkış','Devam eden işlem durdurulsun mu?'):self.closing=True;self.stop()
        else:self.root.destroy()

def bootstrap():
    missing=[name for name in ('tkinterdnd2','imageio_ffmpeg','PIL') if importlib.util.find_spec(name) is None]
    if not missing:return False
    # No global Python changes, no administrator rights. Restart in the dedicated environment.
    root=tk.Tk();root.title('Ebubekir Bastama · İlk kurulum');root.geometry('570x205');root.resizable(False,False);root.configure(bg=BG)
    tk.Label(root,text='EBUBEKİR BASTAMA / Otomatik kurulum',font=('Segoe UI',16,'bold'),bg=BG,fg=CYAN).pack(pady=(24,7))
    status=tk.StringVar(value='Program için gerekli Python bileşenleri hazırlanıyor…')
    tk.Label(root,textvariable=status,wraplength=510,justify='left',bg=BG,fg=TEXT).pack(pady=8)
    bar=ttk.Progressbar(root,mode='indeterminate',length=490);bar.pack(pady=7);bar.start(12)
    state=queue.Queue()
    envdir=DATA/'python-env'
    exe=envdir/'Scripts'/'python.exe' if os.name=='nt' else envdir/'bin'/'python'
    def install():
        try:
            if not exe.is_file():
                state.put(('status','Yerel Python ortamı oluşturuluyor…'))
                proc=subprocess.run([sys.executable,'-m','venv',str(envdir)],capture_output=True,text=True,errors='replace',creationflags=HIDE)
                if proc.returncode:raise RuntimeError(proc.stderr or proc.stdout or 'Python ortamı oluşturulamadı.')
            check=subprocess.run([str(exe),'-c','import tkinterdnd2, imageio_ffmpeg, PIL'],capture_output=True,creationflags=HIDE)
            if check.returncode:
                state.put(('status','Arayüz, logo ve FFmpeg bileşenleri otomatik yükleniyor…'))
                proc=subprocess.run([str(exe),'-m','pip','install','--disable-pip-version-check','tkinterdnd2','imageio-ffmpeg','pillow'],capture_output=True,text=True,errors='replace',creationflags=HIDE)
                if proc.returncode:raise RuntimeError((proc.stderr or proc.stdout)[-1800:])
            proc=subprocess.run([str(exe),'-c','import tkinterdnd2, imageio_ffmpeg, PIL'],capture_output=True,text=True,errors='replace',creationflags=HIDE)
            if proc.returncode:raise RuntimeError(proc.stderr or 'Bağımlılıklar doğrulanamadı.')
            launcher=exe.with_name('pythonw.exe') if os.name=='nt' else exe
            subprocess.Popen([str(launcher if launcher.exists() else exe),str(Path(__file__).resolve())],creationflags=HIDE)
            state.put(('done',None))
        except Exception as exc:state.put(('error',str(exc)))
    threading.Thread(target=install,daemon=True).start()
    def poll():
        try:
            while True:
                kind,value=state.get_nowait()
                if kind=='status':status.set(value)
                elif kind=='done':root.destroy();return
                elif kind=='error':
                    bar.stop();messagebox.showerror('Otomatik kurulum başarısız',value,parent=root);root.destroy();return
        except queue.Empty:pass
        root.after(150,poll)
    def close():
        if messagebox.askyesno('Kurulum','Kurulum henüz devam ediyor. Pencereyi kapatmak istediğinizden emin misiniz?'):
            root.destroy()
    root.protocol('WM_DELETE_WINDOW',close);root.after(100,poll);root.mainloop();return True

def main():
    if sys.version_info < (3,10):
        root=tk.Tk();root.withdraw();messagebox.showerror('Python','Python 3.10 veya daha yeni bir sürüm gerekir.');root.destroy();return
    if bootstrap():return
    try:
        from tkinterdnd2 import TkinterDnD
        root=TkinterDnD.Tk();drag=True
    except Exception:
        root=tk.Tk();drag=False
    App(root,drag);root.mainloop()
if __name__=='__main__':main()
