package br.com.oolivo.pdf;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.net.Uri;
import android.print.*;
import android.view.*;
import android.widget.*;
import android.webkit.*;
import java.util.*;

final class Viewer extends Dialog {
 final Main a; final Office book;final WebView web;final LinearLayout top,bottom;boolean full,ready;
 String current;
 static void pick(Main a,int format){
  String type="application/vnd.openxmlformats-officedocument."+(format==1?"wordprocessingml.document":format==2?"spreadsheetml.sheet":"presentationml.presentation");
  a.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(type),51);
 }
 static void read(Main a,Uri uri){
  if(!"content".equals(uri.getScheme()))return;
  a.busy=true;a.toast("Preparando visualização…");
  a.queue.execute(()->{
   try(java.io.InputStream in=a.getContentResolver().openInputStream(uri)){
    Office book=new Office(in);
    a.runOnUiThread(()->{if(!a.isDestroyed()&&!a.isFinishing())new Viewer(a,book,uri).show();});
   }catch(Exception|OutOfMemoryError e){a.runOnUiThread(()->a.toast("Não foi possível ler. Use DOCX, XLSX ou PPTX sem senha, até 12 MB descompactados."));}
   finally{a.runOnUiThread(()->a.busy=false);}
  });
 }
 Viewer(Main owner,Office data,Uri uri){
  super(owner,android.R.style.Theme_Material_Light_NoActionBar_Fullscreen);a=owner;book=data;
  LinearLayout layout=new LinearLayout(a);layout.setOrientation(1);layout.setBackgroundColor(a.navy);
  layout.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i;});
  top=new LinearLayout(a);layout.addView(top,-1,a.dp(52));
  a.button(top,"‹ Início",this::dismiss);
  a.button(top,"Tela cheia",()->{full=true;top.setVisibility(8);bottomBar(false);a.immersive(getWindow());a.toast("Use Voltar para exibir os controles.");});
  Button save=a.button(top,"Opções",()->a.menu("Documento",new String[]{"Buscar no texto","Editar cópia simples • Premium","Abrir original em outro editor","Imprimir ou salvar PDF • Premium"},i->{
   if(i==0)web.showFindDialog(null,true);
   if(i==1){
    if(!a.plans.active){a.plans.show();return;}
    String html=book.pages.get(current).replaceAll("<thead>.*?</thead>","").replaceAll("<th>.*?</th>","")
      .replace("</td><td>","\t").replaceAll("</(p|tr|h2)>","\n").replaceAll("<[^>]+>","").replace("&lt;","<").replace("&gt;",">").replace("&amp;","&");
    new AlertDialog.Builder(a).setTitle("Editar cópia").setMessage("Substitui o rascunho local por texto ou valores da página aberta. A cópia não preserva fórmulas, imagens ou formatação. O original permanece intacto.").setPositiveButton("Continuar",(d,w)->a.edit(book.sheet,html)).setNegativeButton("Cancelar",null).show();
   }
   if(i==2)try{
    String type=a.getContentResolver().getType(uri);
    a.startActivity(Intent.createChooser(new Intent(Intent.ACTION_EDIT).setDataAndType(uri,type).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION),"Editar com"));
   }catch(Exception e){a.toast("Instale um editor compatível ou verifique a permissão de escrita.");}
   if(i==3)print();
  }));save.setBackgroundColor(0xff087965);
  web=new WebView(a);WebSettings settings=web.getSettings();
  settings.setAllowFileAccess(false);settings.setAllowContentAccess(false);settings.setBlockNetworkLoads(true);
  settings.setBuiltInZoomControls(true);settings.setDisplayZoomControls(false);
  web.setWebViewClient(new WebViewClient(){public void onPageFinished(WebView v,String url){ready=true;}});
  layout.addView(web,new LinearLayout.LayoutParams(-1,0,1));
  bottom=new LinearLayout(a);layout.addView(bottom,-1,a.dp(48));
  if(data.pages.size()>1)a.button(bottom,book.slides?"Slides":"Planilhas",()->{String[] keys=book.pages.keySet().toArray(new String[0]);a.menu(book.slides?"Slides":"Planilhas",keys,n->load(keys[n]));});
  a.button(bottom,"Reduzir",()->size(-10));a.button(bottom,"Ampliar",()->size(10));
  if(data.slides){
   LinearLayout nav=new LinearLayout(a);layout.addView(nav,2,new LinearLayout.LayoutParams(-1,a.dp(48)));
   a.button(nav,"‹ Anterior",()->turn(-1));a.button(nav,"Próximo ›",()->turn(1));slideBar=nav;
  }
  setContentView(layout);load(book.pages.keySet().iterator().next());
  setOnDismissListener(d->{layout.removeView(web);web.destroy();});
 }
 LinearLayout slideBar; void turn(int by){ArrayList<String> list=new ArrayList<>(book.pages.keySet());int n=list.indexOf(current)+by;if(n>=0&&n<list.size())load(list.get(n));}
 void bottomBar(boolean visible){if(slideBar!=null)slideBar.setVisibility(visible?0:8);bottom.setVisibility(visible?0:8);}
 void size(int change){WebSettings s=web.getSettings();s.setTextZoom(Math.max(60,Math.min(240,s.getTextZoom()+change)));}
 public void onBackPressed(){if(!full){dismiss();return;}full=false;top.setVisibility(0);bottomBar(true);getWindow().getDecorView().setSystemUiVisibility(0);if(android.os.Build.VERSION.SDK_INT>=30)getWindow().getInsetsController().show(WindowInsets.Type.systemBars());}
 void load(String name){
  current=name;ready=false;
  String html="<meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>body{margin:14px;color:#142f45;font:17px/1.65 sans-serif}header{color:#087565;font-weight:bold}p{white-space:pre-wrap;overflow-wrap:anywhere}table{border-collapse:collapse;font-size:14px}td{max-width:75vw;overflow-wrap:anywhere}th,td{border:1px solid #cddbe2;padding:7px 12px;white-space:pre-wrap}th{background:#0b675d;color:white}thead th{position:sticky;top:0}tbody th{position:sticky;left:0}tr:nth-child(even){background:#eff7f6}@media print{body{margin:0}th,td{white-space:normal;overflow-wrap:anywhere;padding:3px}table{font-size:10px}header{display:none}tr{break-inside:avoid}}</style><header>"+Office.esc(name)+" · Leitura simplificada</header>"+book.pages.get(name);
  web.loadDataWithBaseURL(null,html,"text/html","UTF-8",null);
 }
 void print(){
  if(!a.plans.active){a.plans.show();return;}
  if(!ready){a.toast("Aguarde o documento carregar.");return;}
  PrintManager manager=(PrintManager)a.getSystemService(Context.PRINT_SERVICE);
  if(manager==null){a.toast("Impressão indisponível.");return;}
  a.toast("Selecione Salvar como PDF. Confira as margens na prévia.");
  manager.print(current,web.createPrintDocumentAdapter(current),new PrintAttributes.Builder().setMediaSize(book.pages.get(current).contains("<table>")?PrintAttributes.MediaSize.ISO_A4.asLandscape():PrintAttributes.MediaSize.ISO_A4).build());
 }
}