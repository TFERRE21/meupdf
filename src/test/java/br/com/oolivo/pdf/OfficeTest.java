package br.com.oolivo.pdf;
import org.junit.Test;
import static org.junit.Assert.*;
import java.io.*;
import java.util.zip.*;
public class OfficeTest {
 Office open(String... files)throws Exception{
  ByteArrayOutputStream buf=new ByteArrayOutputStream();
  try(ZipOutputStream zip=new ZipOutputStream(buf)){
   for(int i=0;i<files.length;i+=2){zip.putNextEntry(new ZipEntry(files[i]));zip.write(files[i+1].getBytes("UTF-8"));zip.closeEntry();}
  }
  return new Office(new ByteArrayInputStream(buf.toByteArray()));
 }
 @Test public void word()throws Exception{
  assertEquals("<p>Olá &lt;olá&gt;</p>",open("word/document.xml","<w:p xmlns:w='doc'><w:r><w:t>Olá </w:t></w:r><w:t>&lt;olá&gt;</w:t></w:p>").pages.get("Word"));
 }
 @Test public void excel()throws Exception{
  Office o=open("xl/workbook.xml","<book xmlns:r='links'><sheet r:id='r1' name='Vendas'/><sheet r:id='r2' name='Outra'/></book>",
  "xl/_rels/workbook.xml.rels","<rels><Relationship Id='r1' Target='worksheets/sheet1.xml'/><Relationship Id='r2' Target='/xl/worksheets/sheet2.xml'/></rels>",
  "xl/sharedStrings.xml","<sst><si><t>Saldo</t></si></sst>",
  "xl/worksheets/sheet1.xml","<sheetData><row r='1'><c r='A1' t='s'><v>0</v></c><c r='C1'><f>1+1</f><v>2</v></c></row></sheetData>",
  "xl/worksheets/sheet2.xml","<sheetData/>");
  assertEquals(2,o.pages.size());assertTrue(o.pages.get("Vendas").contains("<td>Saldo</td><td></td><td>2</td>"));
 }
 @Test(expected=IOException.class) public void invalid()throws Exception{open("test","bad");}
 @Test(expected=IOException.class) public void rejectDTD()throws Exception{open("word/document.xml","<!DOCTYPE doc><doc/>");}
}