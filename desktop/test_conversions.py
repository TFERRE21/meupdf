from conversions import *
import tempfile
with tempfile.TemporaryDirectory() as t:
    d=Path(t)
    doc=Document();doc.add_paragraph('Ação e leitura')
    row=doc.add_table(rows=1,cols=2).rows[0].cells
    row[0].text='Cidade';row[1].text='Brasília'
    doc.save(d/'w.docx')
    def go(src,dst):
        return convert(d/src,d/dst,dst.split('.')[-1].upper())
    go('w.docx','e.xlsx')
    assert load_workbook(d/'e.xlsx').active['B2'].value=='Brasília'
    go('e.xlsx','b.docx')
    assert Document(d/'b.docx').tables[0].cell(1,1).text=='Brasília'
    go('e.xlsx','a.pdf');go('w.docx','b.pdf')
    go('a.pdf','test.docx');go('b.pdf','test.xlsx')
    assert 'Brasília' in PdfReader(d/'a.pdf').pages[0].extract_text()
    assert any('Brasília' in p.text for p in Document(d/'test.docx').paragraphs)
    go('b.pdf','text.txt');go('text.txt','text.docx')
    go('w.docx','w.png');go('w.png','w.jpg');go('w.jpg','im.pdf')
    go('im.pdf','scan.docx')
    assert Document(d/'scan.docx').inline_shapes
    c=Canvas(str(d/'mult.pdf'))
    for i in range(2):c.drawString(10,20,'teste');c.showPage()
    c.save()
    assert len(go('mult.pdf','output.jpg'))==2
    try:go('mult.pdf','output.jpg')
    except FileExistsError:pass
    else:raise AssertionError('overwrite')
    assert (d/'output-001.jpg').exists()
print('Conversions OK')