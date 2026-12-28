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
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    sk=Ed25519PrivateKey.generate()
    pub=sk.public_key().public_bytes_raw()
    tok='OP1-'+base64.b64encode(sk.sign(b'oolivo-win-pro-1:ABC')).decode()
    assert valid('ABC',tok,pub) and not valid('XYZ',tok,pub) and not valid('ABC',tok)
    from tkinterdnd2 import TkinterDnD,DND_FILES
    root=TkinterDnD.Tk();a=Reader(root);root.update()
    a.cv.drop_target_register(DND_FILES);a.cv.dnd_bind('<<Drop>>',a.drop)
    a.build();assert a.cv.find_withtag('buy') and a.cv.find_withtag('open')
    assert CHECKOUT.startswith('https://')
    import unittest.mock as mock
    with mock.patch.object(a,'start_order') as go:
        a.buy.invoke()
        picker=root.grab_current()
        buttons=[b for b in picker.winfo_children() if isinstance(b,tk.Button)]
        assert len(buttons)==4
        buttons[1].invoke()
        go.assert_called_once_with('usd')
    assert pages_of('3, 1-2',3)==[2,0,1]
    assert pages_of('3-1',3)==[2,1,0]
    assert not a.buttons['Texto'][0].find_withtag('lock') and not a.buttons['Mover'][0].find_withtag('lock')
    assert not a.actions[1][0].find_withtag('lock')
    assert a.actions[2][1]=='Imprimir' and a.actions[3][1]=='Converter'
    a.converter();next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel)).destroy()
    for f,pw in [(source,''),(protected,'1234')]:
        simpledialog.askstring=lambda *args,**kw:pw
        mb.showerror=lambda *args:(_ for _ in ()).throw(Exception(args))
        a.open(f);root.update();assert len(a.doc)==3 and 'Oolivo' in a.page_text()
        a.scale(1.1);a.change();a.go(2);assert a.current()==2;a.change();a.go(0)
        a.toggle();a.toggle();root.update()
        a.collapse();a.collapse()
        assert not a.pro
        a.setmode('Texto')
        import unittest.mock as mock
        with mock.patch.object(a,'purchase') as dialog,mock.patch.object(fd,'asksaveasfilename') as save:
            save.return_value='';a.save();dialog.assert_not_called();save.assert_called_once()
        a.remember(0);a.marks[0]=[('Texto',[(.1,.2)],'Olá',INK,18,2,True)]
        a.undo();assert not a.dirty();a.redo();assert a.dirty()
        a.marks={};a.setmode('Mover')
        marks={0:[('Grifar',[(.05,.1),(.3,.2)],''),('Texto',[(.3,.3)],'Anotado')]}
        for kind in ['Retângulo','Elipse','Caneta','Seta','Sublinhar','Riscar']:
            marks[0].append((kind,[(.1,.4),(.4,.6)],'',BLUE,14,3,False))
        marks[0].append(('Texto',[(.25,.2)],'Linha um\nLinha dois',INK,20,2,True))
        out=f+'-copy.pdf';export(f,out,pw,marks)
        reader=PdfReader(out);assert reader.is_encrypted==bool(pw)
        if pw:assert reader.decrypt(pw)
        assert 'Anotado' in reader.pages[0].extract_text() and 'Oolivo' in reader.pages[0].extract_text()
        assert len(reader.pages)==3
        import win32print,reader
        with mock.patch.object(win32print,'EnumPrinters',return_value=[(0,'','Teste','')]),mock.patch.object(reader,'send_print') as send:
            a.print_pdf()
            def children(w):
                for child in w.winfo_children():
                    yield child
                    yield from children(child)
            printbtn=next(x for x in children(root) if isinstance(x,tk.Button) and x.cget('text')=='Imprimir')
            printbtn.invoke()
            send.assert_called_once_with(a.doc,'Teste',[0,1,2],1)
        buf=io.BytesIO()
        export(f,buf,pw,marks,[2,0],0,'nova')
        part=PdfReader(buf);assert part.decrypt('nova') and len(part.pages)==2 and 'Anotado' in part.pages[1].extract_text()
        buf=io.BytesIO();export(f,buf,pw,marks,[0],90)
        rotated=PdfReader(buf)
        if pw:rotated.decrypt(pw)
        assert rotated.pages[0].rotation==90
        a.marks=marks;temp=a.output_doc();im=render_output(temp,0);assert im.width>0;temp.close();a.marks={}
        a.doc.close();a.doc=None
    import reader
    a.order=Path(folder)/'order';a.receipt=Path(folder)/'receipt'
    a.task=lambda work,cb:cb(work())
    with mock.patch.object(reader,'CHECKOUT','https://example.invalid'),mock.patch.object(reader,'remote') as api,mock.patch.object(webbrowser,'open',return_value=True) as show,mock.patch.object(mb,'showinfo'):
        api.side_effect=[dict(order='cs_live_example',url='https://checkout.stripe.com/c/pay/example'),dict(active=True,device=a.code)]
        a.start_order('brl')
        show.assert_called_once_with('https://checkout.stripe.com/c/pay/example')
        assert a.pro and a.recover() and not a.buttons['Texto'][0].find_withtag('lock') and not a.actions[1][0].find_withtag('lock')
        api.side_effect=[dict(ended=True)]
        a.verify_order()
        assert not a.pro and not a.recover()
    root.destroy()
assert newer({'version':'2.1.1','sha256':'0'*64})
assert not newer({'version':'1.2.0','sha256':'0'*64})
assert not newer({'version':'2.0.0','sha256':'x'})
print('Desktop tests OK')

