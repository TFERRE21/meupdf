package br.com.oolivo.pdf;
import android.app.Activity;
import android.os.Bundle;
import android.content.Intent;
import android.net.Uri;
import android.widget.*;
import android.view.*;
public final class Entry extends Activity {
 int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
 protected void onCreate(Bundle b){
  super.onCreate(b);
  android.content.SharedPreferences audience=getSharedPreferences("audience",0);
  if(audience.contains("adult")){launch(audience.getBoolean("adult",false));return;}
  ScrollView sc=new ScrollView(this);sc.setBackgroundColor(0xff10273f);sc.setFillViewport(true);sc.setFitsSystemWindows(true);
  LinearLayout box=new LinearLayout(this);box.setOrientation(1);box.setGravity(Gravity.CENTER);box.setPadding(dp(26),dp(46),dp(26),dp(40));sc.addView(box,-1,-2);
  ImageView icon=new ImageView(this);icon.setImageResource(getApplicationInfo().icon);box.addView(icon,dp(76),dp(76));
  heading(box,"Oolivo PDF",26);heading(box,"Qual é a sua faixa de idade?",20);
  heading(box,"A escolha fica apenas neste aparelho. Você pode alterá-la na biblioteca.",15);
  for(String s:new String[]{"Até 8 anos","9 a 12 anos","13 a 17 anos","18 anos ou mais","Prefiro não informar"}){
   Button option=new Button(this);option.setText(s);option.setAllCaps(false);option.setTextColor(0xff11293e);option.setTextSize(16);
   android.graphics.drawable.GradientDrawable bg=new android.graphics.drawable.GradientDrawable();bg.setColor(0xffe4faf6);bg.setCornerRadius(dp(14));option.setBackground(bg);
   LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,dp(52));lp.topMargin=dp(10);box.addView(option,lp);
   option.setOnClickListener(v->{boolean adult="18 anos ou mais".equals(s);audience.edit().putBoolean("adult",adult).apply();launch(adult);});
  }
  setContentView(sc);
 }
 void heading(LinearLayout box,String s,int size){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(-1);t.setGravity(Gravity.CENTER);t.setPadding(0,dp(6),0,dp(6));box.addView(t,-1,-2);}
 void launch(boolean adult){
  Intent source=getIntent(),next=new Intent(this,Main.class).putExtra("adult",adult);
  Uri uri=null;
  if(Intent.ACTION_VIEW.equals(source.getAction()))uri=source.getData();
  if(Intent.ACTION_SEND.equals(source.getAction())){Object u=source.getParcelableExtra(Intent.EXTRA_STREAM);if(u instanceof Uri)uri=(Uri)u;}
  if(uri!=null&&"content".equals(uri.getScheme())&&checkUriPermission(uri,android.os.Process.myPid(),android.os.Process.myUid(),Intent.FLAG_GRANT_READ_URI_PERMISSION)==0)
    next.setAction(Intent.ACTION_VIEW).setDataAndType(uri,"application/pdf").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
  startActivity(next);finish();
 }
}
