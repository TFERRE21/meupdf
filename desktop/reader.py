import os, sys, math, io, tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox as mb, simpledialog
from pathlib import Path
from PIL import Image, ImageTk
import pypdfium2 as pdf
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

INK='#102440'
BLUE='#215adc'
BG='#e4e9f1'
RED='#de354f'


def pages_of(spec,total):
    if not spec.strip():return list(range(total))
    result=[]
    for part in spec.split(','):
        m=re.fullmatch(r'\s*(\d+)(?:\s*-\s*(\d+))?\s*',part)
        if not m:raise ValueError('Use números e intervalos, como 1, 3-5.')
        a=int(m[1]);b=int(m[2] or a)
        if min(a,b)<1 or max(a,b)>total:raise ValueError(f'Escolha páginas de 1 a {total}.')
        step=1 if b>=a else -1
        result.extend(range(a-1,b-1+step,step))
        if len(result)>max(5000,total):raise ValueError('Muitas páginas.')
    return result

def render_output(doc,index):
    page=doc[index]
    try:
        w,h=page.get_size()
        bm=page.render(scale=min(3.0,math.sqrt(16000000/(w*h)),7200/max(w,h)))
        try:return bm.to_pil().convert('RGB')
        finally:bm.close()
    finally:page.close()

def send_print(doc,name,pages,copies):
    import ctypes as ct
    from ctypes import wintypes as wt
    from PIL import ImageWin
    g=ct.windll.gdi32
    class Info(ct.Structure):
        _fields_=[('cbSize',ct.c_int),('doc',wt.LPCWSTR),('output',wt.LPCWSTR),('datatype',wt.LPCWSTR),('flags',wt.DWORD)]
    g.CreateDCW.restype=wt.HDC
    handle=g.CreateDCW('WINSPOOL',name,None,None)
    if not handle:raise OSError('Não foi possível acessar a impressora.')
    dc=wt.HDC(handle);started=False
    try:
        w,h=g.GetDeviceCaps(dc,8),g.GetDeviceCaps(dc,10)
        info=Info(ct.sizeof(Info),'Oolivo PDF',None,None,0)
        if g.StartDocW(dc,ct.byref(info))<=0:raise OSError('Impressão cancelada ou impressora indisponível.')
        started=True
        for _ in range(copies):
            for i in pages:
                im=render_output(doc,i)
                if (im.width>im.height)!=(w>h):im=im.transpose(Image.Transpose.ROTATE_90)
                fit=min(w/im.width,h/im.height)
                x,y=int((w-fit*im.width)/2),int((h-fit*im.height)/2)
                if g.StartPage(dc)<=0:raise OSError('Falha ao iniciar página.')
                ImageWin.Dib(im).draw(handle,(x,y,w-x,h-y))
                if g.EndPage(dc)<=0:raise OSError('Falha ao enviar página.')
        if g.EndDoc(dc)<=0:raise OSError('Falha ao concluir impressão.')
        started=False
    finally:
        if started:g.AbortDoc(dc)
        g.DeleteDC(dc)

def export(src,dst,password,marks,indices=None,turn=0,new_password=None):
    r=PdfReader(src)
    if r.is_encrypted and not r.decrypt(password): raise ValueError('Senha inválida')
    w=PdfWriter(clone_from=r)
    for index,items in marks.items():
        if not items: continue
        page=w.pages[index]
        if page.rotation: page.transfer_rotation_to_content()
        box=page.cropbox
        width,height=float(box.width),float(box.height)
        buf=io.BytesIO()
        c=Canvas(buf,pagesize=(width,height))
        for kind,pts,label,*style in items:
            color,size,stroke,bold=style or (INK,13,2,False)
            coords=[(x*width,(1-y)*height) for x,y in pts]
            x,y=coords[0]; a,b=coords[-1]
            c.saveState()
            c.setLineCap(1); c.setLineJoin(1); c.setLineWidth(stroke)
            c.setStrokeColor(HexColor(color)); c.setFillColor(HexColor(color))
            if kind=='Grifar':
                c.setFillColor(HexColor('#ffda18')); c.setFillAlpha(.38)
                c.rect(min(x,a),min(y,b),abs(a-x),abs(b-y),stroke=0,fill=1)
            elif kind=='Texto':
                c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
                for j,line in enumerate(label.splitlines()):c.drawString(x,y-size*(1+j*1.2),line)
            elif kind=='Retângulo':c.rect(min(x,a),min(y,b),abs(x-a),abs(y-b))
            elif kind=='Elipse':c.ellipse(min(x,a),min(y,b),max(x,a),max(y,b))
            elif kind=='Riscar':c.line(x,y,a,y)
            elif kind=='Caneta':
                for p,q in zip(coords,coords[1:]): c.line(*p,*q)
            elif kind=='Sublinhar': c.line(x,y,a,y)
            else:
                c.line(x,y,a,b); angle=math.atan2(b-y,a-x)
                for d in [-.48,.48]:c.line(a,b,a-10*math.cos(angle+d),b-10*math.sin(angle+d))
            c.restoreState()
        c.showPage(); c.save();buf.seek(0)
        page.merge_translated_page(PdfReader(buf).pages[0],float(box.left),float(box.bottom))
    if indices is not None:
        if turn:
            for i in set(indices):w.pages[i].rotate(turn)
        else:
            part=PdfWriter()
            for i in indices:part.add_page(w.pages[i])
            w=part
    if new_password or r.is_encrypted:w.encrypt(new_password or password,algorithm='AES-256')
    if isinstance(dst,io.BytesIO):
        w.write(dst);return
    with open(dst,'xb') as f:
        try:w.write(f)
        except Exception:
            f.close();os.unlink(dst);raise


import hashlib, base64, winreg, webbrowser, urllib.parse
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
PUBLIC=bytes.fromhex('f7e785605a36149dd93f491159ccc0739596d6f882d77d31790394428dac9ed2')
CHECKOUT='https://rotabr.vps11710.panel.icontainer.work/oolivo'
SUPPORT='tjesusferreira19@gmail.com'
def device():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Cryptography',0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as k:
        guid=winreg.QueryValueEx(k,'MachineGuid')[0]
    return hashlib.sha256(('oolivo:win:'+guid).encode()).hexdigest()[:16].upper()
def valid(code,token,key=PUBLIC):
    try:
        compact=''.join(token.split())
        if not compact.startswith('OP1-'):return False
        Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(compact[4:],validate=True),('oolivo-win-pro-1:'+code).encode())
        return True
    except Exception:return False


import queue, threading, json, urllib.request, re, tempfile
VERSION='2.1.0'
CHANNEL='https://github.com/TFERRE21/meupdf/releases/download/oolivo-windows/'
def remote(url,body=None):
    req=urllib.request.Request(url,data=json.dumps(body).encode() if body else None,headers={'User-Agent':'Oolivo-PDF-Windows/'+VERSION,'Content-Type':'application/json','Cache-Control':'no-cache'})
    with urllib.request.urlopen(req,timeout=12) as r:
        return json.loads(r.read(16384))
def newer(item):
    ver=item['version']
    return bool(re.fullmatch(r'\d+\.\d+\.\d+',ver) and re.fullmatch('[0-9a-f]{64}',item['sha256']) and tuple(map(int,ver.split('.')))>tuple(map(int,VERSION.split('.'))))
def download(item):
    path=Path(tempfile.mkdtemp(prefix='Oolivo-'))/'Oolivo-PDF-Setup.exe'
    digest=hashlib.sha256()
    with urllib.request.urlopen(CHANNEL+'Oolivo-PDF-Setup.exe',timeout=40) as r,path.open('xb') as out:
        while chunk:=r.read(262144):
            if out.tell()+len(chunk)>170000000:raise ValueError()
            digest.update(chunk);out.write(chunk)
    if digest.hexdigest()!=item['sha256']:
        path.unlink();raise ValueError()
    return path

