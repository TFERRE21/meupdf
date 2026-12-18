package br.meupdf.leitor;
import android.app.*;
import android.os.*;
import android.graphics.*;
import android.graphics.pdf.*;
import android.content.*;
import android.net.Uri;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;

public class Main extends Activity {
 LinearLayout root,top,tools,nav;
 TextView counter;
 ListView pages;
 final java.util.concurrent.ExecutorService queue=java.util.concurrent.Executors.newSingleThreadExecutor();
 final android.util.LruCache<Integer,Bitmap> cache=new android.util.LruCache<>(3);
 int count,edited=-1;
 void checkUpdate(){
  toast("Verificando atualizações…");
  new Thread(()->{
   try{
    java.net.URLConnection c=new java.net.URL("https://raw.githubusercontent.com/TFERRE21/meupdf/main/version.json").openConnection();
    c.setConnectTimeout(8000);c.setReadTimeout(8000);c.setUseCaches(false);
    try(Scanner scanner=new Scanner(c.getInputStream(),"UTF-8")){
     org.json.JSONObject info=new org.json.JSONObject(scanner.useDelimiter("\\A").next());
     int code=info.getInt("code");
     String link=info.getString("url");
     if(code<=getPackageManager().getPackageInfo(getPackageName(),0).versionCode){
      runOnUiThread(()->toast("Você já usa a versão mais recente."));return;
     }
     if(!link.startsWith("https://github.com/TFERRE21/meupdf/releases/download/")&&!link.startsWith("https://chatgpt.com/library?file_id=libfile_"))throw new IOException();
     runOnUiThread(()->{if(!isFinishing()&&!isDestroyed())new AlertDialog.Builder(this).setTitle("Atualização disponível").setMessage("Salve suas anotações antes de atualizar. Abra o APK baixado e confirme Atualizar no Android.").setPositiveButton("Baixar",(d,w)->{
      try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(link)));}catch(Exception ex){toast("Abra um navegador para baixar o APK.");}
     }).setNegativeButton("Depois",null).show();});
    }
   }catch(Exception e){runOnUiThread(()->toast("Não foi possível verificar. Confira a conexão."));}
  }).start();
 }
 void refresh(){
  pages.setAdapter(new BaseAdapter(){
   public int getCount(){return Math.max(1,count);}
   public Object getItem(int p){return p;}
   public long getItemId(int p){return p;}
   public View getView(int p,View old,ViewGroup parent){
    Sheet v=old instanceof Sheet?(Sheet)old:new Sheet();
    if(v.number==p&&v.doc==pdf)return v;
    v.doc=pdf;v.number=p;v.page=cache.get(p);v.active=null;v.failed=false;
    if(v.page!=null)v.reset();
    else if(pdf!=null){
     PdfRenderer source=pdf;
     queue.execute(()->{
      if(v.number!=p||v.doc!=source||source!=pdf||isDestroyed())return;
      Bitmap result;
      try{result=render(source,p);}catch(Exception|OutOfMemoryError e){result=null;}
      Bitmap image=result;
      runOnUiThread(()->{
       if(pdf!=source||v.number!=p||v.doc!=source||isDestroyed())return;
       if(image!=null){cache.put(p,image);v.page=image;v.reset();v.requestLayout();}
       else{v.failed=true;v.invalidate();}
      });
     });
    }
    v.requestLayout();v.invalidate();return v;
   }
  });pages.setSelection(index);
 }
 volatile PdfRenderer pdf;

 int index,mode;
 boolean focus,busy,dirty;
 Map<Integer,List<Mark>> marks=new HashMap<>();
 int dp(int x){return Math.round(x*getResources().getDisplayMetrics().density);}
 LinearLayout bar(){
  LinearLayout l=new LinearLayout(this);l.setGravity(Gravity.CENTER);
  l.setBackgroundColor(0xff102438);root.addView(l,-1,dp(46));return l;
 }
 Button button(LinearLayout l,String s,Runnable action){
  Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setTextSize(13);
  b.setPadding(0,0,0,0);b.setTextColor(Color.WHITE);b.setBackgroundColor(0xff102438);
  b.setOnClickListener(v->{if(!busy)action.run();});
  l.addView(b,new LinearLayout.LayoutParams(0,-1,1));return b;
 }
 void toast(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
 public void onCreate(Bundle state){
  super.onCreate(state);
  root=new LinearLayout(this);root.setOrientation(1);root.setBackgroundColor(0xffeaf1f4);
  root.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i;});
  top=bar();
  button(top,"Abrir PDF",()->confirm(()->startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("application/pdf").addCategory(Intent.CATEGORY_OPENABLE),1))).setBackgroundColor(0xff00796b);
  button(top,"Leitura",()->{if(pdf!=null)focus(!focus);});
  button(top,"Editar",()->{if(pdf!=null){tools.setVisibility(tools.isShown()?8:0);select(0);}});
  button(top,"Salvar",()->{if(pdf!=null)startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/pdf").putExtra(Intent.EXTRA_TITLE,"MeuPDF-anotado.pdf"),2);});
  button(top,"Atualizar",this::checkUpdate);
  tools=bar();
  String[] names={"Mover","Grifar","Caneta","Texto"};
  for(int i=0;i<4;i++){int n=i;button(tools,names[i],()->select(n));}
  button(tools,"Desfazer",()->{List<Mark> a=marks.get(edited);if(a==null)return;if(!a.isEmpty()){a.remove(a.size()-1);dirty=true;pages.invalidateViews();}});
  tools.setVisibility(8);
  pages=new ListView(this);pages.setDivider(null);pages.setSelector(android.R.color.transparent);root.addView(pages,new LinearLayout.LayoutParams(-1,0,1));
  nav=bar();button(nav,"‹  Voltar",()->go(index-1));
  counter=button(nav,"Meu PDF",()->{
   if(pdf==null)return;
   EditText e=new EditText(this);e.setInputType(2);
   new AlertDialog.Builder(this).setTitle("Ir para página").setView(e).setPositiveButton("Ir",(d,w)->{try{go(Integer.parseInt(e.getText().toString())-1);}catch(Exception ex){toast("Página inválida");}}).show();
  });
  button(nav,"Avançar  ›",()->go(index+1));setContentView(root);
  pages.setOnScrollListener(new AbsListView.OnScrollListener(){
   public void onScrollStateChanged(AbsListView v,int state){}
   public void onScroll(AbsListView v,int first,int visible,int total){
    if(count==0||visible==0||busy)return;
    index=first;
    for(int j=0;j<v.getChildCount();j++)if(v.getChildAt(j).getTop()<=v.getHeight()/2)index=first+j;
    counter.setText((index+1)+" / "+count);
   }
  });refresh();
  if(Intent.ACTION_VIEW.equals(getIntent().getAction()))open(getIntent().getData());
 }
 void select(int n){mode=n;for(int i=0;i<4;i++)tools.getChildAt(i).setBackgroundColor(i==n?0xff00796b:0xff102438);}
 void focus(boolean on){focus=on;select(0);top.setVisibility(on?8:0);tools.setVisibility(8);refresh();if(on)toast("Toque no centro para sair da leitura");}
 void confirm(Runnable r){if(!dirty)r.run();else new AlertDialog.Builder(this).setMessage("Descartar alterações sem salvar?").setPositiveButton("Descartar",(d,w)->r.run()).setNegativeButton("Cancelar",null).show();}
 public void onBackPressed(){if(busy)return;if(focus)focus(false);else if(tools.isShown()){tools.setVisibility(8);select(0);}else confirm(this::finish);}
 protected void onActivityResult(int req,int result,Intent data){
  super.onActivityResult(req,result,data);if(result!=RESULT_OK||data==null||data.getData()==null)return;
  if(req==1)open(data.getData());else save(data.getData());
 }

 void work(Runnable task){busy=true;counter.setText("Aguarde…");queue.execute(()->{
  try{task.run();}catch(Exception|OutOfMemoryError ex){runOnUiThread(()->toast("Falha ao processar PDF. Confira o arquivo, a senha e o espaço livre."));}
  finally{runOnUiThread(()->{busy=false;counter.setText(pdf==null?"Meu PDF":(index+1)+" / "+count);});}
 });}
 protected void onDestroy(){super.onDestroy();queue.execute(()->{if(pdf!=null)pdf.close();});queue.shutdown();}
 void open(Uri u){work(()->{
  try{
   File f=File.createTempFile("pdf",".tmp",getCacheDir());
   PdfRenderer next;
   try{
    try(InputStream in=getContentResolver().openInputStream(u);OutputStream out=new FileOutputStream(f)){
     byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)out.write(b,0,n);
    }
    next=new PdfRenderer(ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_READ_ONLY));
   }finally{f.delete();}
   Bitmap first;
   try{first=render(next,0);}catch(RuntimeException e){next.close();throw e;}
   runOnUiThread(()->{if(isDestroyed()){next.close();return;}PdfRenderer previous=pdf;pdf=next;if(previous!=null)queue.execute(previous::close);count=next.getPageCount();index=0;edited=-1;marks.clear();dirty=false;cache.evictAll();cache.put(0,first);focus(false);});
  }catch(IOException e){throw new RuntimeException(e);}
 });}
 void go(int i){if(i>=0&&i<count){index=i;pages.setSelectionFromTop(i,0);}}
 Bitmap render(PdfRenderer doc,int i){
  try(PdfRenderer.Page p=doc.openPage(i)){
   float scale=Math.min(3f,2400f/Math.max(p.getWidth(),p.getHeight()));
   Bitmap b=Bitmap.createBitmap(Math.max(1,Math.round(scale*p.getWidth())),Math.max(1,Math.round(scale*p.getHeight())),Bitmap.Config.ARGB_8888);
   b.eraseColor(Color.WHITE);p.render(b,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);return b;
  }
 }
 void save(Uri u){work(()->{
  PdfDocument out=new PdfDocument(); try{
   for(int i=0;i<pdf.getPageCount();i++){
    int w,h;try(PdfRenderer.Page p=pdf.openPage(i)){w=p.getWidth();h=p.getHeight();}
    Bitmap b=render(pdf,i);
    PdfDocument.Page dst=out.startPage(new PdfDocument.PageInfo.Builder(w,h,i+1).create());
    Canvas c=dst.getCanvas();c.scale(w/(float)b.getWidth(),h/(float)b.getHeight());c.drawBitmap(b,0,0,null);
    if(marks.containsKey(i))for(Mark m:marks.get(i))m.draw(c);
    out.finishPage(dst);b.recycle();
   }
   try(OutputStream stream=getContentResolver().openOutputStream(u,"wt")){out.writeTo(stream);}
   runOnUiThread(()->{dirty=false;toast("Cópia salva");});
  }catch(IOException e){throw new RuntimeException(e);}finally{out.close();}
 });}
 static class Mark{
  Path path=new Path();Paint pen=new Paint(3);float x,y;String text;
  Mark(float a,float b,int type,float scale){
   x=a;y=b;path.moveTo(a,b);pen.setColor(type==1?0x77ffcf00:0xff1754bc);
   pen.setStyle(type==3?Paint.Style.FILL:Paint.Style.STROKE);pen.setStrokeCap(Paint.Cap.ROUND);
   pen.setStrokeWidth((type==1?19:3)/scale);pen.setTextSize(17/scale);
  }
  void draw(Canvas c){if(text!=null)c.drawText(text,x,y,pen);else c.drawPath(path,pen);}
 }
 class Sheet extends View{
  volatile int number=-1;
  volatile PdfRenderer doc;
  Bitmap page;
  boolean failed;
  List<Mark> list(){return marks.computeIfAbsent(number,k->new ArrayList<>());}
  protected void onMeasure(int ws,int hs){
   int width=MeasureSpec.getSize(ws);
   int height=doc==null?Math.max(dp(180),pages.getHeight()):page==null?(int)(width*1.414f):Math.round((width-dp(focus?4:10))*bounds.height()/bounds.width())+dp(6);
   setMeasuredDimension(width,Math.max(dp(48),height));
  }
  float zoom=1,s=1,tx,ty,dx,dy,lx,ly;boolean pinch;
  RectF bounds=new RectF();Mark active;ScaleGestureDetector detector;
  Sheet(){super(Main.this);detector=new ScaleGestureDetector(Main.this,new ScaleGestureDetector.SimpleOnScaleGestureListener(){
   public boolean onScale(ScaleGestureDetector d){
    float old=zoom;zoom=Math.max(1,Math.min(6,zoom*d.getScaleFactor()));
    dx=(dx+getWidth()/2f-d.getFocusX())*zoom/old-getWidth()/2f+d.getFocusX();
    dy=(dy+getHeight()/2f-d.getFocusY())*zoom/old-getHeight()/2f+d.getFocusY();
    invalidate();return true;
   }
  });}
  void reset(){
   zoom=1;dx=dy=0;active=null;
   int w=page.getWidth(),h=page.getHeight();bounds.set(0,0,w,h);
   if(focus){
    int a=w,b=h,r=0,t=0;int[] row=new int[w];
    for(int y=0;y<h;y+=2){page.getPixels(row,0,w,0,y,w,1);
     for(int x=0;x<w;x+=2)if((row[x]&0xffffff)<0xe00000||Color.green(row[x])<224||Color.blue(row[x])<224){
      a=Math.min(a,x);b=Math.min(b,y);r=Math.max(r,x);t=Math.max(t,y);
     }
    }
    if(r-a>w/5)bounds.set(Math.max(0,a-16),Math.max(0,b-16),Math.min(w,r+16),Math.min(h,t+16));
   }
   invalidate();
  }
  protected void onDraw(Canvas c){
   int w=getWidth(),h=getHeight();
   if(page==null&&doc!=null){Paint label=new Paint(1);label.setTextSize(dp(15));label.setTextAlign(Paint.Align.CENTER);c.drawText(failed?"Falha ao abrir página":"Carregando…",w/2,h/2,label);return;}
   if(page==null){Paint p=new Paint(1);p.setTextAlign(Paint.Align.CENTER);p.setColor(0xff102438);p.setTextSize(dp(34));p.setFakeBoldText(true);
    c.drawText("Meu PDF",w/2,h/2-dp(10),p);p.setFakeBoldText(false);p.setTextSize(dp(16));p.setColor(0xff00796b);
    c.drawText("Toque para abrir um documento",w/2,h/2+dp(28),p);return;}
   float fit=(w-dp(focus?4:10))/bounds.width();
   s=Math.max(.001f,zoom*fit);
   float mx=Math.max(0,(bounds.width()*s-w)/2),my=Math.max(0,(bounds.height()*s-h)/2);
   dx=Math.max(-mx,Math.min(mx,dx));dy=Math.max(-my,Math.min(my,dy));
   tx=w/2f-bounds.centerX()*s+dx;ty=h/2f-bounds.centerY()*s+dy;
   c.save();c.translate(tx,ty);c.scale(s,s);c.clipRect(0,0,page.getWidth(),page.getHeight());
   c.drawBitmap(page,0,0,new Paint(3));for(Mark m:marks.getOrDefault(number,Collections.<Mark>emptyList()))m.draw(c);if(active!=null)active.draw(c);c.restore();
  }
  float startX,startY;
  public boolean onTouchEvent(android.view.MotionEvent e){
   if(busy)return true;
   int action=e.getActionMasked();
   if(page==null){if(doc!=null)return true;if(action==1)top.getChildAt(0).performClick();return true;}
   if(mode!=0||zoom>1.001f||e.getPointerCount()>1)getParent().requestDisallowInterceptTouchEvent(true);
   detector.onTouchEvent(e);
   float x=e.getX(),y=e.getY(),a=(x-tx)/s,b=(y-ty)/s;
   if(e.getPointerCount()>1){pinch=true;active=null;return true;}
   if(action==0){
    pinch=false;lx=startX=x;ly=startY=y;
    if(mode>0&&a>=0&&b>=0&&a<page.getWidth()&&b<page.getHeight())active=new Mark(a,b,mode,s/getResources().getDisplayMetrics().density);
   }else if(action==3)active=null;
   else if(!pinch){
    if(action==2&&mode==0&&zoom>1.001f){dx+=x-lx;dy+=y-ly;lx=x;ly=y;}
    if(active!=null&&mode!=3)active.path.lineTo(a,b);
    if(action==1){
     Mark m=active;active=null;
     if(m!=null&&mode==3){
      EditText input=new EditText(Main.this);input.setSingleLine();
      new AlertDialog.Builder(Main.this).setTitle("Adicionar texto").setView(input).setPositiveButton("Inserir",(d,i)->{
       m.text=input.getText().toString();if(!m.text.trim().isEmpty()){edited=number;list().add(m);dirty=true;invalidate();}
      }).setNegativeButton("Cancelar",null).show();
     }else if(m!=null){edited=number;list().add(m);dirty=true;}
     else if(focus&&Math.hypot(x-startX,y-startY)<dp(8))focus(false);
    }
   }
   invalidate();return true;
  }
 }
}
