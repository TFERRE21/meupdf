"""Prepare the Microsoft Store x64 payload after a Partner Center reservation."""
from pathlib import Path
import xml.etree.ElementTree as ET
import os,subprocess
from PIL import Image
import sys

def prepare(root,icon,name,publisher,display):
    if not all(x.strip() for x in (name,publisher,display)):raise ValueError("Product identity required")
    manifest=ET.fromstring(r'''<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10" xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10" xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities" IgnorableNamespaces="uap rescap">
    <Identity Version="2.1.0.0" ProcessorArchitecture="x64"/>
    <Properties>
      <DisplayName>Oolivo PDF</DisplayName>
      <PublisherDisplayName/>
      <Logo>Assets\Store.png</Logo>
    </Properties>
    <Dependencies><TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0"/></Dependencies>
    <Resources><Resource Language="pt-BR"/></Resources>
    <Applications>
      <Application Id="OolivoPDF" Executable="OolivoPDF.exe" EntryPoint="Windows.FullTrustApplication">
        <uap:VisualElements DisplayName="Oolivo PDF" Description="Leitor de PDF com caderno de estudo e fichas de revisão" BackgroundColor="transparent" Square150x150Logo="Assets\Medium.png" Square44x44Logo="Assets\Small.png"/>
        <Extensions>
          <uap:Extension Category="windows.fileTypeAssociation">
            <uap:FileTypeAssociation Name="pdf"><uap:SupportedFileTypes><uap:FileType>.pdf</uap:FileType></uap:SupportedFileTypes></uap:FileTypeAssociation>
          </uap:Extension>
        </Extensions>
      </Application>
    </Applications>
    <Capabilities><rescap:Capability Name="runFullTrust"/></Capabilities>
    </Package>''')
    for prefix,uri in [('', 'foundation/windows10'),('uap','uap/windows10'),('rescap','foundation/windows10/restrictedcapabilities')]:
        ET.register_namespace(prefix,'http://schemas.microsoft.com/appx/manifest/'+uri)
    manifest[0].set('Name',name);manifest[0].set('Publisher',publisher)
    manifest[1][1].text=display
    assets=root/'Assets';assets.mkdir(exist_ok=True)
    im=Image.open(icon).convert('RGBA')
    for key,size in [('Store',50),('Medium',150),('Small',44)]:
        im.resize((size,size),Image.Resampling.LANCZOS).save(assets/(key+'.png'))
    ET.ElementTree(manifest).write(root/'AppxManifest.xml',encoding='utf-8',xml_declaration=True)
if __name__=='__main__':
    root=Path('dist/OolivoPDF')
    if not (root/'OolivoPDF.exe').is_file():raise FileNotFoundError('Build OolivoPDF first')
    # MSIX reserves [Content_Types].xml. python-docx loads default.docx.
    import shutil
    templates=root/'_internal'/'docx'/'templates'
    unpacked=templates/'default-docx-template'
    if unpacked.is_dir():
        if not (templates/'default.docx').is_file():raise FileNotFoundError('default.docx')
        shutil.rmtree(unpacked)
    prepare(root,'oolivo.ico',*sys.argv[1:])
    sdk=Path(os.environ['ProgramFiles(x86)'])/'Windows Kits/10/bin'
    tool=max(sdk.glob('10.*/x64/makeappx.exe'),key=lambda p:tuple(map(int,p.parent.parent.name.split('.'))))
    subprocess.run([str(tool),'pack','/d',str(root),'/p','Oolivo-PDF-2.1.0.msix','/o'],check=True)
