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
        for kind,pts,label in items:
            coords=[(x*width,(1-y)*height) for x,y in pts]
            x,y=coords[0]; a,b=coords[-1]
            c.saveState()
            c.setLineCap(1); c.setLineJoin(1); c.setLineWidth(1.7)
            c.setStrokeColor(HexColor(RED)); c.setFillColor(HexColor(INK))
            if kind=='Grifar':
                c.setFillColor(HexColor('#ffda18')); c.setFillAlpha(.38)
                c.rect(min(x,a),min(y,b),abs(a-x),abs(b-y),stroke=0,fill=1)
            elif kind=='Texto':
                c.setFont('Helvetica',13); c.drawString(x,y-12,label)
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

class Reader:
    def __init__(self,root):
        self.r=root;root.title('Oolivo PDF');root.geometry('1140x790');root.minsize(760,520)
        root.configure(bg=BG);root.option_add('*Font','{Segoe UI} 10')
        self.doc=None;self.path=None;self.images={};self.layout=[];self.zoom=1;self.fit=True
        self.mode='Mover';self.buttons={};self.pending=None;self.full=False;self.drag=None;self.history=[];self.marks={};self.single=False
        self.top=tk.Frame(root,bg=INK,padx=12,pady=9);self.top.pack(fill='x')
        tk.Label(self.top,text='OOLIVO  PDF',font=('Segoe UI',14,'bold'),bg=INK,fg='white').pack(side='left',padx=9)
        def button(p,label,cmd,color='white',fg=INK):
            b=tk.Button(p,text=label,command=cmd,bg=color,fg=fg,activebackground='#dbe8ff',activeforeground=INK,relief='flat',cursor='hand2',padx=8,pady=5,bd=0)
            b.pack(side='left',padx=2);return b
        button(self.top,'Abrir PDF',self.open,BLUE,'white')
        button(self.top,'Salvar cópia',self.save,'#294263','white')
        button(self.top,'Copiar texto',self.copy,'#294263','white')
        button(self.top,'Ler em voz alta',self.speak,'#294263','white')
        button(self.top,'Tela cheia  F11',self.toggle,'#294263','white')
        self.bar=tk.Frame(root,bg='white',pady=5,padx=8);self.bar.pack(fill='x')
        for m in ['Mover','Grifar','Caneta','Sublinhar','Seta','Texto','Borracha']:
            self.buttons[m]=button(self.bar,m,lambda m=m:self.setmode(m))
        button(self.bar,'Desfazer',self.undo)
        self.bottom=tk.Frame(root,bg='white',pady=6);self.bottom.pack(side='bottom',fill='x')
        p=self.bottom
        button(p,'◀',lambda:self.go(self.current()-1))
        self.num=tk.Entry(p,width=5,justify='center');self.num.pack(side='left');self.num.bind('<Return>',lambda e:self.jump())
        self.count=tk.Label(p,text='/ 0',bg='white');self.count.pack(side='left')
        button(p,'▶',lambda:self.go(self.current()+1))
        self.switch=button(p,'Página única',self.change)
        button(p,'−',lambda:self.scale(.85))
        self.ratio=button(p,'Largura',lambda:self.scale(0))
        button(p,'+',lambda:self.scale(1.18))
        button(p,'Ajustar largura',lambda:self.scale(0))
        self.status=tk.Label(p,bg='white',fg=BLUE);self.status.pack(side='right',padx=10)
        self.area=tk.Frame(root);self.area.pack(fill='both',expand=True)
        self.v=ttk.Scrollbar(self.area,orient='vertical',command=self.ys);self.v.pack(side='right',fill='y')
        self.h=ttk.Scrollbar(self.area,orient='horizontal');self.h.pack(side='bottom',fill='x')
        self.cv=tk.Canvas(self.area,bg=BG,highlightthickness=0,yscrollcommand=self.v.set,xscrollcommand=self.h.set)
        self.cv.pack(fill='both',expand=True);self.h.config(command=self.cv.xview)
        cv=self.cv;cv.bind('<Configure>',self.resize);cv.bind('<MouseWheel>',self.wheel)
        cv.bind('<Button-1>',self.down);cv.bind('<B1-Motion>',self.move);cv.bind('<ButtonRelease-1>',self.up)
        cv.bind('<Double-Button-1>',lambda e:self.open() if not self.doc else None)
        for k,f in [('Control-o',self.open),('Control-s',self.save),('Control-z',self.undo),('F11',self.toggle),('Escape',lambda:self.toggle() if self.full else self.setmode('Mover')),('Next',lambda:self.go(self.current()+1)),('Prior',lambda:self.go(self.current()-1)),('Down',lambda:self.ys('scroll',1,'units')),('Up',lambda:self.ys('scroll',-1,'units'))]:
            root.bind('<'+k+'>',lambda e,fn=f:fn())
        root.protocol('WM_DELETE_WINDOW',self.close);self.setmode('Mover');self.voice=None
    def dirty(self):return any(self.marks.values())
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
        self.doc=doc;self.sizes=sizes;self.path=path;self.password=password;self.history=[];self.marks={};self.fit=True;self.index=0;self.drag=None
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
            cv.delete('all');cv.create_text(W/2,H/2-35,text='Oolivo PDF',fill=INK,font=('Segoe UI',32,'bold'))
            cv.create_text(W/2,H/2+20,text='Clique duas vezes para abrir um PDF   •   Ctrl + O',fill=BLUE,font=('Segoe UI',13));return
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
            self.setmode('Mover')
            for p in (self.top,self.bar,self.bottom):p.pack_forget()
        else:
            for p in (self.top,self.bar,self.bottom):p.pack(before=self.area,side='bottom' if p==self.bottom else 'top',fill='x')
    def setmode(self,m):
        self.mode=m;self.drag=None;self.cv.config(cursor='hand2' if m=='Mover' else 'crosshair')
        for name,b in self.buttons.items():b.config(bg='#dfebff' if name==m else 'white',fg=BLUE if name==m else INK)
    def geom(self,i):return self.layout[0 if self.single else i][1:]
    def draw(self,i):
        if i not in self.images:return
        x,y,w,h=self.geom(i);cv=self.cv;cv.delete('m'+str(i));tags=('p'+str(i),'m'+str(i))
        items=self.marks.get(i,[])[:]
        if self.drag and i==self.drag[0]:items.append((self.mode,self.drag[1],''))
        for kind,pts,label in items:
            line=[(x+a*w,y+b*h) for a,b in pts];u,v=line[0];a,b=line[-1]
            if kind=='Grifar':cv.create_rectangle(u,v,a,b,fill='#ffd500',outline='',stipple='gray50',tags=tags)
            elif kind=='Texto':cv.create_text(u,v,anchor='nw',font=('Arial',-max(1,int(13*self.zoom))),text=label,fill=INK,tags=tags)
            elif len(line)>1:
                if kind=='Sublinhar':line=[(u,v),(a,v)]
                cv.create_line(line,fill=RED,width=max(1,1.7*self.zoom),arrow='last' if kind=='Seta' else 'none',tags=tags)
    def remember(self,i):
        self.history.append((i,self.marks.get(i,[])[:]))
        if len(self.history)>100:self.history.pop(0)
    def down(self,e):
        self.cv.focus_set()
        if self.mode=='Mover':self.cv.scan_mark(e.x,e.y);return
        X,Y=self.cv.canvasx(e.x),self.cv.canvasy(e.y)
        for i,x,y,w,h in self.layout:
            if not (x<=X<=x+w and y<=Y<=y+h):continue
            pt=((X-x)/w,(Y-y)/h);items=self.marks.setdefault(i,[])
            if self.mode=='Texto':
                label=simpledialog.askstring('Anotação','Digite o texto')
                if label:self.remember(i);items.append(('Texto',[pt],label));self.draw(i)
            elif self.mode=='Borracha':
                for k in range(len(items)-1,-1,-1):
                    kind,points,label=items[k];xs=[x+a*w for a,b in points];ys=[y+b*h for a,b in points]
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
            if len(pts)>1:self.remember(i);self.marks[i].append((self.mode,pts,''))
            self.draw(i)
    def undo(self):
        if self.history:
            i,items=self.history.pop();self.marks[i]=items;self.go(i);self.draw(i)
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
        path=fd.asksaveasfilename(initialfile=Path(self.path).stem+' - anotado.pdf',defaultextension='.pdf',filetypes=[('Documento PDF','*.pdf')],confirmoverwrite=False)
        if not path:return
        if os.path.exists(path):mb.showinfo('Escolha outro nome','Use um novo nome para preservar os arquivos existentes.');return
        try:
            export(self.path,path,self.password,self.marks);self.status.config(text='Cópia salva')
            mb.showinfo('Oolivo PDF','Cópia salva em\n'+path)
        except Exception as e:mb.showerror('Erro ao salvar',str(e))

if __name__=='__main__':
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    root=tk.Tk();root.iconbitmap(str(Path(__file__).with_name('oolivo.ico')))
    app=Reader(root)
    if len(sys.argv)>1:root.after(200,lambda:app.open(sys.argv[1]))
    root.mainloop()
