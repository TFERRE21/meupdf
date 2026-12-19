package br.com.oolivo.pdf;
import java.util.*;
import java.util.zip.*;
import java.io.*;
import javax.xml.parsers.SAXParserFactory;
import org.xml.sax.*;
import org.xml.sax.helpers.DefaultHandler;
import java.nio.charset.StandardCharsets;

final class Office {
 static final int LIMIT=12000000;
 boolean slides,sheet;
 final Map<String,byte[]> parts=new HashMap<>();
 final LinkedHashMap<String,String> pages=new LinkedHashMap<>();
 final ArrayList<String> strings=new ArrayList<>(), names=new ArrayList<>();
 final Map<String,String> links=new HashMap<>();
 int budget=3000000;
 static String esc(String s){return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;");}
 static String col(int n){String s="";while(n>0){n--;s=(char)('A'+n%26)+s;n/=26;}return s;}
 static void check(boolean b)throws IOException{if(!b)throw new IOException("Formato inválido ou limite excedido");}
 Office(InputStream src)throws Exception{
  int total=0,entries=0;
  try(ZipInputStream zip=new ZipInputStream(new BufferedInputStream(src))){
   ZipEntry e;byte[] buf=new byte[8192];
   while((e=zip.getNextEntry())!=null){
    check(++entries<=1500);
    String path=e.getName();
    boolean keep=path.matches("word/document.xml|ppt/(presentation.xml|_rels/presentation.xml.rels|slides/slide[0-9]+.xml)|xl/(sharedStrings.xml|workbook.xml|_rels/workbook.xml.rels|worksheets/sheet[0-9]+.xml)");
    ByteArrayOutputStream bytes=new ByteArrayOutputStream();
    int n;while((n=zip.read(buf))!=-1){total+=n;check(total<=LIMIT);if(keep)bytes.write(buf,0,n);}
    if(keep)parts.put(path,bytes.toByteArray());
   }
  }
  if(parts.containsKey("word/document.xml"))pages.put("Word",parse("word/document.xml",1));
  else if(parts.containsKey("ppt/presentation.xml")){
   slides=true;parse("ppt/presentation.xml",6);parse("ppt/_rels/presentation.xml.rels",3);
   for(String id:names){
    String target=links.get(id);if(target==null)continue;
    String slide=target.startsWith("/")?target.substring(1):"ppt/"+target;
    if(parts.containsKey(slide))pages.put("Slide "+(pages.size()+1),parse(slide,1));
   }
  }else{
   sheet=true;parse("xl/workbook.xml",2);parse("xl/_rels/workbook.xml.rels",3);
   if(parts.containsKey("xl/sharedStrings.xml"))parse("xl/sharedStrings.xml",4);
   for(String pair:names){
    String[] split=pair.split("\n",2);
    String dest=links.get(split[0]);if(dest==null)continue;
    String path=dest.startsWith("/")?dest.substring(1):"xl/"+dest;
    if(parts.containsKey(path))pages.put(split[1],parse(path,5));
   }
  }
  parts.clear();strings.clear();check(!pages.isEmpty());
 }
 String parse(String path,int mode)throws Exception{
  byte[] data=parts.get(path);check(data!=null);
  String xml=new String(data,StandardCharsets.UTF_8);
  check(!xml.contains("<!DOCTYPE")&&!xml.contains("<!ENTITY")&&!xml.contains("\u0000"));
  StringBuilder out=new StringBuilder();
  SAXParserFactory f=SAXParserFactory.newInstance();f.setNamespaceAware(true);
  f.newSAXParser().parse(new InputSource(new StringReader(xml)),new DefaultHandler(){
   int depth,last,rows,max; String kind="",style="";boolean capture; StringBuilder value=new StringBuilder();
   String attr(Attributes a,String key){for(int i=0;i<a.getLength();i++)if(key.equals(a.getLocalName(i)))return a.getValue(i);return "";}
   public void startElement(String uri,String tag,String q,Attributes a)throws SAXException{
    if(++depth>100||out.length()>budget)throw new SAXException();
    if(mode==6&&tag.equals("sldId")){
     for(int i=0;i<a.getLength();i++)if(a.getLocalName(i).equals("id")&&a.getURI(i).endsWith("/relationships"))names.add(a.getValue(i));
     if(names.size()>300)throw new SAXException();
    }else if(mode==1){
     if(tag.equals("p")){style="p";value.setLength(0);}
     if(tag.equals("pStyle")&&attr(a,"val").toLowerCase(Locale.ROOT).startsWith("heading"))style="h2";
     if(tag.equals("t"))capture=true;
     if(tag.equals("br"))value.append("\n");if(tag.equals("tab"))value.append("    ");
    }else if(mode==2&&tag.equals("sheet")&&!attr(a,"state").endsWith("idden")){
     names.add(attr(a,"id")+"\n"+attr(a,"name"));if(names.size()>40)throw new SAXException();
    }else if(mode==3&&tag.equals("Relationship"))links.put(attr(a,"Id"),attr(a,"Target"));
    else if(mode==4){if(tag.equals("si"))value.setLength(0);if(tag.equals("t"))capture=true;}
    else if(mode==5){
     if(tag.equals("row")){last=0;rows++;out.append("<tr><th>").append(esc(attr(a,"r"))).append("</th>");}
     if(tag.equals("c")){
      kind=attr(a,"t");value.setLength(0);int pos=0;
      for(char c:attr(a,"r").toCharArray()){if(c<'A'||c>'Z')break;pos=26*pos+c-64;if(pos>256)throw new SAXException();}
      while(last+1<pos){out.append("<td></td>");last++;}
      max=Math.max(max,++last);if(last>256||rows>12000)throw new SAXException();
     }
     if(tag.equals("v")||tag.equals("t"))capture=true;
    }
   }
   public void characters(char[] c,int off,int len)throws SAXException{if(capture){value.append(c,off,len);if(value.length()>500000)throw new SAXException();}}
   public void endElement(String u,String tag,String q)throws SAXException{
    depth--;if(tag.equals("t")||tag.equals("v"))capture=false;
    if(mode==1&&tag.equals("p"))out.append("<"+style+">").append(esc(value.toString())).append("</"+style+">");
    if(mode==4&&tag.equals("si")){if(strings.size()>100000)throw new SAXException();strings.add(value.toString());}
    if(mode==5){
     if(tag.equals("c")){
      String s=value.toString();
      if(kind.equals("s")&&!s.isEmpty())s=strings.get(Integer.parseInt(s));
      if(kind.equals("b"))s=s.equals("1")?"Sim":"Não";
      out.append("<td>").append(esc(s)).append("</td>");
     }
     if(tag.equals("row"))out.append("</tr>");
     if(tag.equals("sheetData")){
      StringBuilder h=new StringBuilder("<table><thead><tr><th></th>");
      for(int i=1;i<=max;i++)h.append("<th>").append(col(i)).append("</th>");
      out.insert(0,h.append("</tr></thead><tbody>"));out.append("</tbody></table>");
     }
    }
    if(out.length()>budget)throw new SAXException();
   }
  });
  budget-=out.length();return out.toString();
 }
}
