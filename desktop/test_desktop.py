from reader import *
from PIL import ImageDraw
import tempfile
im=Image.new('RGBA',(256,256));d=ImageDraw.Draw(im)
d.rounded_rectangle((3,3,253,253),54,fill=BLUE)
d.polygon([(65,36),(147,36),(194,83),(194,216),(65,216)],fill='white')
d.polygon([(146,36),(146,84),(194,84)],fill='#98bfff')
d.ellipse((83,94,174,185),outline=BLUE,width=21)
d.ellipse((148,154,177,183),fill='#ff5962')
im.save('oolivo.ico')
with tempfile.TemporaryDirectory() as folder:
    source=os.path.join(folder,'sample.pdf')
    c=Canvas(source)
    for n in range(3):c.drawString(50,700,'Oolivo teste');c.showPage()
    c.save()
    protected=source+'p.pdf'
    w=PdfWriter(clone_from=source);w.encrypt('1234',algorithm='AES-256');w.write(protected)
    root=tk.Tk();a=Reader(root);root.update()
    for f,pw in [(source,''),(protected,'1234')]:
        simpledialog.askstring=lambda *args,**kw:pw
        mb.showerror=lambda *args:(_ for _ in ()).throw(Exception(args))
        a.open(f);root.update();assert len(a.doc)==3 and 'Oolivo' in a.page_text()
        a.scale(1.1);a.change();a.go(2);assert a.current()==2;a.change();a.go(0)
        a.toggle();a.toggle();root.update()
        marks={0:[('Grifar',[(.05,.1),(.3,.2)],''),('Texto',[(.3,.3)],'Anotado')]}
        out=f+'-copy.pdf';export(f,out,pw,marks)
        reader=PdfReader(out);assert reader.is_encrypted==bool(pw)
        if pw:assert reader.decrypt(pw)
        assert 'Anotado' in reader.pages[0].extract_text() and 'Oolivo' in reader.pages[0].extract_text()
        assert len(reader.pages)==3
        a.doc.close();a.doc=None
    root.destroy()
print('Desktop tests OK')
