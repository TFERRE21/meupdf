import tkinter as tk
from tkinter import filedialog as fd, messagebox as mb, simpledialog
from pathlib import Path
import json, tempfile, os, io, asyncio
from PIL import ImageTk
from pypdf import PdfReader,PdfWriter
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
BLUE='#215adc'
INK='#102440'
BG='#edf3ff'

def write_new(writer,dest):
    with open(dest,'xb') as f:
        try:writer.write(f)
        except Exception:
            f.close()
            os.remove(dest)
            raise

async def recognize(path):
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage import StorageFile,FileAccessMode
    from winrt.windows.graphics.imaging import BitmapDecoder
    engine=OcrEngine.try_create_from_user_profile_languages()
    if not engine:raise ValueError('Instale o reconhecimento de texto do idioma nas configurações do Windows.')
    file=await StorageFile.get_file_from_path_async(str(path))
    stream=await file.open_async(FileAccessMode.READ)
    try:
        decoder=await BitmapDecoder.create_async(stream)
        bitmap=await decoder.get_software_bitmap_async()
        try:return '\n'.join(line.text for line in (await engine.recognize_async(bitmap)).lines)
        finally:bitmap.close()
    finally:stream.close()

class Study:
    def init_study(self):
        self.secondary=None
        self.night=self.guide=False
        self.timer=None
        self.speed=35
        self.rate=0
        self.skip_history=False
        self.store=self.lic.with_name('reading.json')
        try:
            self.recent={k:v for k,v in json.loads(self.store.read_text('utf8')).items() if isinstance(k,str) and isinstance(v,int) and v>=0}
        except Exception:self.recent={}
        self.r.bind('<space>',lambda e:self.autoplay() if self.doc and e.widget!=self.num else None)
        self.r.bind('<Control-j>',lambda e:self.notebook())
        self.r.bind('<F8>',lambda e:self.toggle_guide())
        self.r.bind('<Control-h>',lambda e:self.library())
        self.r.bind('<Control-Up>',lambda e:self.pace(10))
        self.r.bind('<Control-Down>',lambda e:self.pace(-10))
    def persist(self):
        try:
            self.store.parent.mkdir(exist_ok=True,parents=True)
            tmp=self.store.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.recent),'utf8')
            tmp.replace(self.store)
        except OSError:self.status.config(text='Histórico indisponível')
    def remember_page(self):
        self.pause()
        if not self.doc or self.password or self.skip_history:return
        self.recent={str(Path(self.path).absolute()):self.current(),**{k:v for k,v in list(self.recent.items())[:9] if k!=str(Path(self.path).absolute())}}
        self.persist()
    def panel(self,title):
        d=tk.Toplevel(self.r);d.title('Oolivo PDF • '+title);d.transient(self.r)
        d.configure(bg='white')
        tk.Label(d,text=title,bg=INK,fg='white',font=('Segoe UI',16,'bold'),padx=20,pady=16,anchor='w').pack(fill='x')
        p=tk.Frame(d,bg='white',padx=18,pady=15);p.pack(fill='both',expand=True)
        d.bind('<Escape>',lambda e:d.destroy())
        return d,p
    def tile(self,p,name,cmd,row,col=0):
        tk.Button(p,text=name,command=cmd,bg=BG,fg=INK,font=('Segoe UI',11,'bold'),padx=12,pady=10,relief='flat',cursor='hand2',anchor='w').grid(row=row,column=col,sticky='ew',padx=3,pady=3)
    def study(self):
        d,p=self.panel('Leitura e estudo')
        def run(fn):
            d.destroy()
            if not self.doc:self.open()
            if self.doc:fn()
        entries=[('▶  Rolagem   •   Espaço',self.autoplay),('Velocidade da rolagem',self.pace),('Régua de leitura   •   F8',self.toggle_guide),('Modo noturno',self.dark),('Caderno   •   Ctrl + J',self.notebook),('Revisar com fichas',lambda:self.notebook(True)),('Dois PDFs lado a lado',self.dual),('Extrair texto   •   OCR local',self.ocr),('Velocidade da voz',self.voice_rate),('Miniaturas e recentes',self.library)]
        for i,(name,fn) in enumerate(entries):
            self.tile(p,name,lambda f=fn:run(f),i//2,i%2)
    def library(self):
        self.remember_page()
        d,p=self.panel('Biblioteca   /   Neste computador')
        if self.doc:
            grid=tk.Frame(p,bg='white');grid.pack()
            start=[self.current()//4*4]
            def display(delta):
                start[0]=min((len(self.doc)-1)//4*4,max(0,start[0]+delta))
                for child in grid.winfo_children():child.destroy()
                self.tile(grid,'‹',lambda:display(-4),0)
                for j in range(start[0],min(start[0]+4,len(self.doc))):
                    page=self.doc[j];bm=page.render(scale=135/max(self.sizes[j]))
                    im=ImageTk.PhotoImage(bm.to_pil().copy());bm.close();page.close()
                    b=tk.Button(grid,image=im,text=str(j+1),compound='top',bg=BG,relief='flat',command=lambda i=j:(d.destroy(),self.go(i)))
                    b.image=im;b.grid(row=0,column=j-start[0]+1,padx=4)
                self.tile(grid,'›',lambda:display(4),0,5)
            display(0)
        tk.Label(p,text='RECENTES   •   Apenas PDFs sem senha',bg='white',fg=BLUE).pack(anchor='w',pady=8)
        def reopen(path):
            d.destroy()
            if Path(path).is_file():self.open(path)
            else:mb.showinfo('Biblioteca','Arquivo movido ou removido.')
        for path,n in self.recent.items():
            tk.Button(p,text=f'{Path(path).name[:55]}     /     pág. {n+1}',command=lambda k=path:reopen(k),anchor='w',bg=BG,fg=INK,relief='flat',pady=4).pack(fill='x',pady=1)
        self.mk(p,'Abrir PDF',lambda:(d.destroy(),self.open()),BLUE,'white')
        self.mk(p,'Limpar recentes',lambda:(self.recent.clear(),setattr(self,'skip_history',True),self.persist(),d.destroy()))
    def voice_rate(self):
        n=simpledialog.askinteger('Voz','De −5 (lenta) a 5 (rápida)',initialvalue=self.rate,minvalue=-5,maxvalue=5)
        if n is not None:
            self.rate=n
            if self.voice:self.voice.Rate=n
    def pace(self,delta=0):
        n=self.speed+delta if delta else simpledialog.askinteger('Rolagem','Pixels por segundo (5 a 200) • Ctrl + ↑ / ↓',initialvalue=self.speed,minvalue=5,maxvalue=200)
        if n is not None:self.speed=max(5,min(200,n))
    def pause(self):
        if self.timer is not None:self.r.after_cancel(self.timer)
        self.timer=None
        self.status.config(text='')
    def autoplay(self):
        if self.timer is not None:return self.pause()
        self.setmode('Mover')
        if self.single:self.change()
        self.status.config(text='Espaço • Pausar')
        def step():
            if self.cv.yview()[1]>=.999999:return self.pause()
            self.ys('moveto',self.cv.yview()[0]+1/self.height)
            self.timer=self.r.after(max(5,round(1000/self.speed)),step)
        step()
    def toggle_guide(self):
        self.guide=not self.guide;self.paint()
    def ruler(self):
        cv=self.cv;cv.delete('guide')
        if self.guide:
            y=cv.canvasy(cv.winfo_height()*.43)
            x=cv.canvasx(0)
            for t in (y-22,y+22):cv.create_line(x,t,x+cv.winfo_width(),t,fill='#26acb0',width=2,tags='guide')
    def dark(self):
        self.night=not self.night;self.build()
    def notes(self):
        for i,marks in sorted(self.marks.items()):
            for kind,pts,label,*_ in marks:
                if kind=='Texto':yield i,label
                if kind!='Grifar':continue
                page=self.doc[i];text=page.get_textpage()
                try:
                    x,y=zip(*pts);w,h=self.sizes[i]
                    excerpt=text.get_text_bounded(min(x)*w,(1-max(y))*h,max(x)*w,(1-min(y))*h).strip()
                    yield i,excerpt or '[Grifo sem texto selecionável]'
                finally:text.close();page.close()
    def notebook(self,cards=False):
        if not self.doc:return
        self.pause()
        data=list(self.notes())
        if not data:return mb.showinfo('Caderno','Grife um trecho ou adicione texto nesta sessão para criar fichas.')
        d,p=self.panel('Fichas de revisão' if cards else 'Caderno de estudo   /   Sessão atual')
        box=tk.Text(p,width=55,height=12,wrap='word',font=('Segoe UI',13),bg=BG,fg=INK,relief='flat',padx=18,pady=16)
        box.pack()
        idx=[0]
        full='\n\n'.join(f'Página {i+1}\n{s}' for i,s in data)
        def show(delta=0,reveal=False):
            idx[0]=(idx[0]+delta)%len(data)
            i,s=data[idx[0]]
            value=f'Ficha {idx[0]+1} de {len(data)}     /     Página {i+1}\n\n'+(s if reveal else 'O que você marcou nesta página?\n\n'+s[:24]+'…')
            box.config(state='normal');box.delete('1.0','end');box.insert('end',value if cards else full);box.config(state='disabled')
        show()
        if cards:
            self.mk(p,'Revelar',lambda:show(0,True),BLUE,'white')
            self.mk(p,'Próxima',lambda:show(1))
            self.mk(p,'Ir à página',lambda:(d.destroy(),self.go(data[idx[0]][0])))
        else:
            self.mk(p,'Revisar fichas',lambda:(d.destroy(),self.notebook(True)),BLUE,'white')
            self.mk(p,'Salvar TXT',lambda:self.save_notes(full))
    def save_notes(self,value):
        if self.password and not mb.askyesno('Caderno','O TXT ficará sem senha. Continuar?'):return
        path=fd.asksaveasfilename(defaultextension='.txt',confirmoverwrite=False)
        if path:
            try:
                with open(path,'x',encoding='utf-8-sig') as f:f.write(value)
            except OSError as e:mb.showerror('Caderno',str(e))
    def ocr(self):
        from reader import render_output
        im=render_output(self.doc,self.current()).convert('RGB');im.thumbnail((2500,2500))
        self.status.config(text='OCR em andamento')
        def work():
            with tempfile.TemporaryDirectory() as folder:
                file=Path(folder)/'page.png';im.save(file)
                import ctypes
                hr=ctypes.windll.ole32.CoInitializeEx(None,0)
                try:return asyncio.run(asyncio.wait_for(recognize(file),timeout=35))
                finally:
                    if hr in (0,1):ctypes.windll.ole32.CoUninitialize()
        def finish(text):
            self.status.config(text='')
            if not text:return mb.showinfo('OCR','Sem texto reconhecido. Verifique o pacote de OCR do idioma no Windows.')
            d,p=self.panel('Texto reconhecido   /   Revise antes de usar')
            box=tk.Text(p,width=64,height=18,wrap='word');box.pack();box.insert('end',text)
            self.mk(p,'Copiar',lambda:(d.clipboard_clear(),d.clipboard_append(box.get('1.0','end-1c'))),BLUE,'white')
        self.task(work,finish)
    def dual(self):
        if self.secondary and self.secondary.r.winfo_exists():
            self.secondary.r.lift();return
        path=fd.askopenfilename(filetypes=[('PDF','*.pdf')])
        if not path:return
        d=tk.Toplevel(self.r);other=type(self)(d)
        other.open(path)
        if not other.doc:d.destroy();return
        self.secondary=other
        self.r.bind('<F6>',lambda e:self.restore_size())
        w=self.r.winfo_screenwidth()//2;h=self.r.winfo_screenheight()-100
        for window,x in [(self.r,0),(d,w)]:
            window.state('normal');window.minsize(420,400);window.geometry(f'{w-16}x{h}+{x}+0')
        for app in [self,other]:
            if not app.folded:app.collapse()
        d.bind('<Destroy>',lambda e:self.restore_size() if e.widget==d else None)
    def restore_size(self):
        self.r.minsize(840,570)
        self.r.state('zoomed')
        if self.folded:self.collapse()
    def tools(self,op):
        from reader import export,pages_of
        if op!='merge' and not self.pro:return self.purchase()
        try:
            if op=='batch':
                from conversions import convert,FORMATS
                paths=fd.askopenfilenames(filetypes=[('Arquivos','*.pdf *.docx *.xlsx *.txt *.jpg *.png *.jpeg')])
                if not paths:return
                fmt=simpledialog.askstring('Converter em lote','Destino • '+', '.join(FORMATS),initialvalue='PDF')
                if not fmt:return
                fmt=fmt.upper()
                if fmt not in FORMATS:raise ValueError('Formato inválido')
                folder=fd.askdirectory()
                if not folder:return
                errors=[]
                for path in paths:
                    try:
                        if Path(path).suffix.lower()=='.pdf' and PdfReader(path).is_encrypted:raise ValueError('Use a conversão individual para arquivos protegidos.')
                        convert(path,Path(folder)/(Path(path).stem+' - convertido.'+fmt.lower()),fmt)
                    except Exception as e:errors.append(Path(path).name+' • '+str(e))
                return mb.showinfo('Lote',f'{len(paths)-len(errors)} de {len(paths)} arquivos convertidos.\n'+'\n'.join(errors[:8]))
            w=PdfWriter()
            if op=='merge':
                paths=fd.askopenfilenames(filetypes=[('PDF','*.pdf')])
                if not paths:return
                if not mb.askyesno('Juntar originais','Ordem dos arquivos em disco, sem alterações desta sessão\n\n'+'\n'.join(Path(k).name for k in paths)):return
                for path in paths:
                    src=PdfReader(path)
                    if src.is_encrypted:raise ValueError('A junção aceita apenas PDFs sem senha.')
                    w.append(src)
            else:
                if not self.doc:return mb.showinfo('PDF','Abra um documento.')
                buf=io.BytesIO()
                export(self.path,buf,self.password,self.marks);buf.seek(0)
                src=PdfReader(buf)
                if src.is_encrypted:src.decrypt(self.password)
                w.clone_document_from_reader(src)
                if op=='remove':
                    spec=simpledialog.askstring('Remover páginas','Páginas a excluir na cópia, por exemplo 2, 4-7')
                    if not spec:return
                    omit=set(pages_of(spec,len(w.pages)))
                    if len(omit)>=len(w.pages):raise ValueError('Mantenha pelo menos uma página.')
                    for i in sorted(omit,reverse=True):del w.pages[i]
                elif op=='insert':
                    path=fd.askopenfilename(filetypes=[('PDF','*.pdf')])
                    if not path:return
                    pos=simpledialog.askinteger('Inserir PDF','Depois de qual página? 0 para o início',minvalue=0,maxvalue=len(w.pages),initialvalue=self.current()+1)
                    if pos is None:return
                    w.merge(pos,path)
                elif op=='compress':
                    quality=simpledialog.askinteger('Compactar imagens','Qualidade de 30 a 95. Pode reduzir a nitidez. O tamanho final varia.',initialvalue=75,minvalue=30,maxvalue=95)
                    if not quality:return
                    done=set()
                    for page in w.pages:
                        for image in list(page.images):
                            ref=image.indirect_reference
                            if not ref or ref.idnum in done:continue
                            done.add(ref.idnum)
                            if image.image.mode=='RGB' and '/SMask' not in ref.get_object():image.replace(image.image,quality=quality)
                        page.compress_content_streams()
                elif op in ('stamp','sign'):
                    if op=='stamp':
                        value=simpledialog.askstring('Marca-d’água','Texto em todas as páginas')
                        if not value:return
                    else:
                        value=fd.askopenfilename(title='Assinatura visual em imagem, sem certificado digital',filetypes=[('Imagem','*.jpg *.jpeg *.png')])
                        if not value:return
                        pct=simpledialog.askinteger('Assinatura','Posição horizontal do centro em %',initialvalue=75,minvalue=15,maxvalue=85)
                        if pct is None:return
                        y=simpledialog.askinteger('Assinatura','Altura desde a base da página em %',initialvalue=12,minvalue=6,maxvalue=94)
                        if y is None:return
                    for i,page in enumerate(w.pages):
                        if op=='sign' and i!=self.current():continue
                        if page.rotation:page.transfer_rotation_to_content()
                        a,b=float(page.mediabox.width),float(page.mediabox.height)
                        mem=io.BytesIO();c=Canvas(mem,pagesize=(a,b))
                        if op=='stamp':
                            c.translate(a/2,b/2);c.rotate(35);c.setFillAlpha(.2)
                            c.setFont('Helvetica-Bold',min(52,a/max(1,len(value))))
                            c.drawCentredString(0,0,value)
                        else:c.drawImage(ImageReader(value),a*(pct/100-.14),b*(y/100-.05),a*.28,b*.10,preserveAspectRatio=True,mask='auto')
                        c.save();mem.seek(0);page.merge_page(PdfReader(mem).pages[0])
                if src.is_encrypted:w.encrypt(self.password,algorithm='AES-256')
            dst=fd.asksaveasfilename(defaultextension='.pdf',filetypes=[('PDF','*.pdf')],confirmoverwrite=False)
            if dst:
                write_new(w,dst)
                mb.showinfo('PDF','Cópia salva em '+dst)
        except Exception as e:mb.showerror('Ferramentas',str(e))
