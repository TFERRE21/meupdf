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
 static void pick(Main a,boolean word){
  String type="application/vnd.openxmlformats-officedocument."+(word?"wordprocessingml.document":"spreadsheetml.sheet");
  a.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(type),51);
 }
 static void read(Main a,Uri uri){
  if(!"content".equals(uri.getScheme()))return;
  a.busy=true;a.toast("Preparando visualização…");
  a.queue.execute(()->{
   try(java.io.InputStream in=a.getContentResolver().openInputStream(uri)){
    Office book=new Office(in);
    a.runOnUiThread(()->{if(!a.isDestroyed()&&!a.isFinishing())new Viewer(a,book).show();});
   }catch(Exception|OutOfMemoryError e){a.runOnUiThread(()->a.toast("Não foi possível ler. Use DOCX ou XLSX sem senha, até 12 MB descompactados."));}
   finally{a.runOnUiThread(()->a.busy=false);}
  });
 }
 Viewer(Main owner,Office data){
  super(owner,android.R.style.Theme_Material_Light_NoActionBar_Fullscreen);a=owner;book=data;
  LinearLayout layout=new LinearLayout(a);layout.setOrientation(1);layout.setBackgroundColor(a.navy);
  layout.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i;});
  top=new LinearLayout(a);layout.addView(top,-1,a.dp(52));
  a.button(top,"‹ Início",this::dismiss);
  a.button(top,"Tela cheia",()->{full=true;top.setVisibility(8);bottomBar(false);a.immersive(getWindow());a.toast("Use Voltar para exibir os controles.");});
  Button save=a.button(top,"PDF • Pro",this::print);save.setBackgroundColor(0xff087965);
  web=new WebView(a);WebSettings settings=web.getSettings();
  settings.setAllowFileAccess(false);settings.setAllowContentAccess(false);settings.setBlockNetworkLoads(true);
  settings.setBuiltInZoomControls(true);settings.setDisplayZoomControls(false);
  web.setWebViewClient(new WebViewClient(){public void onPageFinished(WebView v,String url){ready=true;}});
  layout.addView(web,new LinearLayout.LayoutParams(-1,0,1));
  bottom=new LinearLayout(a);layout.addView(bottom,-1,a.dp(48));
  if(data.pages.size()>1)a.button(bottom,"Planilhas",()->{String[] keys=book.pages.keySet().toArray(new String[0]);a.menu("Planilhas",keys,n->load(keys[n]));});
  a.button(bottom,"Reduzir",()->size(-10));a.button(bottom,"Ampliar",()->size(10));
  setContentView(layout);load(book.pages.keySet().iterator().next());
  setOnDismissListener(d->{layout.removeView(web);web.destroy();});
 }
 void bottomBar(boolean visible){bottom.setVisibility(visible?0:8);}
 void size(int change){WebSettings s=web.getSettings();s.setTextZoom(Math.max(60,Math.min(240,s.getTextZoom()+change)));}
 public void onBackPressed(){if(!full){dismiss();return;}full=false;top.setVisibility(0);bottomBar(true);getWindow().getDecorView().setSystemUiVisibility(0);if(android.os.Build.VERSION.SDK_INT>=30)getWindow().getInsetsController().show(WindowInsets.Type.systemBars());}
 void load(String name){
  current=name;ready=false;
  String html="<meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>body{margin:20px;color:#142f45;font:17px/1.65 sans-serif}header{color:#087565;font-weight:bold}p{white-space:pre-wrap;overflow-wrap:anywhere}table{border-collapse:collapse;font-size:14px}th,td{border:1px solid #cddbe2;padding:7px 12px;white-space:pre}th{background:#0b675d;color:white}thead th{position:sticky;top:0}tbody th{position:sticky;left:0}tr:nth-child(even){background:#eff7f6}@media print{body{margin:0}th,td{white-space:normal;overflow-wrap:anywhere;padding:3px}table{font-size:10px}header{display:none}tr{break-inside:avoid}}</style><header>"+Office.esc(name)+" · Leitura simplificada</header>"+book.pages.get(name);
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