from study import Study
class Reader(Study):
    def __init__(self,root):
        self.r=root;root.title('Oolivo PDF');root.geometry('1140x790');root.minsize(760,520)
        root.configure(bg=BG);root.option_add('*Font','{Segoe UI} 10')
        self.doc=None;self.path=None;self.images={};self.layout=[];self.zoom=1;self.fit=True
        self.mode='Mover';self.buttons={};self.pending=None;self.full=False;self.drag=None;self.history=[];self.marks={};self.single=False
        self.code=device();self.lic=Path(os.environ['LOCALAPPDATA'])/'Oolivo'/'pro.key'
        try:self.pro=valid(self.code,self.lic.read_text())
        except OSError:self.pro=False
        self.manual=self.pro;self.order=self.lic.with_name('checkout.dat');self.receipt=self.lic.with_name('active.dat')
        if CHECKOUT and not self.pro and self.order.exists():
            self.pro=self.recover();root.after(2000,lambda:self.verify_order(30 if not self.pro else 0))
        self.demo=False;self.future=[];self.color=INK;self.fontsize=14;self.pen=2;self.bold=False;self.saved={};self.folded=False
        root.geometry('1240x780');root.minsize(840,570);root.configure(bg='#dce5f2')
        self.top=tk.Frame(root,bg='white',padx=13,pady=10);self.top.pack(fill='x')
        logo=tk.Canvas(self.top,width=32,height=34,bg='white',highlightthickness=0);logo.pack(side='left')
        logo.create_polygon(4,3,21,3,29,11,29,31,4,31,fill=BLUE)
        logo.create_polygon(20,3,20,13,29,11,fill='#91bfff')
        logo.create_polygon(4,30,11,17,28,12,28,30,fill='#3986ff')
        tk.Label(self.top,text=' Oolivo PDF  ',font=('Segoe UI',15,'bold'),bg='white',fg=INK).pack(side='left')
        def button(p,label,cmd,color='white',fg=INK,side='left'):
            b=tk.Button(p,text=label,command=cmd,bg=color,fg=fg,activebackground='#dce8ff',activeforeground=INK,relief='flat',cursor='hand2',padx=8,pady=7,bd=0,font=('Segoe UI',10,'bold'))
            b.pack(side=side,padx=2);return b
        self.mk=button
        self.buy=button(self.top,'♛  Comprar Pro' if not self.pro else '✓  Pro ativo',self.buy_now,INK,'white','right')
        self.actions=[]
        for label,short,glyph,cmd in [('Abrir PDF','Abrir','\ue8e5',self.open),('Salvar cópia','Salvar','\ue74e',self.save),('Imprimir','Imprimir','\ue749',self.print_pdf),('Converter','Converter','\ue8ab',self.converter),('Buscar','Buscar','\ue721',self.findtext),('Copiar','Copiar','\ue8c8',self.copy),('Ler em voz alta','Voz','\ue767',self.speak),('Tela cheia','F11','\ue740',self.toggle),('Mais','Mais','\ue712',self.more)]:
            c=tk.Canvas(self.top,height=38,highlightthickness=0,bg='white',cursor='hand2');c.pack(side='left',padx=1)
            self.actions.append((c,label,short,glyph,cmd))
            c.bind('<Button-1>',lambda e,f=cmd:f())
            c.bind('<Enter>',lambda e:e.widget.config(bg='#eff5ff'));c.bind('<Leave>',lambda e:e.widget.config(bg='white'))
        self.top.bind('<Configure>',self.topsize)
        self.bar=tk.Frame(root,bg='white',padx=8)
        self.hint=tk.Label(self.bar,bg='white',fg='#516885')
        self.bottom=tk.Frame(root,bg='white',pady=3,padx=8);self.bottom.pack(side='bottom',fill='x',pady=(1,0))
        p=self.bottom
        button(p,'‹',lambda:self.go(self.current()-1))
        self.num=tk.Entry(p,width=4,justify='center',relief='flat',bg='#edf3fc');self.num.pack(side='left');self.num.bind('<Return>',lambda e:self.jump())
        self.count=tk.Label(p,text='/ 0',bg='white');self.count.pack(side='left')
        button(p,'›',lambda:self.go(self.current()+1))
        self.switch=button(p,'Página única',self.change)
        button(p,'−',lambda:self.scale(.85))
        self.ratio=button(p,'100%',lambda:self.scale(0))
        button(p,'+',lambda:self.scale(1.18))
        button(p,'Ajustar largura',lambda:self.scale(0))
        button(p,'Estudo',self.study,BLUE,'white');button(p,'Biblioteca',self.library,'#eaf2ff',BLUE)
        button(p,'Atualizar',self.update,'white',BLUE,'right')
        button(p,'☰',self.collapse,'white',BLUE,'right')
        self.status=tk.Label(p,bg='white',fg=BLUE);self.status.pack(side='right',padx=4)
        self.rail=tk.Frame(root,bg='white',padx=11,pady=3)
        self.rail.pack(side='left',fill='y',pady=1,padx=(0,1))
        def title(s):
            tk.Label(self.rail,text=s,bg='white',fg=INK,font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(5,4))
        heading=tk.Frame(self.rail,bg='white');heading.pack(fill='x',pady=3)
        tk.Label(heading,text='Ferramentas',bg='white',fg=INK,font=('Segoe UI',10,'bold')).pack(side='left')
        self.plan=tk.Label(heading,text='PRO' if self.pro else 'FREE',fg=BLUE,bg='#e7efff',font=('Segoe UI',9,'bold'),padx=6);self.plan.pack(side='right')
        tile=tk.Frame(self.rail,bg='white');tile.pack()
        for j,(m,symbol) in enumerate(zip(['Mover','Texto','Grifar','Caneta','Sublinhar','Seta','Retângulo','Elipse','Riscar','Borracha'],['\ue7c2','\ue8d2','\ue7e6','\ue70f','\ue8dc','\ue8a7','\ue739','\uecca','\uede0','\ue75c'])):
            b=tk.Canvas(tile,width=91,height=54,highlightthickness=0,bg='white',cursor='hand2')
            b.grid(row=j//2,column=j%2,padx=2,pady=2);self.buttons[m]=(b,symbol)
            b.bind('<Button-1>',lambda e,name=m:self.setmode(name))
        title('Cor do traço e texto')
        palette=tk.Frame(self.rail,bg='white');palette.pack()
        self.swatches={}
        for col in [BLUE,'#1675ed','#d72c50','#048165','#983add','#d17200',INK]:
            t=tk.Canvas(palette,width=26,height=29,highlightthickness=0,bg='white',cursor='hand2');t.pack(side='left');t.bind('<Button-1>',lambda e,color=col:self.ink(color))
            self.swatches[col]=t
        self.ink(BLUE)
        title('Espessura do traço')
        pens=tk.Frame(self.rail,bg='white');pens.pack();self.pens={}
        for w in [1,2,4]:
            b=tk.Canvas(pens,width=58,height=43,bg='white',highlightthickness=0,cursor='hand2');b.pack(side='left',padx=2);self.pens[w]=b
            b.bind('<Button-1>',lambda e,n=w:self.stroke(n))
        self.stylebtn=tk.Button(self.rail,bg='#edf3ff',fg=BLUE,relief='flat',pady=3,text='Texto 14 pt   •   Traço 2 pt',command=self.style,cursor='hand2');self.stylebtn.pack(fill='x',pady=4)
        self.stroke(2)
        pack=tk.Frame(self.rail,bg='white');pack.pack()
        button(pack,'↶ Desfazer',self.undo);button(pack,'↷ Refazer',self.redo)
        self.badge=tk.Label(self.rail,bg='white',fg=BLUE,text='Edição Pro liberada' if self.pro else 'Licença e suporte',cursor='hand2');self.badge.pack(fill='x');self.badge.bind('<Button-1>',lambda e:self.purchase())
        self.area=tk.Frame(root);self.area.pack(fill='both',expand=True)
        self.v=ttk.Scrollbar(self.area,orient='vertical',command=self.ys);self.v.pack(side='right',fill='y')
        self.h=ttk.Scrollbar(self.area,orient='horizontal');self.h.pack(side='bottom',fill='x')
        self.cv=tk.Canvas(self.area,bg=BG,highlightthickness=0,yscrollcommand=self.v.set,xscrollcommand=self.h.set)
        self.cv.pack(fill='both',expand=True);self.h.config(command=self.cv.xview)
        cv=self.cv;cv.bind('<Configure>',self.resize);cv.bind('<MouseWheel>',self.wheel)
        cv.bind('<Button-1>',self.down);cv.bind('<B1-Motion>',self.move);cv.bind('<ButtonRelease-1>',self.up)
        cv.bind('<Double-Button-1>',lambda e:self.open() if not self.doc else None)
        for k,f in [('Control-Shift-C',self.converter),('Control-p',self.print_pdf),('Control-g',self.goto_page),('Control-y',self.redo),('Control-f',self.findtext),('Control-o',self.open),('Control-s',self.save),('Control-z',self.undo),('F11',self.toggle),('Escape',lambda:self.toggle() if self.full else self.setmode('Mover')),('Next',lambda:self.go(self.current()+1)),('Prior',lambda:self.go(self.current()-1)),('Down',lambda:self.ys('scroll',1,'units')),('Up',lambda:self.ys('scroll',-1,'units'))]:
            root.bind('<'+k+'>',lambda e,fn=f:fn())
        root.protocol('WM_DELETE_WINDOW',self.close);self.setmode('Mover');self.voice=None
        self.init_study()
    def roundbox(self,c,x,y,a,b,r,color,border='',tag='shape'):
        c.create_polygon(x+r,y,a-r,y,a,y,a,y+r,a,b-r,a,b,a-r,b,x+r,b,x,b,x,b-r,x,y+r,x,y,smooth=True,splinesteps=25,fill=color,outline=border,tags=tag)
    def converter(self):
        from conversions import convert,FORMATS
        d=tk.Toplevel(self.r);d.title('Oolivo • Converter arquivos');d.transient(self.r);d.grab_set()
        head=tk.Frame(d,bg=INK,padx=22,pady=12);head.pack(fill='x')
        tk.Label(head,text='Converter   /   PDF para JPG grátis',bg=INK,fg='white',font=('Segoe UI',16,'bold')).pack(anchor='w')
        p=tk.Frame(d,bg='white',padx=22,pady=16);p.pack(fill='both')
        def label(s):tk.Label(p,text=s,bg='white',fg=INK,wraplength=440,justify='left').pack(anchor='w',pady=6)
        label('Arquivo original • PDF, Word (.docx), Excel (.xlsx), JPG, PNG ou TXT')
        path=tk.StringVar(value=self.path or '')
        ttk.Entry(p,textvariable=path,state='readonly',width=58).pack(fill='x')
        def choose():
            f=fd.askopenfilename(parent=d,filetypes=[('Documentos e imagens','*.pdf *.docx *.xlsx *.png *.jpg *.jpeg *.txt')])
            if f:path.set(f);options()
        tk.Button(p,text='Escolher outro arquivo',command=choose,relief='flat',bg='#eaf1ff',fg=BLUE,pady=6).pack(fill='x',pady=6)
        label('Converter para   •   PDF para JPG é gratuito')
        combo=ttk.Combobox(p,state='readonly');combo.pack(fill='x')
        names={'PDF':'PDF','DOCX':'Word (.docx)','XLSX':'Excel (.xlsx)','JPG':'Imagem JPG','PNG':'Imagem PNG','TXT':'Texto (.txt)'}
        def options():
            ext=Path(path.get()).suffix[1:].upper().replace('JPEG','JPG')
            combo['values']=[names[z]+('   • PRO' if not self.pro and (ext,z)!=('PDF','JPG') else '') for z in FORMATS if z!=ext and not (z=='TXT' and ext in ('PNG','JPG'))]
            combo.current(0)
            if ext=='PDF' and not self.pro:combo.set(names['JPG'])
        options()
        label('Conversão local do arquivo original. Salve suas anotações primeiro para incluí-las. JPG e PNG geram uma imagem por página.')
        label('O layout pode mudar. Planilhas usam valores salvos, sem fórmulas. Digitalizações entram no Word e Excel como imagens, sem OCR. O destino não terá senha.')
        def run():
            if not self.pro and not (Path(path.get()).suffix.lower()=='.pdf' and combo.get()==names['JPG']):
                d.destroy();self.purchase()
                if self.pro:self.converter()
                return
            src=Path(path.get())
            if not src.is_file():choose();return
            fmt=next(k for k,v in names.items() if v==combo.get().split('   • PRO')[0])
            pw=''
            if src.suffix.lower()=='.pdf':
                try:
                    file=PdfReader(str(src))
                    if file.is_encrypted:
                        if not mb.askyesno('Conversão','O arquivo de saída ficará sem senha. Continuar?',parent=d):return
                        pw=self.password if str(src)==str(Path(self.path or '')) else simpledialog.askstring('PDF protegido','Senha',show='*',parent=d)
                        if pw is None or not file.decrypt(pw):raise ValueError('Confira a senha.')
                except Exception as e:mb.showerror('PDF',str(e),parent=d);return
            ext='.'+fmt.lower()
            dest=fd.asksaveasfilename(parent=d,initialfile=src.stem+' - convertido'+ext,defaultextension=ext,filetypes=[(fmt,'*'+ext)],confirmoverwrite=False)
            if not dest:return
            d.config(cursor='watch');d.update_idletasks()
            try:
                files=convert(src,dest,fmt,pw)
                if mb.askyesno('Conversão concluída',f'{len(files)} arquivo(s) gerado(s).\n{files[0]}\n\nAbrir pasta?',parent=d):os.startfile(str(files[0].parent))
            except Exception as e:mb.showerror('Conversão',str(e),parent=d)
            finally:d.config(cursor='')
        tk.Button(p,text='Converter e salvar' if self.pro else 'Converter   •   Outros formatos são Pro',command=run,bg=BLUE,fg='white',relief='flat',pady=10,font=('Segoe UI',11,'bold')).pack(fill='x')
    def lock(self,c,x,y):
        c.create_oval(x-9,y-9,x+9,y+9,fill='#ffedba',outline='',tags='lock')
        c.create_arc(x-3,y-6,x+3,y+2,start=0,extent=180,style='arc',width=2,outline='#784403',tags='lock')
        c.create_rectangle(x-4,y-1,x+4,y+5,fill='#784403',outline='',tags='lock')
    def refresh_plan(self):
        self.plan.config(text='PRO' if self.pro else 'FREE',bg='#d8f7ed' if self.pro else '#e7efff',fg='#006b50' if self.pro else BLUE)
        self.setmode('Mover')
        self.topsize(self.top)
        if not self.doc:self.build()
    def more(self):
        menu=tk.Menu(self.r,tearoff=False,font=('Segoe UI',11))
        menu.add_command(label='Leitura e estudo',command=self.study)
        menu.add_command(label='Biblioteca   •   Ctrl+H',command=self.library)
        menu.add_command(label='Converter arquivos   •   PDF para JPG gratuito',command=self.converter)
        menu.add_command(label='Juntar PDFs',command=lambda:self.tools('merge'))
        menu.add_command(label='Dividir ou reordenar PDF',command=lambda:self.extra('extract'))
        for title,key in [('Converter em lote','batch'),('Compactar imagens','compress'),('Assinatura visual','sign'),('Marca-d’água','stamp'),('Excluir páginas','remove'),('Inserir PDF','insert')]:
            menu.add_command(label=title+('    • PRO' if not self.pro else ''),command=lambda k=key:self.tools(k) if self.pro else self.purchase())
        menu.add_command(label='Imprimir original     Ctrl+P',command=self.print_pdf)
        menu.add_command(label='Detalhes do PDF',command=self.details)
        menu.add_command(label='Ir para a página     Ctrl+G',command=self.goto_page)
        menu.add_separator()
        for label,op in [('Girar páginas','rotate'),('Exportar página em PNG','png'),('Criar PDF com senha','password')]:
            menu.add_command(label=label+('     • PRO' if not self.pro else ''),command=lambda op=op:self.extra(op))
        menu.add_separator()
        menu.add_command(label='Licença e suporte',command=self.purchase)
        menu.add_command(label='Verificar atualização',command=self.update)
        menu.tk_popup(self.r.winfo_pointerx(),self.r.winfo_pointery())
    def goto_page(self):
        if not self.doc:return
        n=simpledialog.askinteger('Ir para a página',f'Página de 1 a {len(self.doc)}',minvalue=1,maxvalue=len(self.doc))
        if n:self.go(n-1)
    def details(self):
        if not self.doc:return
        w,h=self.sizes[self.current()]
        mb.showinfo('Detalhes do PDF',f'{Path(self.path).name}\n\n{len(self.doc)} página(s)  •  {os.path.getsize(self.path)/1048576:.2f} MB\nPágina atual: {w*25.4/72:.0f} × {h*25.4/72:.0f} mm\nAnotações na sessão: {sum(map(len,self.marks.values()))}')
    def extra(self,op):
        if op!='extract' and not self.pro:
            self.purchase()
            if not self.pro:return
        if not self.doc:mb.showinfo('Oolivo PDF','Abra um documento primeiro.');return
        indices=None;turn=0;pw=None
        if op in ('extract','rotate'):
            spec=simpledialog.askstring('Organizar páginas','Páginas ou intervalos. Exemplo: 3, 1, 5-8.\nDeixe em branco para todas.',initialvalue=str(self.current()+1))
            if spec is None:return
            try:indices=pages_of(spec,len(self.doc))
            except ValueError as e:mb.showerror('Páginas',str(e));return
            if op=='rotate':
                turn=simpledialog.askinteger('Girar','Graus no sentido horário (90, 180 ou 270)',initialvalue=90)
                if turn not in (90,180,270):return
        elif op=='password':
            pw=simpledialog.askstring('Proteger cópia','Nova senha para abrir a cópia',show='*')
            if not pw:return
            if simpledialog.askstring('Confirmar','Repita a nova senha',show='*')!=pw:mb.showerror('Senha','As senhas não coincidem.');return
        elif self.password and not mb.askyesno('Exportar imagem','A imagem PNG ficará sem proteção por senha. Continuar?'):return
        ext='.png' if op=='png' else '.pdf'
        path=fd.asksaveasfilename(initialfile=Path(self.path).stem+' - cópia'+ext,defaultextension=ext,filetypes=[(ext.upper(),'*'+ext)],confirmoverwrite=False)
        if not path:return
        try:
            if op=='png':
                doc=self.output_doc()
                try:im=render_output(doc,self.current())
                finally:doc.close()
                with open(path,'xb') as f:im.save(f,'PNG')
            else:export(self.path,path,self.password,self.marks,indices,turn,pw)
            mb.showinfo('Oolivo PDF','Arquivo criado em\n'+path)
        except FileExistsError:mb.showerror('Arquivo existente','Escolha um nome novo.')
        except Exception as e:mb.showerror('Exportação',str(e))
    def output_doc(self):
        buf=io.BytesIO();export(self.path,buf,self.password,self.marks)
        return pdf.PdfDocument(buf.getvalue(),password=self.password or None)
    def print_pdf(self):
        if not self.doc:mb.showinfo('Imprimir','Abra um PDF primeiro.');return
        import win32print
        try:
            names=[p[2] for p in win32print.EnumPrinters(6)]
            try:default=win32print.GetDefaultPrinter()
            except Exception:default=''
        except Exception:names=[]
        if not names:mb.showinfo('Imprimir','Nenhuma impressora encontrada. Confira as impressoras nas configurações do Windows.');return
        d=tk.Toplevel(self.r);d.title('Imprimir • Oolivo PDF');d.transient(self.r);d.grab_set()
        panel=tk.Frame(d,padx=24,pady=18,bg='white');panel.pack()
        def label(t):tk.Label(panel,text=t,bg='white',fg=INK,wraplength=380,justify='left').pack(anchor='w',pady=(9,4))
        label('Impressora')
        dest=ttk.Combobox(panel,values=names,width=44,state='readonly');dest.set(default if default in names else names[0]);dest.pack(fill='x')
        label(f'Páginas (1 a {len(self.doc)}) • vazio para todas')
        spec=ttk.Entry(panel);spec.pack(fill='x')
        def choose(s):spec.delete(0,'end');spec.insert(0,s)
        row=tk.Frame(panel,bg='white');row.pack(anchor='w')
        self.mk(row,'Todas',lambda:choose(''));self.mk(row,'Atual',lambda:choose(str(self.current()+1)))
        label('Exemplo de intervalo: 1, 3-5   •   Ajuste automático ao papel')
        label('Cópias')
        copies=ttk.Spinbox(panel,from_=1,to=99,width=6);copies.set('1');copies.pack(anchor='w')
        annotated=tk.BooleanVar(value=any(self.marks.values()))
        tk.Checkbutton(panel,text='Incluir anotações desta sessão',variable=annotated,bg='white').pack(anchor='w')
        def submit():
            try:
                ids=pages_of(spec.get(),len(self.doc));count=int(copies.get())
                if not 1<=count<=99:raise ValueError('Escolha de 1 a 99 cópias.')
                if len(ids)*count>50 and not mb.askyesno('Confirmar impressão',f'Enviar {len(ids)*count} páginas?',parent=d):return
                include=annotated.get()
                doc=self.output_doc() if include else self.doc
                try:send_print(doc,dest.get(),ids,count)
                finally:
                    if include:doc.close()
                d.destroy();self.status.config(text='Enviado à impressora')
            except Exception as e:mb.showerror('Imprimir',str(e),parent=d)
        row=tk.Frame(panel,bg='white');row.pack(anchor='e',pady=10)
        self.mk(row,'Cancelar',d.destroy);self.mk(row,'Imprimir',submit,BLUE,'white')
    def topsize(self,event):
        import tkinter.font as tf
        width=event.winfo_width() if hasattr(event,'winfo_width') else event.width
        small=width<1480
        face=tf.Font(family='Segoe UI',size=-14,weight='bold')
        for i,(c,label,short,glyph,cmd) in enumerate(self.actions):
            t=short if small else label
            if width<1290 and label not in ('Abrir PDF','Imprimir','Converter','Mais'):t=''
            if width<1010 and label in ('Abrir PDF','Mais'):t=''
            locked=False
            if width<930 and label=='Imprimir':t=''
            if width<900 and label=='Converter':t=''
            w=face.measure(t)+43+(15 if locked else 0);c.config(width=w);c.delete('all')
            if not i:self.roundbox(c,0,0,w,38,8,BLUE)
            color=INK if i else 'white'
            c.create_text(19,19,text=glyph,fill=color,font=('Segoe MDL2 Assets',-17))
            if locked:self.lock(c,w-11,18)
            c.create_text(34,19,text=t,anchor='w',fill=color,font=('Segoe UI',-14,'bold'))
    def stroke(self,n):
        self.pen=n
        for w,c in self.pens.items():
            c.delete('all');self.roundbox(c,1,1,57,42,7,'#e2edff' if n==w else '#f9fbff',BLUE if n==w else '#d0daee')
            c.create_line(13,13,45,13,width=w,fill=INK);c.create_text(29,29,text=str(w)+' pt',font=('Segoe UI',-13),fill=INK)
        self.stylebtn.config(text=f'Texto {self.fontsize} pt   •   Traço {n} pt')
    def drop(self,event):
        paths=self.r.tk.splitlist(event.data)
        if paths and paths[0].lower().endswith('.pdf'):self.open(paths[0])
        else:mb.showinfo('Oolivo PDF','Selecione um arquivo PDF.')
    def welcome(self,W,H):
        c=self.cv;c.delete('all');c.config(bg='#eaf2ff',scrollregion=(0,0,W,H))
        if W<100 or H<100:return
        x=W/2;pad=max(18,(W-min(W*.86,960))/2);end=H-102;mid=(end+24)/2
        self.roundbox(c,pad,25,W-pad,end,22,'#fcfdff','#6898f9')
        if H>=620:
            c.create_text(pad+24,55,text='OOLIVO    /    02' if W>700 else '',anchor='w',font=('Segoe UI',-13,'bold'),fill=BLUE)
            for idx,(name,cmd) in enumerate([('Recentes',self.library),('Estudo',self.study),('Juntar PDFs',lambda:self.tools('merge'))]):
                tag='shortcut'+str(idx)
                q=W-pad-22-idx*126
                self.roundbox(c,q-116,39,q,73,9,'#eaf1ff',tag=tag)
                c.create_text(q-58,56,text=name,font=('Segoe UI',-14,'bold'),fill=BLUE,tags=tag)
                c.tag_bind(tag,'<Button-1>',lambda e,f=cmd:f())
        c.itemconfig('shape',dash=(6,5))
        y=mid-74
        if H>=520:
            for offset,fill in [(-21,'#d1e2fc'),(-10,'#e6f0ff'),(0,'white')]:
                self.roundbox(c,x-37+offset,y-55-offset*.42,x+52+offset,y+54-offset*.42,11,fill,'#baccf1')
            c.create_polygon(x+21,y-55,x+52,y-24,x+21,y-24,fill=BLUE)
            for j in range(3):c.create_line(x-21,y-24+j*12,x+12+(12 if j else 0),y-24+j*12,fill='#cdddf8',width=4)
            self.roundbox(c,x+1,y+15,x+64,y+48,7,'#ed3540');c.create_text(x+32,y+31,text='PDF',font=('Segoe UI',-20,'bold'),fill='white')
        else:mid-=38
        c.create_text(x,mid+19,text='Sua mesa de leitura',font=('Segoe UI',-38,'bold'),fill=INK)
        c.create_text(x,mid+60,text='Arraste seu PDF para ler, grifar e salvar gratuitamente',font=('Segoe UI',-16),fill='#425477')
        self.roundbox(c,x-162,mid+91,x+52,mid+130,9,BLUE,tag='open')
        c.create_text(x-136,mid+110,text='\ue8e5',font=('Segoe MDL2 Assets',-18),fill='white',tags='open')
        c.create_text(x-43,mid+114,text='Escolher arquivo',font=('Segoe UI',-16,'bold'),fill='white',tags='open')
        c.create_text(x+118,mid+114,text='Ctrl  +  O',font=('Segoe UI',-15,'bold'),fill='#4c6086',tags='open')
        self.roundbox(c,pad,end+18,W-pad,H-18,13,'#dfebff','#bfd7ff')
        c.create_text(pad+35,end+54,text='♛',fill='#dc9004',font=('Segoe UI Symbol',-37))
        c.create_text(pad+68,end+41,text='Editor Pro ativo' if self.pro else 'Conversões e ferramentas Pro',anchor='w',font=('Segoe UI',-17,'bold'),fill=INK)
        c.create_text(pad+68,end+65,text='Salve suas anotações' if self.pro else 'Pagamento único • Ativação automática',anchor='w',font=('Segoe UI',-13),fill='#304974')
        a=W-pad-16;w=208 if W>=740 else 154
        self.roundbox(c,a-w,end+35,a,end+77,8,BLUE,tag='buy')
        c.create_text(a-w/2,end+56,text='✓  Pro ativo' if self.pro else 'Escolher moeda ↗' if W>=740 else 'Comprar Pro',font=('Segoe UI',-15,'bold'),fill='white',tags='buy')
        for tag,fn in [('open',self.open),('buy',self.buy_now)]:
            c.tag_bind(tag,'<Button-1>',lambda e,f=fn:f())
            c.tag_bind(tag,'<Enter>',lambda e:c.config(cursor='hand2'))
            c.tag_bind(tag,'<Leave>',lambda e:c.config(cursor='arrow'))
    def collapse(self):
        self.folded=not self.folded
        if self.folded:self.rail.pack_forget()
        else:self.rail.pack(side='left',fill='y',before=self.area,pady=1)
    def ink(self,color):
        self.color=color
        for col,b in self.swatches.items():
            b.delete('all');b.create_oval(2,3,24,25,fill=col,outline=col)
            if col==color:b.create_text(13,14,text='✓',fill='white',font=('Segoe UI',-14,'bold'))
    def style(self):
        d=tk.Toplevel(self.r);d.title('Estilo');d.transient(self.r);d.grab_set()
        size=tk.IntVar(value=self.fontsize);stroke=tk.IntVar(value=self.pen);bold=tk.BooleanVar(value=self.bold)
        for name,var,end in [('Tamanho da letra',size,72),('Espessura do traço',stroke,12)]:
            tk.Scale(d,label=name,length=280,variable=var,from_=1 if var==stroke else 7,to=end,orient='horizontal').pack(padx=22,pady=10)
        tk.Checkbutton(d,text='Negrito',variable=bold).pack()
        def apply():
            self.fontsize=size.get();self.pen=stroke.get();self.bold=bold.get();self.stroke(self.pen);d.destroy()
        self.mk(d,'Aplicar',apply,BLUE,'white').pack(padx=20,pady=12)
    def findtext(self):
        if not self.doc:return
        term=simpledialog.askstring('Pesquisar • Ctrl+F','Texto a localizar',initialvalue=getattr(self,'term',''))
        if not term:return
        start=self.current()+int(term==getattr(self,'term',''));self.term=term
        for j in range(len(self.doc)):
            i=(start+j)%len(self.doc);p=self.doc[i];t=p.get_textpage();value=t.get_text_bounded();t.close();p.close()
            if term.casefold() in value.casefold():
                self.go(i);self.status.config(text='Encontrado • pág. '+str(i+1));return
        mb.showinfo('Pesquisa','Texto não localizado.')
    def buy_now(self):
        if self.pro or not CHECKOUT:return self.purchase()
        self.choose_currency()
    def choose_currency(self):
        if self.pro or getattr(self,'buying',False):return
        parent=getattr(self,'dialog',None)
        if not parent or not parent.winfo_exists():parent=self.r
        win=tk.Toplevel(parent)
        win.title('Oolivo PDF Pro')
        win.configure(bg='white',padx=22,pady=18)
        win.transient(parent)
        win.grab_set()
        def close():
            win.destroy()
            if parent!=self.r and parent.winfo_exists():parent.grab_set()
        win.protocol('WM_DELETE_WINDOW',close)
        win.bind('<Escape>',lambda e:close())
        tk.Label(win,text='Escolha a moeda / Choose currency',bg='white',fg=INK,font=('Segoe UI',14,'bold')).pack()
        tk.Label(win,text='Compra única por computador / One-time purchase per PC',bg='white',fg=INK).pack(pady=8)
        for key,price in [('brl','BRL    R$ 19,90'),('usd','USD    US$ 9.90'),('eur','EUR    € 9,90'),('gbp','GBP    £ 7.90')]:
            def go(cur=key):
                close()
                self.start_order(cur)
            tk.Button(win,text=price,command=go,bg=BLUE,fg='white',font=('Segoe UI',11,'bold'),pady=7,relief='flat',cursor='hand2').pack(fill='x',pady=3)
        tk.Label(win,text='Stripe • Ativação automática / Automatic activation',bg='white',fg=INK).pack(pady=6)
        if self.order.exists():
            tk.Label(win,text='Trocar de moeda cancela o link de pagamento anterior.',bg='white',fg=INK).pack()
    def paid(self,result):
        if not result or result.get('active') is not True or result.get('device')!=self.code:return False
        import win32crypt, time
        self.receipt.parent.mkdir(parents=True,exist_ok=True)
        data=json.dumps([self.code,int(time.time())]).encode()
        self.receipt.write_bytes(win32crypt.CryptProtectData(data,'Oolivo PDF',None,None,None,1))
        first=not self.pro
        self.pro=True;self.buy.config(text='✓  Pro ativo');self.badge.config(text='Edição Pro liberada');self.refresh_plan();self.status.config(text='Pro ativo')
        if getattr(self,'dialog',None) and self.dialog.winfo_exists():self.dialog.destroy()
        if not self.doc:self.build()
        if first:mb.showinfo('Oolivo PDF Pro','Pagamento confirmado. Seu editor Pro está liberado neste computador.')
        return True
    def recover(self):
        import time, win32crypt
        try:
            code,t=json.loads(win32crypt.CryptUnprotectData(self.receipt.read_bytes(),None,None,None,1)[1])
            return code==self.code and 0<=time.time()-t<=30*86400
        except Exception:return False
    def verify_order(self,n=0):
        if not self.order.exists() or getattr(self,'busyorder',False):return
        self.busyorder=True;pending=self.order.read_text()
        def work():
            return remote(CHECKOUT+'/status',{'device':self.code,'order':pending})
        def cb(data):
            self.busyorder=False
            if not self.order.exists() or pending!=self.order.read_text():
                if self.order.exists():self.verify_order(n)
                return
            if self.paid(data):return
            if data and data.get('ended'):
                self.order.unlink(missing_ok=True);self.receipt.unlink(missing_ok=True)
                if not self.manual:
                    self.pro=False;self.buy.config(text='Comprar Pro');self.badge.config(text='Licença e suporte');self.demo=False;self.refresh_plan()
                return
            if n>0:self.r.after(6000,lambda:self.verify_order(n-1))
            else:self.status.config(text='Clique em Pro para verificar')
        self.task(work,cb)
    def start_order(self,currency="brl"):
        if getattr(self,'buying',False):return
        self.buying=True;self.status.config(text='Abrindo pagamento…')
        def work():
            return remote(CHECKOUT+'/checkout',{'currency':currency,'device':self.code,'order':self.order.read_text() if self.order.exists() else ''})
        def cb(data):
            self.buying=False;self.status.config(text='')
            if self.paid(data):return
            if data and data.get('url') and data.get('currency','brl')!=currency:
                mb.showinfo('Oolivo PDF','Moeda indisponível no servidor. Nenhuma cobrança foi feita.');return
            if not data or not data.get('url','').startswith('https://checkout.stripe.com/') or not re.fullmatch('cs_live_[A-Za-z0-9_]+',data.get('order','')):
                mb.showinfo('Compra','Pagamento online indisponível. Solicite a licença por e-mail.');return
            self.order.parent.mkdir(parents=True,exist_ok=True);self.order.write_text(data['order'])
            self.status.config(text='Aguardando pagamento')
            if not webbrowser.open(data['url']):
                self.r.clipboard_clear();self.r.clipboard_append(data['url']);mb.showinfo('Pagamento','O link da Stripe foi copiado. Cole no navegador.')
            self.verify_order(120)
        self.task(work,cb)
    def task(self,work,callback):
        q=queue.Queue()
        def run():
            try:q.put(work())
            except Exception:q.put(None)
        def poll():
            try:result=q.get_nowait()
            except queue.Empty:self.r.after(150,poll);return
            callback(result)
        threading.Thread(target=run,daemon=True).start();poll()
    def update(self,manual=True):
        if getattr(self,'checking',False):return
        self.checking=True
        def finish(path):
            self.checking=False
            if not path:mb.showerror('Atualização','Falha no download ou na conferência do arquivo. Tente novamente.');return
            if mb.askyesno('Oolivo PDF','Download conferido. Fechar o programa e iniciar o instalador?') and self.discard():
                os.startfile(path);self.r.destroy()
        def offer(item):
            self.checking=False
            if item is None:
                if manual:mb.showwarning('Atualização','Não foi possível consultar novas versões.')
                return
            if item and mb.askyesno('Atualização','Versão '+item['version']+' disponível. Baixar agora?'):
                self.checking=True;self.task(lambda:download(item),finish)
            elif manual and not item:mb.showinfo('Oolivo PDF','Você já está na versão '+VERSION+'.')
        def check():
            data=remote(CHANNEL+'update.json')
            return data if newer(data) else {}
        self.task(check,offer)
    def purchase(self,preview=False):
        if self.pro:mb.showinfo('Oolivo Pro','Licença ativa neste computador.\nCódigo '+self.code);return
        d=tk.Toplevel(self.r);self.dialog=d;d.title('Oolivo PDF Pro');d.transient(self.r);d.grab_set();d.configure(bg='white')
        head=tk.Frame(d,bg=INK,padx=24,pady=16);head.pack(fill='x')
        tk.Label(head,text='OOLIVO     /     WINDOWS',bg=INK,fg='#9ecaff',font=('Segoe UI',9,'bold')).pack(anchor='w')
        tk.Label(head,text='Editor Pro',bg=INK,fg='white',font=('Segoe UI',19,'bold')).pack(anchor='w')
        tk.Label(head,text='Compra única para um computador',bg=INK,fg='white').pack(anchor='w')
        panel=tk.Frame(d,bg='white',padx=24,pady=14);panel.pack(fill='both')
        def label(s):tk.Label(panel,text=s,bg='white',fg=INK,wraplength=400,justify='left').pack(anchor='w',pady=4)
        label('Anote e salve gratuitamente. O Pro inclui conversões avançadas, lotes, assinatura visual, marca-d’água e proteção por senha.')
        label('Código do computador')
        def copycode():self.r.clipboard_clear();self.r.clipboard_append(self.code);codebtn.config(text=self.code+'   ✓ copiado')
        codebtn=tk.Button(panel,text=self.code+'    •    Copiar',font=('Consolas',12,'bold'),command=copycode,bg='#e6efff',fg=BLUE,relief='flat');codebtn.pack(fill='x')
        label('A Stripe recebe o código do computador. A ativação ocorre após o pagamento. Reconecte em até 30 dias.' if CHECKOUT else 'Solicite sua licença por e-mail. Guarde a chave para reinstalar.')
        def contact():
            webbrowser.open('mailto:'+SUPPORT+'?'+urllib.parse.urlencode({'subject':'Licença Oolivo PDF Pro','body':'Solicito uma licença de R$ 19,90 para o computador '+self.code+'. Meu e-mail de compra é: '},quote_via=urllib.parse.quote))
        def line(text,cmd,bg=BLUE,fg='white'):
            tk.Button(panel,text=text,command=cmd,bg=bg,fg=fg,relief='flat',cursor='hand2',pady=7,font=('Segoe UI',10,'bold')).pack(fill='x',pady=3)
        if CHECKOUT:
            line('Escolher moeda • Stripe  ↗',self.choose_currency)
        line('Suporte e licença por e-mail',contact,'#e9efff',BLUE)
        label(SUPPORT+'   •   Informe o código acima.')
        label('Já comprou? Cole sua licença aqui.')
        box=tk.Entry(panel,width=45,bg='#f2f5fb',relief='flat');box.pack(fill='x',ipady=6)
        def activate():
            token=box.get().strip()
            if not valid(self.code,token):mb.showerror('Ativação','Confira a licença e o código do computador.',parent=d);return
            try:self.lic.parent.mkdir(parents=True,exist_ok=True);self.lic.write_text(token)
            except OSError:mb.showerror('Licença','Não foi possível salvar a licença.',parent=d);return
            self.manual=True;self.pro=True;self.buy.config(text='✓  Pro ativo');self.badge.config(text='Edição Pro liberada');self.refresh_plan();self.status.config(text='Pro ativo');d.destroy();self.build()
        line('Ativar licença',activate,INK)

        self.r.wait_window(d)
    def write_text(self):
        d=tk.Toplevel(self.r);d.title('Inserir texto');d.transient(self.r);d.grab_set();result=[]
        entry=tk.Text(d,width=42,height=6,font=('Segoe UI',12),wrap='none');entry.pack(padx=12,pady=12);entry.focus_set()
        tk.Button(d,text='Inserir no PDF',bg=BLUE,fg='white',command=lambda:(result.append(entry.get('1.0','end-1c')),d.destroy())).pack(pady=8)
        self.r.wait_window(d);return result[0] if result else ''
    def redo(self):
        if self.future:
            i,items=self.future.pop();self.history.append((i,self.marks.get(i,[])[:]));self.marks[i]=items;self.go(i);self.draw(i)
    def dirty(self):return {i:v for i,v in self.marks.items() if v}!=self.saved
    def discard(self):return not self.dirty() or mb.askyesno('Oolivo PDF','Deseja sair deste documento? Apenas as cópias já salvas manterão as anotações.')
    def close(self):
        if self.discard():
            if self.secondary and self.secondary.r.winfo_exists():
                if not self.secondary.close():return False
            self.remember_page()
            self.stop()
            if self.doc:self.doc.close()
            self.r.destroy()
            return True
    def open(self,path=None):
        if not self.discard():return
        path=path or fd.askopenfilename(filetypes=[('Documento PDF','*.pdf')])
        if not path:return
        password=''
        while True:
            try:
                doc=pdf.PdfDocument(path,password=password or None)
                sizes=[doc.get_page_size(i) for i in range(len(doc))]
                if not sizes or any(min(s)<=0 for s in sizes):raise ValueError('Página inválida')
                break
            except Exception as e:
                if 'password' not in str(e).lower():mb.showerror('Não foi possível abrir',str(e));return
                password=simpledialog.askstring('PDF protegido','Digite a senha do documento' if not password else 'Senha incorreta. Tente novamente.',show='*')
                if password is None:return
        self.remember_page()
        self.stop()
        if self.doc:self.doc.close()
        self.skip_history=False
        self.doc=doc;self.sizes=sizes;self.path=path;self.password=password;self.saved={};self.future=[];self.term='';self.history=[];self.marks={};self.fit=True;self.index=0;self.drag=None
        self.r.title(Path(path).name+'   •   Oolivo PDF');self.count.config(text='/ '+str(len(doc)));self.setmode('Mover');self.build(min(len(doc)-1,self.recent.get(str(Path(path).absolute()),0)))
    def resize(self,e):
        if self.pending:self.r.after_cancel(self.pending)
        self.pending=self.r.after(120,self.build)
    def current(self):
        if not self.layout:return 0
        if self.single:return self.index
        y=self.cv.canvasy(self.cv.winfo_height()*.32)
        return next((i for i,x,t,w,h in self.layout if t+h>y),len(self.layout)-1)
    def build(self,index=None):
        cv=self.cv;W=cv.winfo_width();H=cv.winfo_height()
        if not self.doc:
            self.welcome(W,H);return
        cv.config(bg="#131f32" if self.night else BG)
        n=self.current() if index is None else index
        if self.fit:self.zoom=max(.05,(W-44)/max(s[0] for s in self.sizes))
        self.ratio.config(text=f'{round(self.zoom*100)}%')
        width=max(W,max(s[0] for s in self.sizes)*self.zoom+40);y=14
        self.layout=[];self.images.clear();cv.delete('all');self.index=n
        for i in ([n] if self.single else range(len(self.doc))):
            w,h=[max(1,round(v*self.zoom)) for v in self.sizes[i]]
            self.layout.append((i,(width-w)/2,y,w,h));y+=h+16
        self.height=max(y,H);cv.configure(scrollregion=(0,0,width,self.height));cv.xview_moveto(max(0,(width-W)/2/width))
        cv.yview_moveto(0 if self.single else (self.layout[n][2]-14)/self.height);self.paint()
    def paint(self):
        if not self.layout:return
        cv=self.cv;top=cv.canvasy(0);end=top+cv.winfo_height()
        visible={i:(x,y,w,h) for i,x,y,w,h in self.layout if y+h>=top-40 and y<=end+40}
        for i in list(self.images):
            if i not in visible:cv.delete('p'+str(i));del self.images[i]
        for i,(x,y,w,h) in visible.items():
            if i in self.images:continue
            if w*h>24000000: self.zoom*=.65;self.fit=False;self.build(i);return
            p=self.doc[i];bm=p.render(scale=self.zoom);im=bm.to_pil().copy();bm.close();p.close()

            if self.night:
                from PIL import ImageOps
                im=ImageOps.colorize(im.convert('L'),'#f3f6ff','#161f32')
            self.images[i]=ImageTk.PhotoImage(im);cv.create_image(x,y,image=self.images[i],anchor='nw',tags='p'+str(i))
            self.draw(i)
        if self.r.focus_get()!=self.num:self.num.delete(0,'end');self.num.insert(0,str(self.current()+1))
        self.ruler()
    def ys(self,*args):self.cv.yview(*args);self.paint()
    def wheel(self,e):
        if e.state&4:self.scale(1.15 if e.delta>0 else .87)
        else:self.ys('scroll',-1 if e.delta>0 else 1,'units')
    def jump(self):
        if self.num.get().isdigit():self.cv.focus_set();self.go(int(self.num.get())-1)
    def go(self,i):
        if not self.doc:return
        i=max(0,min(len(self.doc)-1,i))
        if self.single:self.build(i)
        else:self.ys('moveto',(self.layout[i][2]-14)/self.height)
    def scale(self,k):
        if not self.doc:return
        self.fit=not k
        if k:self.zoom=max(.15,min(5,self.zoom*k))
        self.build()
    def change(self):
        i=self.current();self.single=not self.single;self.switch.config(text='Rolagem' if self.single else 'Página única');self.build(i)
    def toggle(self):
        self.full=not self.full;self.r.attributes('-fullscreen',self.full)
        if self.full:
            self.rail.pack_forget()
            self.setmode('Mover')
            for p in (self.top,self.bottom):p.pack_forget()
        else:
            if not self.folded:self.rail.pack(side='left',fill='y',before=self.area,pady=1)
            for p in (self.top,self.bottom):p.pack(before=self.area if self.folded else self.rail,side='bottom' if p==self.bottom else 'top',fill='x')
    def setmode(self,m):



        self.hint.config(text={'Mover':'Arraste para navegar','Texto':'Clique na página para escrever','Borracha':'Clique sobre uma anotação'}.get(m,'Clique e arraste na página'))
        self.mode=m;self.drag=None;self.cv.config(cursor='hand2' if m=='Mover' else 'crosshair')
        for name,(b,symbol) in self.buttons.items():
            b.delete('all');self.roundbox(b,1,1,90,53,8,'#d6e7ff' if name==m else '#fafcff','#94b9fd' if name==m else '#ced9ee')
            if name=='Mover':
                b.create_line(36,17,54,17,arrow='both',arrowshape=(4,5,2),width=2,fill=INK)
                b.create_line(45,8,45,26,arrow='both',arrowshape=(4,5,2),width=2,fill=INK)
            elif name=='Seta':b.create_line(37,25,53,9,arrow='last',width=2,fill=INK)
            elif name=='Texto':b.create_text(45,17,text='T',font=('Georgia',-20,'bold'),fill=INK)
            elif name=='Borracha':b.create_polygon(35,19,47,7,55,15,44,26,41,26,fill='',outline=INK,width=2)
            else:b.create_text(45,17,text=symbol,font=('Segoe MDL2 Assets',-18),fill=INK)

            b.create_text(45,39,text=name,font=('Segoe UI',-13,'bold'),fill=INK)
    def geom(self,i):return self.layout[0 if self.single else i][1:]
    def draw(self,i):
        if i not in self.images:return
        x,y,w,h=self.geom(i);cv=self.cv;cv.delete('m'+str(i));tags=('p'+str(i),'m'+str(i))
        items=self.marks.get(i,[])[:]
        if self.drag and i==self.drag[0]:items.append((self.mode,self.drag[1],''))
        for kind,pts,label,*style in items:
            color,size,stroke,bold=style or (self.color,self.fontsize,self.pen,self.bold)
            line=[(x+a*w,y+b*h) for a,b in pts];u,v=line[0];a,b=line[-1]
            if kind=='Grifar':cv.create_rectangle(u,v,a,b,fill='#ffd500',outline='',stipple='gray50',tags=tags)
            elif kind=='Texto':cv.create_text(u,v,anchor='nw',font=('Arial',-max(1,int(size*self.zoom)),'bold' if bold else 'normal'),text=label,fill=color,tags=tags)
            elif kind in ('Elipse','Retângulo'):(cv.create_oval if kind=='Elipse' else cv.create_rectangle)(u,v,a,b,outline=color,width=max(1,stroke*self.zoom),tags=tags)
            elif len(line)>1:
                if kind in ('Sublinhar','Riscar'):line=[(u,v),(a,v)]
                cv.create_line(line,fill=color,width=max(1,stroke*self.zoom),arrow='last' if kind=='Seta' else 'none',tags=tags)
    def remember(self,i):
        self.future.clear();self.history.append((i,self.marks.get(i,[])[:]))
        if len(self.history)>100:self.history.pop(0)
    def down(self,e):
        if not self.doc:return
        self.cv.focus_set()
        if self.mode=='Mover':
            if self.timer is not None:self.pause()
            self.cv.scan_mark(e.x,e.y);return
        X,Y=self.cv.canvasx(e.x),self.cv.canvasy(e.y)
        for i,x,y,w,h in self.layout:
            if not (x<=X<=x+w and y<=Y<=y+h):continue
            pt=((X-x)/w,(Y-y)/h);items=self.marks.setdefault(i,[])
            if self.mode=='Texto':
                label=self.write_text()
                if label:self.remember(i);items.append(('Texto',[pt],label,self.color,self.fontsize,self.pen,self.bold));self.draw(i)
            elif self.mode=='Borracha':
                for k in range(len(items)-1,-1,-1):
                    kind,points,label,*style=items[k];xs=[x+a*w for a,b in points];ys=[y+b*h for a,b in points]
                    if min(xs)-6<=X<=max(xs)+6+len(label)*8*self.zoom and min(ys)-6<=Y<=max(ys)+6+(16*self.zoom if label else 0):
                        self.remember(i);items.pop(k);self.draw(i);break
            else:self.drag=(i,[pt])
            break
    def move(self,e):
        if self.mode=='Mover':self.cv.scan_dragto(e.x,e.y,gain=1);self.paint();return
        if not self.drag:return
        i,pts=self.drag;x,y,w,h=self.geom(i)
        pt=(max(0,min(1,(self.cv.canvasx(e.x)-x)/w)),max(0,min(1,(self.cv.canvasy(e.y)-y)/h)))
        if self.mode=='Caneta':pts.append(pt)
        else:pts[1:]=[pt]
        self.draw(i)
    def up(self,e):
        if self.drag:
            i,pts=self.drag;self.drag=None
            if len(pts)>1:self.remember(i);self.marks[i].append((self.mode,pts,'',self.color,self.fontsize,self.pen,self.bold))
            self.draw(i)
    def undo(self):
        if self.history:
            i,items=self.history.pop();self.future.append((i,self.marks.get(i,[])[:]));self.marks[i]=items;self.go(i);self.draw(i)
    def page_text(self):
        if not self.doc:return ''
        p=self.doc[self.current()];t=p.get_textpage();value=t.get_text_bounded();t.close();p.close()
        if not value.strip():mb.showinfo('Oolivo PDF','Página sem texto extraível. Documentos digitalizados podem precisar de OCR.')
        return value
    def copy(self):
        value=self.page_text()
        if not value:return
        d=tk.Toplevel(self.r);d.title('Texto da página • selecione um trecho e use Ctrl+C')
        t=tk.Text(d,wrap='word',padx=18,pady=16);t.pack(fill='both',expand=True);t.insert('1.0',value);t.config(state='disabled')
        def alltext():self.r.clipboard_clear();self.r.clipboard_append(value)
        tk.Button(d,text='Copiar tudo',command=alltext).pack()
    def stop(self):
        if self.voice:self.voice.Speak('',3);self.voice=None
    def speak(self):
        if self.voice and self.voice.Status.RunningState==2:self.stop();return
        value=self.page_text()
        if value:
            try:
                import win32com.client
                self.voice=win32com.client.Dispatch('SAPI.SpVoice');self.voice.Rate=self.rate;self.voice.Speak(value,17)
            except Exception:mb.showerror('Leitura','Voz do Windows indisponível.')
    def save(self):



        if not self.doc:return
        path=fd.asksaveasfilename(initialfile=Path(self.path).stem+' - anotado.pdf',defaultextension='.pdf',filetypes=[('Documento PDF','*.pdf')],confirmoverwrite=False)
        if not path:return
        if os.path.exists(path):mb.showinfo('Escolha outro nome','Use um novo nome para preservar os arquivos existentes.');return
        try:
            export(self.path,path,self.password,self.marks);self.saved={i:v[:] for i,v in self.marks.items() if v};self.status.config(text='Cópia salva')
            mb.showinfo('Oolivo PDF','Cópia salva em\n'+path)
        except Exception as e:mb.showerror('Erro ao salvar',str(e))

if __name__=='__main__':
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    from tkinterdnd2 import TkinterDnD,DND_FILES
    root=TkinterDnD.Tk();root.iconbitmap(str(Path(__file__).with_name('oolivo.ico')))
    app=Reader(root)
    app.cv.drop_target_register(DND_FILES);app.cv.dnd_bind('<<Drop>>',app.drop)
    if len(sys.argv)>1:root.after(200,lambda:app.open(sys.argv[1]))
    root.after(3500,lambda:app.update(False))
    root.mainloop()
