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

def export(src,dst,password,marks):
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
    if r.is_encrypted:w.encrypt(password,algorithm='AES-256')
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
VERSION='1.3.0'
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

class Reader:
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
        self.buy=button(self.top,'♛  Comprar Pro • R$ 19,90' if not self.pro else '✓  Pro ativo',self.buy_now,INK,'white','right')
        self.actions=[]
        for label,short,glyph,cmd in [('Abrir PDF','Abrir','\ue8e5',self.open),('Salvar cópia','Salvar','\ue74e',self.save),('Buscar','Buscar','\ue721',self.findtext),('Copiar','Copiar','\ue8c8',self.copy),('Ler em voz alta','Voz','\ue767',self.speak),('Tela cheia','F11','\ue740',self.toggle)]:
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
        button(p,'Atualizar',self.update,'white',BLUE,'right')
        button(p,'☰',self.collapse,'white',BLUE,'right')
        self.status=tk.Label(p,bg='white',fg=BLUE);self.status.pack(side='right',padx=4)
        self.rail=tk.Frame(root,bg='white',padx=11,pady=6)
        self.rail.pack(side='left',fill='y',pady=1,padx=(0,1))
        def title(s):
            tk.Label(self.rail,text=s,bg='white',fg=INK,font=('Segoe UI',10,'bold')).pack(anchor='w',pady=(5,4))
        title('Ferramentas')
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
        for k,f in [('Control-y',self.redo),('Control-f',self.findtext),('Control-o',self.open),('Control-s',self.save),('Control-z',self.undo),('F11',self.toggle),('Escape',lambda:self.toggle() if self.full else self.setmode('Mover')),('Next',lambda:self.go(self.current()+1)),('Prior',lambda:self.go(self.current()-1)),('Down',lambda:self.ys('scroll',1,'units')),('Up',lambda:self.ys('scroll',-1,'units'))]:
            root.bind('<'+k+'>',lambda e,fn=f:fn())
        root.protocol('WM_DELETE_WINDOW',self.close);self.setmode('Mover');self.voice=None
    def roundbox(self,c,x,y,a,b,r,color,border='',tag='shape'):
        c.create_polygon(x+r,y,a-r,y,a,y,a,y+r,a,b-r,a,b,a-r,b,x+r,b,x,b,x,b-r,x,y+r,x,y,smooth=True,splinesteps=25,fill=color,outline=border,tags=tag)
    def topsize(self,event):
        import tkinter.font as tf
        small=event.width<1110
        face=tf.Font(family='Segoe UI',size=-14,weight='bold')
        for i,(c,label,short,glyph,cmd) in enumerate(self.actions):
            t=short if small else label
            if event.width<960 and i>0:t=''
            w=face.measure(t)+43;c.config(width=w);c.delete('all')
            if not i:self.roundbox(c,0,0,w,38,8,BLUE)
            color=INK if i else 'white'
            c.create_text(19,19,text=glyph,fill=color,font=('Segoe MDL2 Assets',-17))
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
        x=W/2;pad=max(18,(W-min(W*.86,960))/2);end=H-112;mid=(end+24)/2
        self.roundbox(c,pad,25,W-pad,end,22,'#fcfdff','#6898f9')
        c.itemconfig('shape',dash=(6,5))
        y=mid-74
        if H>=470:
            for offset,fill in [(-21,'#d1e2fc'),(-10,'#e6f0ff'),(0,'white')]:
                self.roundbox(c,x-37+offset,y-55-offset*.42,x+52+offset,y+54-offset*.42,11,fill,'#baccf1')
            c.create_polygon(x+21,y-55,x+52,y-24,x+21,y-24,fill=BLUE)
            for j in range(3):c.create_line(x-21,y-24+j*12,x+12+(12 if j else 0),y-24+j*12,fill='#cdddf8',width=4)
            self.roundbox(c,x+1,y+15,x+64,y+48,7,'#ed3540');c.create_text(x+32,y+31,text='PDF',font=('Segoe UI',-20,'bold'),fill='white')
        else:mid-=38
        c.create_text(x,mid+19,text='Abra seu PDF',font=('Segoe UI',-38,'bold'),fill=INK)
        c.create_text(x,mid+60,text='Arraste um arquivo aqui ou selecione no computador',font=('Segoe UI',-16),fill='#425477')
        self.roundbox(c,x-162,mid+91,x+52,mid+137,9,BLUE,tag='open')
        c.create_text(x-136,mid+114,text='\ue8e5',font=('Segoe MDL2 Assets',-18),fill='white',tags='open')
        c.create_text(x-43,mid+114,text='Escolher arquivo',font=('Segoe UI',-16,'bold'),fill='white',tags='open')
        c.create_text(x+118,mid+114,text='Ctrl  +  O',font=('Segoe UI',-15,'bold'),fill='#4c6086',tags='open')
        self.roundbox(c,pad,end+18,W-pad,H-18,13,'#dfebff','#bfd7ff')
        c.create_text(pad+35,end+54,text='♛',fill='#dc9004',font=('Segoe UI Symbol',-37))
        c.create_text(pad+68,end+41,text='Editor Pro ativo' if self.pro else 'Desbloqueie o editor Pro',anchor='w',font=('Segoe UI',-17,'bold'),fill=INK)
        c.create_text(pad+68,end+65,text='Salve suas anotações' if self.pro else 'Pagamento único • Ativação automática',anchor='w',font=('Segoe UI',-13),fill='#304974')
        a=W-pad-16;w=208 if W>=740 else 154
        self.roundbox(c,a-w,end+35,a,end+77,8,BLUE,tag='buy')
        c.create_text(a-w/2,end+56,text='✓  Pro ativo' if self.pro else 'Comprar por R$ 19,90 ↗' if W>=740 else 'Pro • R$ 19,90',font=('Segoe UI',-15,'bold'),fill='white',tags='buy')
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
        self.start_order()
    def paid(self,result):
        if not result or result.get('active') is not True or result.get('device')!=self.code:return False
        import win32crypt, time
        self.receipt.parent.mkdir(parents=True,exist_ok=True)
        data=json.dumps([self.code,int(time.time())]).encode()
        self.receipt.write_bytes(win32crypt.CryptProtectData(data,'Oolivo PDF',None,None,None,1))
        first=not self.pro
        self.pro=True;self.buy.config(text='✓  Pro ativo');self.badge.config(text='Edição Pro liberada');self.status.config(text='Pro ativo')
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
                    self.pro=False;self.buy.config(text='Comprar Pro • R$ 19,90');self.badge.config(text='Ative para salvar');self.build()
                return
            if n>0:self.r.after(6000,lambda:self.verify_order(n-1))
            else:self.status.config(text='Clique em Pro para verificar')
        self.task(work,cb)
    def start_order(self):
        if getattr(self,'buying',False):return
        self.buying=True;self.status.config(text='Abrindo pagamento…')
        def work():
            return remote(CHECKOUT+'/checkout',{'device':self.code,'order':self.order.read_text() if self.order.exists() else ''})
        def cb(data):
            self.buying=False;self.status.config(text='')
            if self.paid(data):return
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
        tk.Label(head,text='Editor Pro    •    R$ 19,90',bg=INK,fg='white',font=('Segoe UI',19,'bold')).pack(anchor='w')
        tk.Label(head,text='Compra única para um computador',bg=INK,fg='white').pack(anchor='w')
        panel=tk.Frame(d,bg='white',padx=24,pady=14);panel.pack(fill='both')
        def label(s):tk.Label(panel,text=s,bg='white',fg=INK,wraplength=400,justify='left').pack(anchor='w',pady=4)
        label('Escreva, grife, desenhe e salve cópias anotadas. A leitura, a busca e a cópia de texto continuam gratuitas.')
        label('Código do computador')
        def copycode():self.r.clipboard_clear();self.r.clipboard_append(self.code);codebtn.config(text=self.code+'   ✓ copiado')
        codebtn=tk.Button(panel,text=self.code+'    •    Copiar',font=('Consolas',12,'bold'),command=copycode,bg='#e6efff',fg=BLUE,relief='flat');codebtn.pack(fill='x')
        label('A Stripe recebe o código do computador. A ativação ocorre após o pagamento. Reconecte em até 30 dias.' if CHECKOUT else 'Solicite sua licença por e-mail. Guarde a chave para reinstalar.')
        def contact():
            webbrowser.open('mailto:'+SUPPORT+'?'+urllib.parse.urlencode({'subject':'Licença Oolivo PDF Pro','body':'Solicito uma licença de R$ 19,90 para o computador '+self.code+'. Meu e-mail de compra é: '},quote_via=urllib.parse.quote))
        def line(text,cmd,bg=BLUE,fg='white'):
            tk.Button(panel,text=text,command=cmd,bg=bg,fg=fg,relief='flat',cursor='hand2',pady=7,font=('Segoe UI',10,'bold')).pack(fill='x',pady=3)
        if CHECKOUT:
            line('Comprar com Stripe  ↗',self.start_order)
        line('Suporte e licença por e-mail',contact,'#e9efff',BLUE)
        label(SUPPORT+'   •   Informe o código acima.')
        label('Já comprou? Cole sua licença aqui.')
        box=tk.Entry(panel,width=45,bg='#f2f5fb',relief='flat');box.pack(fill='x',ipady=6)
        def activate():
            token=box.get().strip()
            if not valid(self.code,token):mb.showerror('Ativação','Confira a licença e o código do computador.',parent=d);return
            try:self.lic.parent.mkdir(parents=True,exist_ok=True);self.lic.write_text(token)
            except OSError:mb.showerror('Licença','Não foi possível salvar a licença.',parent=d);return
            self.manual=True;self.pro=True;self.buy.config(text='✓  Pro ativo');self.badge.config(text='Edição Pro liberada');self.status.config(text='Pro ativo');d.destroy();self.build()
        line('Ativar licença',activate,INK)
        if preview:line('Testar edição sem salvar',lambda:(setattr(self,'demo',True),self.badge.config(text='Prévia • ative para salvar'),d.destroy()),'#eef4ff',BLUE)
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
            self.stop()
            if self.doc:self.doc.close()
            self.r.destroy()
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
        self.stop()
        if self.doc:self.doc.close()
        self.doc=doc;self.sizes=sizes;self.path=path;self.password=password;self.saved={};self.future=[];self.term='';self.history=[];self.marks={};self.fit=True;self.index=0;self.drag=None
        self.r.title(Path(path).name+'   •   Oolivo PDF');self.count.config(text='/ '+str(len(doc)));self.setmode('Mover');self.build(0)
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
        cv.config(bg=BG)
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
            self.images[i]=ImageTk.PhotoImage(im);cv.create_image(x,y,image=self.images[i],anchor='nw',tags='p'+str(i))
            self.draw(i)
        if self.r.focus_get()!=self.num:self.num.delete(0,'end');self.num.insert(0,str(self.current()+1))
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
        if m!='Mover' and not self.pro and not self.demo:
            self.purchase(True)
            if not self.pro and not self.demo:return
        self.hint.config(text={'Mover':'Arraste para navegar','Texto':'Clique na página para escrever','Borracha':'Clique sobre uma anotação'}.get(m,'Clique e arraste na página'))
        self.mode=m;self.drag=None;self.cv.config(cursor='hand2' if m=='Mover' else 'crosshair')
        for name,(b,symbol) in self.buttons.items():
            b.delete('all');self.roundbox(b,1,1,90,53,8,'#d6e7ff' if name==m else '#fafcff','#94b9fd' if name==m else '#ced9ee')
            b.create_text(45,17,text=symbol,font=('Segoe MDL2 Assets',-18),fill=INK)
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
        if self.mode=='Mover':self.cv.scan_mark(e.x,e.y);return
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
                self.voice=win32com.client.Dispatch('SAPI.SpVoice');self.voice.Speak(value,17)
            except Exception:mb.showerror('Leitura','Voz do Windows indisponível.')
    def save(self):
        if not self.doc:return
        if not self.pro:
            self.purchase()
            if not self.pro:return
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
