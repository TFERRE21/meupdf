package br.com.oolivo.pdf;
import java.io.*;
import java.util.zip.*;
import java.nio.charset.StandardCharsets;

final class OfficeWriter {
 static final String XML="<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>";
 static final String NS="http://schemas.openxmlformats.org/";
 static final String REL=NS+"officeDocument/2006/relationships";
 static final String MIME="application/vnd.openxmlformats-officedocument.";
 static String type(boolean sheet){return MIME+(sheet?"spreadsheetml.sheet":"wordprocessingml.document");}
 static void put(ZipOutputStream z,String name,String text)throws IOException{
  z.putNextEntry(new ZipEntry(name));z.write((XML+text).getBytes(StandardCharsets.UTF_8));z.closeEntry();
 }
 static String rel(String kind,String file){
  return "<Relationships xmlns='"+NS+"package/2006/relationships'><Relationship Id='rId1' Type='"+REL+"/"+kind+"' Target='"+file+"'/></Relationships>";
 }
 static void write(OutputStream dest,boolean sheet,String source)throws IOException{
  if(source.trim().isEmpty()||source.length()>300000)throw new IOException();
  String path=sheet?"xl/workbook.xml":"word/document.xml";
  try(ZipOutputStream z=new ZipOutputStream(dest)){
   put(z,"[Content_Types].xml","<Types xmlns='"+NS+"package/2006/content-types'><Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/><Default Extension='xml' ContentType='application/xml'/><Override PartName='/"+path+"' ContentType='"+type(sheet)+".main+xml'/>"+(sheet?"<Override PartName='/xl/worksheets/sheet1.xml' ContentType='"+MIME+"spreadsheetml.worksheet+xml'/>":"")+"</Types>");
   put(z,"_rels/.rels",rel("officeDocument",path));
   StringBuilder b=new StringBuilder();
   int row=0;
   for(String line:source.replaceAll("[\\x00-\\x08\\x0B-\\x1F]","").split("\n",-1)){
    if(++row>10000)throw new IOException();
    if(!sheet){b.append("<w:p><w:r><w:t xml:space='preserve'>").append(Office.esc(line)).append("</w:t></w:r></w:p>");continue;}
    b.append("<row r='"+row+"'>");int col=0;
    for(String cell:line.split("\t",-1)){
     if(++col>256||cell.length()>32767||b.length()>4000000)throw new IOException();
     String ref=Office.col(col)+row;
     b.append("<c r='"+ref+"'");
     if(cell.matches("-?(0|[1-9][0-9]{0,10})([,.][0-9]{1,4})?"))b.append("><v>"+cell.replace(',','.')+"</v>");
     else b.append(" t='inlineStr'><is><t xml:space='preserve'>").append(Office.esc(cell)).append("</t></is>");
     b.append("</c>");
    }
    b.append("</row>");
   }
   if(!sheet)put(z,path,"<w:document xmlns:w='"+NS+"wordprocessingml/2006/main'><w:body>"+b+"<w:sectPr/></w:body></w:document>");
   else{
    String ns=NS+"spreadsheetml/2006/main";
    put(z,path,"<workbook xmlns='"+ns+"' xmlns:r='"+REL+"'><sheets><sheet name='Planilha 1' sheetId='1' r:id='rId1'/></sheets></workbook>");
    put(z,"xl/_rels/workbook.xml.rels",rel("worksheet","worksheets/sheet1.xml"));
    put(z,"xl/worksheets/sheet1.xml","<worksheet xmlns='"+ns+"'><cols><col min='1' max='256' width='19' customWidth='1'/></cols><sheetData>"+b+"</sheetData></worksheet>");
   }
  }
 }
}