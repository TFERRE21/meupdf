package br.com.oolivo.pdf;
import android.app.*;
import android.content.*;
import android.widget.*;
import android.util.Base64;
import android.security.keystore.*;
import java.net.*;
import java.io.*;
import java.security.KeyStore;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import org.json.JSONObject;

final class Account {
 static final String ROOT="https://mcucgknrihzpivrzleld.supabase.co", KEY="sb_publishable_EPs9seTplv_3N3Ec6581Gw_LZVGUtGB", API="/functions/v1/oolivo-account", ALIAS="oolivo_session_v1";
 final Main a;final SharedPreferences prefs;
 boolean pending;
 Account(Main owner){a=owner;prefs=a.getSharedPreferences("identity",0);}
 String user(){return prefs.getString("user","");}
 SecretKey key()throws Exception{
  KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);
  if(ks.containsAlias(ALIAS))return (SecretKey)ks.getKey(ALIAS,null);
  KeyGenerator gen=KeyGenerator.getInstance("AES","AndroidKeyStore");
  gen.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
    .setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());
  return gen.generateKey();
 }
 boolean complimentary(){
  if(user().isEmpty()||prefs.getLong("expires",0)<=System.currentTimeMillis())return false;
  try{return read().optBoolean("complimentary",false);}catch(Exception e){return false;}
 }
 void save(String name,JSONObject r)throws Exception{
  JSONObject meta=r.getJSONObject("user").optJSONObject("app_metadata");
  JSONObject json=new JSONObject().put("complimentary",meta!=null&&meta.optBoolean("oolivo_premium",false)).put("token",r.getString("access_token")).put("renew",r.getString("refresh_token"));
  Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.ENCRYPT_MODE,key());
  String encrypted=Base64.encodeToString(c.doFinal(json.toString().getBytes("UTF-8")),2);
  if(!prefs.edit().putString("user",name).putString("data",encrypted).putString("iv",Base64.encodeToString(c.getIV(),2))
    .putLong("expires",System.currentTimeMillis()+r.getLong("expires_in")*1000).commit())throw new IOException();
 }
 JSONObject read()throws Exception{
  Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,Base64.decode(prefs.getString("iv",""),2)));
  return new JSONObject(new String(c.doFinal(Base64.decode(prefs.getString("data",""),2)),"UTF-8"));
 }
 static class ApiError extends Exception{int status;ApiError(int code){status=code;}}
 JSONObject post(String path,JSONObject data,String token)throws Exception{
  HttpURLConnection con=(HttpURLConnection)new URL(ROOT+path).openConnection();
  try{
   con.setInstanceFollowRedirects(false);con.setConnectTimeout(10000);con.setReadTimeout(15000);
   con.setRequestMethod("POST");con.setDoOutput(true);con.setRequestProperty("Content-Type","application/json");
   con.setRequestProperty("apikey",KEY);if(token!=null)con.setRequestProperty("Authorization","Bearer "+token);
   try(OutputStream out=con.getOutputStream()){out.write(data.toString().getBytes("UTF-8"));}
   int status=con.getResponseCode();if(status<200||status>=300)throw new ApiError(status);
   if(status==204)return new JSONObject();
   try(java.util.Scanner s=new java.util.Scanner(con.getInputStream(),"UTF-8").useDelimiter("\\A")){return s.hasNext()?new JSONObject(s.next()):new JSONObject();}
  }finally{con.disconnect();}
 }
 void refresh(){if(!pending&&!user().isEmpty()&&prefs.getLong("expires",0)<System.currentTimeMillis()+120000)run("refresh",user(),"");}
 void run(String op,String name,String pass){
  if(pending){a.toast("Aguarde a operação em andamento.");return;}pending=true;
  a.queue.execute(()->{
   String message="";boolean redraw=false;
   try{
    if(op.equals("logout")){
     try{post("/auth/v1/logout?scope=local",new JSONObject(),read().getString("token"));}finally{prefs.edit().clear().commit();redraw=true;}
     message="Você saiu da conta.";
    }else if(op.equals("delete")){
     post(API,new JSONObject().put("action","delete").put("password",pass),read().getString("token"));
     prefs.edit().clear().commit();redraw=true;message="Cadastro excluído.";
    }else if(op.equals("refresh")){
     JSONObject session=post("/auth/v1/token?grant_type=refresh_token",new JSONObject().put("refresh_token",read().getString("renew")),null);
     save(name,session);
    }else{
     if(op.equals("register"))post(API,new JSONObject().put("action","register").put("username",name).put("password",pass),null);
     save(name,post("/auth/v1/token?grant_type=password",new JSONObject().put("email",name+"@accounts.oolivo.invalid").put("password",pass),null));
     redraw=true;message="Conta conectada • "+name;
    }
   }catch(ApiError e){
    if(op.equals("refresh")&&(e.status==400||e.status==401)){prefs.edit().clear().commit();redraw=true;message="Sessão encerrada. Entre novamente.";}
    else message=e.status==409?"Cadastro indisponível. Tente outro usuário ou entre.":e.status==429?"Muitas tentativas. Aguarde e tente de novo.":"Confira usuário, senha e conexão.";
   }catch(Exception e){if(!op.equals("refresh"))message="Confira sua conexão e tente novamente.";}
   if(op.equals("logout")&&redraw)message="Você saiu neste aparelho.";
   final String note=message;final boolean update=redraw;
   a.runOnUiThread(()->{pending=false;if(a.isDestroyed())return;boolean changed=a.plans.syncPlan();if(!note.isEmpty())a.toast(note);if((update||changed)&&a.home.isShown())a.dashboard();});
  });
 }
 void show(){
  if(user().isEmpty())a.menu("Minha conta",new String[]{"Entrar","Criar conta"},i->form(i==0?"login":"register"));
  else a.menu("@"+user(),new String[]{"Meu plano","Sair da conta","Excluir conta"},i->{if(i==0)a.plans.show();else if(i==1)run("logout",user(),"");else form("delete");});
 }
 void form(String op){
  boolean del=op.equals("delete"),reg=op.equals("register");
  LinearLayout box=new LinearLayout(a);box.setOrientation(1);box.setPadding(a.dp(22),0,a.dp(22),0);
  EditText name=new EditText(a);name.setHint("Usuário");name.setSingleLine(true);if(!del)box.addView(name);
  EditText pass=new EditText(a);pass.setHint("Senha");pass.setInputType(129);box.addView(pass);
  EditText repeat=new EditText(a);repeat.setHint("Confirme a senha");repeat.setInputType(129);if(reg)box.addView(repeat);
  String title=del?"Excluir conta":reg?"Criar conta":"Entrar";
  ScrollView scroll=new ScrollView(a);scroll.addView(box);
  AlertDialog d=new AlertDialog.Builder(a).setTitle(title).setView(scroll)
   .setMessage(del?"Exclusão permanente do cadastro. Os documentos ficam neste aparelho. Cancele a assinatura separadamente no Google Play. Confirme sua senha.":(reg?"Use 4 a 30 letras sem acento, números ou _. Senha de 10 a 72 bytes. Guarde os dados, pois não há recuperação por e-mail.\n\n":"")+"A sessão fica salva. A biblioteca é local e compartilhada neste aparelho, inclusive após sair. O plano acompanha o Google Play.")
   .setNegativeButton("Cancelar",null).setPositiveButton(title,null).show();
  d.getButton(-1).setOnClickListener(v->{
   String u=del?user():name.getText().toString().trim().toLowerCase(java.util.Locale.ROOT),p=pass.getText().toString();
   if(!u.matches("[a-z0-9_]{4,30}")){name.setError("Use letras, números ou _");return;}
   if(p.length()<10||p.getBytes(java.nio.charset.StandardCharsets.UTF_8).length>72){pass.setError("Confira o tamanho da senha");return;}
   if(reg&&!repeat.getText().toString().equals(p)){repeat.setError("As senhas não coincidem");return;}
   d.dismiss();run(op,u,p);
  });
 }
}