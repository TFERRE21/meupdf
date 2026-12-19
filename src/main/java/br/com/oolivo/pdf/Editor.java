package br.com.oolivo.pdf;
import android.app.*;
import android.widget.*;
import android.view.*;
import android.content.*;
import android.net.Uri;
import java.io.*;

final class Editor extends Dialog {
 final Main a;final boolean sheet;final EditText text;final String tag;
 Editor(Main owner,boolean table,String seed){
  super(owner,android.R.style.Theme_Material_Light_NoActionBar);a=owner;sheet=table;tag=sheet?"draft_sheet":"draft_doc";
  LinearLayout body=new LinearLayout(a);body.setOrientation(1);body.setBackgroundColor(a.navy);body.setFitsSystemWindows(true);
  LinearLayout bar=new LinearLayout(a);body.addView(bar,-1,a.dp(52));
  a.button(bar,"‹ Fechar",this::dismiss);
  a.button(bar,"Limpar",()->new AlertDialog.Builder(a).setMessage("Apagar este rascunho?").setPositiveButton("Apagar",(d,i)->textField().setText("")).setNegativeButton("Cancelar",null).show());
  Button save=a.button(bar,sheet?"Salvar XLSX":"Salvar DOCX",this::save);save.setBackgroundColor(0xff087565);
  TextView hint=a.label(body,sheet?"Cada linha é uma linha da tabela. Toque em Coluna para separar células.":"Texto simples • rascunho local neste aparelho",13,0xffdcf6f2,false);
  hint.setPadding(a.dp(16),a.dp(10),a.dp(16),a.dp(10));
  text=new EditText(a);text.setGravity(Gravity.TOP);text.setTextSize(sheet?16:18);text.setTextColor(a.navy);text.setBackgroundColor(-1);text.setPadding(a.dp(16),a.dp(16),a.dp(16),a.dp(16));text.setLineSpacing(0,1.28f);
  text.setHint(sheet?"Item    Quantidade    Valor":"Comece a escrever…");text.setText(seed==null?a.db.getString(tag,""):seed);
  if(sheet){text.setTypeface(android.graphics.Typeface.MONOSPACE);text.setHorizontallyScrolling(true);}
  body.addView(text,new LinearLayout.LayoutParams(-1,0,1));
  LinearLayout footer=new LinearLayout(a);body.addView(footer,-1,a.dp(50));
  if(sheet)a.button(footer,"+ Coluna",()->insert("\t"));else a.button(footer,"• Item",()->insert("\n• "));
  a.button(footer,"+ Linha",()->insert("\n"));a.button(footer,"Selecionar tudo",text::selectAll);
  setContentView(body);getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
  setOnDismissListener(d->{draft();a.editor=null;});
 }
 EditText textField(){return text;}
 void insert(String s){text.getText().insert(Math.max(0,text.getSelectionEnd()),s);text.requestFocus();}
 void draft(){if(text.length()<=300000)a.db.edit().putString(tag,text.getText().toString()).apply();}
 void save(){
  if(!a.plans.active){a.plans.show();return;}
  if(text.length()>300000||text.getText().toString().trim().isEmpty()){a.toast("Digite de 1 a 300 mil caracteres.");return;}
  draft();
  a.startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).setType(OfficeWriter.type(sheet)).addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE,sheet?"Planilha.xlsx":"Documento.docx"),52);
 }
 void write(Uri uri){
  String value=text.getText().toString();
  a.queue.execute(()->{
   try{
    ByteArrayOutputStream data=new ByteArrayOutputStream();OfficeWriter.write(data,sheet,value);
    try(OutputStream out=a.getContentResolver().openOutputStream(uri,"wt")){data.writeTo(out);}
    a.runOnUiThread(()->a.toast("Arquivo salvo."));
   }catch(Exception e){a.runOnUiThread(()->a.toast("Não foi possível salvar. Confira o tamanho e o destino."));}
  });
 }
}