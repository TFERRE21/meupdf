"""Conversões locais. Arquivos de entrada nunca são substituídos."""
import os,io,re,math,zipfile
from pathlib import Path
from PIL import Image,ImageOps
from pypdf import PdfReader
import pypdfium2 as pdf
from docx import Document
from docx.shared import Inches,Pt
from docx.text.paragraph import Paragraph
from docx.table import Table
from openpyxl import Workbook,load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font,PatternFill,Alignment
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate,Paragraph as Para,Table as Grid,TableStyle,PageBreak,Spacer,Image as Pic
from reportlab.lib.styles import getSampleStyleSheet
from xml.sax.saxutils import escape

FORMATS=['PDF','DOCX','XLSX','JPG','PNG','TXT']
def clean(v):
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(v if v is not None else ''))
def cells(line):
    return re.split(r'\t| {2,}',line.strip()) if line.strip() else ['']
def picture(im):
    b=io.BytesIO();im.save(b,'PNG');return b.getvalue()
def raster(doc,i):
    p=doc[i]
    try:
        w,h=p.get_size();bm=p.render(scale=min(2.5,math.sqrt(14000000/(w*h)),6000/max(w,h)))
        try:return bm.to_pil().convert('RGB')
        finally:bm.close()
    finally:p.close()
def source_blocks(src,fmt,pw):
    ext=src.suffix.lower()
    if ext in ('.docx','.xlsx'):
        with zipfile.ZipFile(src) as z:
            if sum(x.file_size for x in z.infolist())>160000000:raise ValueError('Arquivo Office grande demais para conversão.')
    if ext=='.docx':
        from docx.oxml.ns import qn
        d=Document(src)
        for item in d.iter_inner_content():
            if isinstance(item,Paragraph):
                if item.text:yield 'text',clean(item.text)
                for el in item._p.xpath('.//a:blip'):
                    rel=el.get(qn('r:embed'))
                    if rel and rel in d.part.related_parts:
                        with Image.open(io.BytesIO(d.part.related_parts[rel].blob)) as im:yield 'img',picture(im.convert('RGB'))
            elif isinstance(item,Table):
                rows=[[clean(c.text) for c in row.cells] for row in item.rows]
                if rows:yield 'table',rows
    elif ext=='.xlsx':
        book=load_workbook(src,read_only=True,data_only=True,keep_links=False)
        try:
            for sheet in book.worksheets:
                if sheet.sheet_state!='visible':continue
                if (sheet.max_row or 1)*(sheet.max_column or 1)>300000:raise ValueError('Planilha muito extensa. Selecione uma área menor.')
                yield 'page',clean(sheet.title)
                rows=[]
                for row in sheet.values:
                    if any(v is not None for v in row):rows.append([clean(v) for v in row])
                if rows:yield 'table',rows
        finally:book.close()
    elif ext=='.pdf':
        doc=pdf.PdfDocument(str(src),password=pw or None)
        try:
            reader=PdfReader(str(src),password=pw or None) if fmt=='XLSX' else None
            for i in range(len(doc)):
                yield 'page',f'Página {i+1}'
                page=doc[i];t=page.get_textpage()
                try:txt=clean(t.get_text_bounded())
                finally:t.close();page.close()
                if txt.strip():
                    if reader:
                        try:txt=clean(reader.pages[i].extract_text(extraction_mode='layout')) or txt
                        except Exception:pass
                    yield 'text',txt
                else:yield 'img',picture(raster(doc,i))
        finally:doc.close()
    elif ext=='.txt':
        yield 'text',clean(src.read_text(encoding='utf-8-sig'))
    elif ext in ('.png','.jpg','.jpeg'):
        with Image.open(src) as im:
            im=ImageOps.exif_transpose(im).convert('RGBA')
            bg=Image.new('RGB',im.size,'white');bg.paste(im,mask=im.getchannel('A'))
            yield 'img',picture(bg)
    else:raise ValueError('Use DOCX, XLSX, PDF, JPG, PNG ou TXT.')
def word(blocks,out):
    d=Document();d.styles['Normal'].font.size=Pt(11)
    for kind,v in blocks:
        if kind=='page':
            if d.paragraphs or d.tables:d.add_page_break()
            if not v.startswith('Página '):d.add_heading(v,1)
        elif kind=='text':
            for line in v.splitlines():d.add_paragraph(line).paragraph_format.space_after=Pt(2)
        elif kind=='img':
            with Image.open(io.BytesIO(v)) as im:w=min(6,8.4*im.width/im.height)
            d.add_picture(io.BytesIO(v),width=Inches(w))
        else:
            n=max(map(len,v))
            for offset in range(0,n,7):
                if offset:d.add_page_break()
                table=d.add_table(rows=0,cols=min(7,n-offset));table.style='Table Grid'
                for row in v:
                    target=table.add_row().cells
                    for c,txt in zip(target,row[offset:offset+7]):c.text=txt
    d.save(out)
