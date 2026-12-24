import faulthandler;faulthandler.dump_traceback_later(90,exit=True)
import os,sys,time,ctypes

sys.path.insert(0,os.getcwd())
from reader import Reader,Canvas,HexColor,tk
from tkinterdnd2 import TkinterDnD
from PIL import ImageGrab
r=TkinterDnD.Tk()
app=Reader(r)
r.geometry('1440x880+0+0')
def tick():
    for i in range(15):r.update();time.sleep(.04)
def shot(w):
    tick()
    h=ctypes.windll.user32.GetAncestor(w.winfo_id(),2)
    return ImageGrab.grab(window=h)
shot(r).save('inicio.png')
c=Canvas('Plano.pdf',pagesize=(720,900))
for i in range(1,4):
    def line(x,y,t,size,col='#132D52'):
        c.setFillColor(HexColor(col));c.setFont('Helvetica-Bold',size);c.drawString(x,y,t)
    line(54,838,'CADERNO DE ESTUDOS     /     SEMANA 0'+str(i),11,'#245BD4')
    line(54,770,'Plano de leitura',38)
    line(54,736,'Uma rotina simples para compreender e revisar cada capítulo.',15,'#506787')
    for j,(a,b) in enumerate([('Leitura inicial','Observe os títulos e anote as perguntas que você quer responder.'),('Leitura atenta','Marque as ideias principais e registre um exemplo de cada conceito.'),('Revisão','Feche o livro e explique com suas palavras o que aprendeu.')]):
        y=666-104*j
        c.setFillColor(HexColor('#EDF4FF'));c.roundRect(54,y-43,612,82,10,fill=1,stroke=0)
        line(74,y,'0'+str(j+1),18,'#245BD4');line(118,y,a,17);line(118,y-23,b,12,'#425873')
    c.showPage()
c.save()
app.open(os.path.abspath('Plano.pdf'))
shot(r).save('leitura.png')

app.marks={0:[('Grifar',[(.06,.128),(.57,.168)],''),('Texto',[(.1,.66)],'Rever os pontos principais amanhã','#225add',16,2,True)]}
app.draw(0)
assert 'Plano' in list(app.notes())[0][1],list(app.notes())
app.toggle_guide();assert app.cv.find_withtag('guide')
app.dark();shot(r).save('foco.png')
app.dark();app.toggle_guide()
app.notebook()
d=next(w for w in r.winfo_children() if isinstance(w,tk.Toplevel))
tick()
img=shot(r);popup=shot(d)
img.paste(popup,((img.width-popup.width)//2,(img.height-popup.height)//2))
img.save('caderno.png');d.destroy()
app.autoplay();tick();app.pause()
app.go(1);app.remember_page();assert list(app.recent.values())[0]==1
from unittest.mock import patch
from pypdf import PdfReader
from tkinter import filedialog as fd,messagebox as mb,simpledialog
with patch.object(mb,'showinfo'),patch.object(mb,'showerror',side_effect=AssertionError),patch.object(mb,'askyesno',return_value=True),patch.object(simpledialog,'askinteger',return_value=1),patch.object(simpledialog,'askstring',return_value='2'),patch.object(fd,'askopenfilename',return_value='Plano.pdf'),patch.object(fd,'askopenfilenames',return_value=['Plano.pdf','Plano.pdf']):
    app.pro=True
    for op,num in [('insert',6),('remove',2),('merge',6),('stamp',3),('compress',3)]:
        with patch.object(fd,'asksaveasfilename',return_value=op+'.pdf'):app.tools(op)
        assert len(PdfReader(op+'.pdf').pages)==num
    app.pro=False
    with patch.object(fd,'asksaveasfilename',return_value='free.pdf'):app.save()
    assert 'Rever' in PdfReader('free.pdf').pages[0].extract_text()
r.destroy()
from study import recognize
import asyncio
from pathlib import Path

import threading
results=[]
def test_ocr():
    import ctypes
    ctypes.windll.ole32.CoInitializeEx(None,0)
    from winrt.windows.media.ocr import OcrEngine
    if OcrEngine.try_create_from_user_profile_languages():
        result=asyncio.run(recognize(Path('leitura.png').resolve()))
        assert result.strip()
        print('OCR text recognized',len(result),flush=True)
    else:print('OCR language unavailable on runner',flush=True)
    results.append(True)
worker=threading.Thread(target=test_ocr,daemon=True)
worker.start()
worker.join(35)
assert results,'OCR thread did not finish'
