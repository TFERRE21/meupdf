import subprocess as sp, time,os,re,xml.etree.ElementTree as ET,hashlib
from reportlab.pdfgen.canvas import Canvas
os.makedirs('shots',exist_ok=True)
def adb(*args):return sp.check_output(['adb',*args])
def shell(s):return adb('shell',s)
def tap(prefix):
 for _ in range(3):
  time.sleep(1)
  raw=shell('uiautomator dump /sdcard/view.xml >/dev/null && cat /sdcard/view.xml')
  for el in ET.fromstring(raw).iter('node'):
   if el.get('text','').strip().startswith(prefix):
    x,y,r,b=map(int,re.findall(r'\d+',el.get('bounds')))
    shell('input tap %s %s'%((x+r)//2,(y+b)//2));return
 print(raw.decode()[:1200]);raise Exception(prefix)
def shot(name):
 time.sleep(2);open('shots/'+name+'.png','wb').write(adb('exec-out','screencap','-p'))
pdf=Canvas('sample.pdf',pagesize=(420,620))
for idx,(title,sub,rows) in enumerate([('A água em movimento','O ciclo da água',['A energia do Sol aquece a superfície dos oceanos,','rios e lagos. Parte da água passa para o estado','gasoso e sobe pela atmosfera.','Ao encontrar ar mais frio, o vapor forma pequenas','gotas. Juntas, elas compõem as nuvens.','Quando as gotas crescem, a água volta à superfície','em forma de chuva.']),('Nascentes e rios','Da serra ao mar',['A água percorre caminhos diferentes.'])]):
 pdf.setFillColorRGB(.05,.17,.26);pdf.rect(0,456,420,164,fill=1,stroke=0)
 pdf.setFillColorRGB(.32,.91,.76);pdf.setFont('Helvetica-Bold',11);pdf.drawString(30,580,'CIÊNCIAS     /     CADERNO DE ESTUDOS')
 pdf.setFillColorRGB(1,1,1);pdf.setFont('Helvetica-Bold',29);pdf.drawString(30,514,title)
 pdf.setFillColorRGB(.03,.43,.38);pdf.setFont('Helvetica-Bold',21);pdf.drawString(30,407,sub)
 pdf.setFillColorRGB(.13,.22,.30);pdf.setFont('Helvetica',14)
 for i,line in enumerate(rows):pdf.drawString(30,366-22*i-14*(i//3),line)
 pdf.setFillColorRGB(.88,.97,.95);pdf.roundRect(28,67,363,68,10,fill=1,stroke=0)
 pdf.setFillColorRGB(.03,.36,.31);pdf.setFont('Helvetica-Bold',13);pdf.drawString(43,108,'PARA REVISAR');pdf.setFont('Helvetica',13);pdf.drawString(43,86,'Como se formam as nuvens?')
 pdf.drawString(30,28,'Unidade 01');pdf.drawRightString(390,28,str(idx+1));pdf.showPage()
pdf.save()
import glob
adb('install','-r',glob.glob('build/outputs/apk/debug/*.apk')[0])
pkg='br.com.oolivo.pdf'
key=hashlib.sha256(open('sample.pdf','rb').read()).hexdigest().lstrip('0')
open('demo.xml','w').write('<map><string name="last">'+key+'</string><string name="name:'+key+'">Ciências da natureza.pdf</string><int name="'+key+'total" value="2"/></map>')
shell('run-as '+pkg+' mkdir -p files shared_prefs')
for src,dst in [('demo.xml','shared_prefs/library.xml'),('sample.pdf','files/'+key+'.pdf')]:
 sp.run(['adb','shell','run-as '+pkg+' sh -c "cat > '+dst+'"'],stdin=open(src,'rb'),check=True)
for device,sz,dpi in [('phone','1080x1920',420),('tablet','1600x2560',300),('large','1600x2560',220)]:
 shell('am force-stop '+pkg);shell('wm size '+sz);shell('wm density '+str(dpi));time.sleep(2)
 shell('am start -W -n '+pkg+'/.Entry')
 tap('Prefiro');shot(device+'1');tap('Retomar');shot(device+'2');tap('Editar');shot(device+'3');tap('Ajustar');shot(device+'4');shell('input keyevent BACK')