def excel(blocks,out):
    from openpyxl.drawing.image import Image as ExcelPic
    wb=Workbook();ws=wb.active;ws.title='Dados';pos=1
    for kind,v in blocks:
        if kind=='page':
            if pos==1:ws.title=v[:31]
            else:ws=wb.create_sheet(v[:31])
            pos=1;continue
        if kind=='img':
            image=ExcelPic(io.BytesIO(v));factor=min(1,820/image.width)
            image.width=int(image.width*factor);image.height=int(image.height*factor)
            ws.add_image(image,'A'+str(pos));pos+=int(image.height/18)+2;continue
        rows=v if kind=='table' else [cells(l) for l in v.splitlines() if l.strip()]
        for j,row in enumerate(rows):
            for k,val in enumerate(row,1):
                c=ws.cell(pos,k);c.value=val;c.data_type='s'
                c.alignment=Alignment(vertical='top',wrap_text=True)
                if j==0 and (kind=='table' or len(row)>1):
                    c.fill=PatternFill('solid',fgColor='204FCC');c.font=Font(color='FFFFFF',bold=True)
                col=ws.column_dimensions[get_column_letter(k)];col.width=min(75,max(col.width,len(val)+3))
            pos+=1
    wb.save(out)
def makepdf(blocks,out,wide):
    size=landscape(A4) if wide else A4
    width=size[0]-84;styles=getSampleStyleSheet();story=[]
    def para(t):return Para(escape(t).replace('\n','<br/>'),styles['BodyText'])
    for kind,v in blocks:
        if kind=='page':
            if story:story.append(PageBreak())
            story.append(Para(escape(v),styles['Heading2']))
        elif kind=='img':
            im=Pic(io.BytesIO(v));im._restrictSize(width,size[1]-92);story.append(im)
        elif kind=='text':
            for l in v.splitlines():story.append(para(l) if l else Spacer(1,10))
        else:
            n=max(map(len,v))
            for offset in range(0,n,7):
                if offset:story.append(PageBreak())
                grid=Grid([[para(cell) for cell in row[offset:offset+7]] for row in v],colWidths=[width/min(7,n-offset)]*min(7,n-offset),repeatRows=1,splitInRow=1)
                grid.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.45,colors.lightgrey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dce9ff')),('VALIGN',(0,0),(-1,-1),'TOP')]))
                story.extend([grid,Spacer(1,10)])
    if not story:raise ValueError('Nenhum conteúdo encontrado.')
    SimpleDocTemplate(out,pagesize=size,leftMargin=32,rightMargin=32,topMargin=32,bottomMargin=32).build(story)
def convert(source,dest,fmt,password=''):
    src=Path(source);dst=Path(dest);ext=src.suffix.lower()
    if dst.exists():raise FileExistsError('Use um novo nome para o destino.')
    if fmt in ('JPG','PNG'):
        doc=None;mem=io.BytesIO()
        if ext=='.pdf':doc=pdf.PdfDocument(str(src),password=password or None)
        elif ext in ('.docx','.xlsx','.txt'):
            makepdf(source_blocks(src,fmt,password),mem,ext=='.xlsx')
            doc=pdf.PdfDocument(mem.getvalue())
        saved=[]
        try:
            count=len(doc) if doc is not None else 1
            for i in range(count):
                im=raster(doc,i) if doc is not None else Image.open(io.BytesIO(next(source_blocks(src,fmt,password))[1])).convert('RGB')
                path=dst if count==1 else dst.with_name(f'{dst.stem}-{i+1:03d}{dst.suffix}')
                with path.open('xb') as out:
                    saved.append(path);im.save(out,'JPEG' if fmt=='JPG' else 'PNG',quality=94)
            return saved
        except Exception:
            for p in saved:p.unlink(missing_ok=True)
            raise
        finally:
            if doc is not None:doc.close()
    blocks=source_blocks(src,fmt,password);buf=io.BytesIO()
    if fmt=='DOCX':word(blocks,buf)
    elif fmt=='XLSX':excel(blocks,buf)
    elif fmt=='PDF':makepdf(blocks,buf,ext=='.xlsx')
    elif fmt=='TXT':
        text='\n'.join(v if k=='text' else '\n'.join('\t'.join(row) for row in v) for k,v in blocks if k in ('text','table'))
        if not text.strip():raise ValueError('Não há texto selecionável. Para digitalizações, use Word com a página como imagem.')
        buf.write(text.encode('utf-8-sig'))
    else:raise ValueError('Escolha outro formato.')
    with dst.open('xb') as f:f.write(buf.getbuffer())
    return [dst]
