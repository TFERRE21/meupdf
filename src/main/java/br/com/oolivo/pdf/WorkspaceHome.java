package br.com.oolivo.pdf;

import android.content.Intent;
import android.graphics.Color;
import android.text.Editable;
import android.text.TextWatcher;
import android.text.TextUtils;
import android.view.*;
import android.view.inputmethod.InputMethodManager;
import android.widget.*;
import java.io.File;
import java.util.*;
import static br.com.oolivo.pdf.OolivoUi.*;

/** Native application workspace, with a fixed bottom navigation and a scrolling content area. */
final class WorkspaceHome {
    final Main a;
    final int bg,card,fg,muted,outline,accent;
    final LinearLayout root,body;
    final ScrollView scroll;
    LinearLayout results,primaryContent;
    int limit=40;
    boolean favorites;
    int order;
    WorkspaceHome(Main a){
        this.a=a;boolean dark=a.tone==2;
        bg=dark?0xff101e2c:a.tone==1?0xfff5efdf:BG;
        card=dark?0xff1c3042:a.tone==1?0xfffffaf0:PAPER;
        fg=dark?0xfff1f6fa:NAVY;
        muted=dark?0xffadc0cf:MUTED;
        outline=dark?0xff365063:a.tone==1?0xffe0d5bc:LINE;
        accent=dark?0xff7de6cb:TEAL;
        root=vertical(a);root.setBackgroundColor(bg);root.setClickable(true);
        root.setFocusableInTouchMode(true);
        header();
        scroll=new ScrollView(a);scroll.setFillViewport(false);scroll.setClipToPadding(false);scroll.setVerticalScrollBarEnabled(false);
        root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        body=vertical(a);body.setPadding(dp(a,14),dp(a,12),dp(a,14),dp(a,16));scroll.addView(body,new ScrollView.LayoutParams(-1,-2));
        if(a.homeTab==0)start();
        else if(a.homeTab==1)files();
        else if(a.homeTab==2)tools();
        else account();
        bottom();
    }
    void header(){
        LinearLayout bar=horizontal(a);bar.setPadding(dp(a,16),0,dp(a,10),0);bar.setBackgroundColor(NAVY);
        root.addView(bar,-1,dp(a,62));
        Glyph logo=new Glyph(a,"pdf",Color.WHITE);bar.addView(logo,dp(a,35),dp(a,37));
        TextView name=text(a,"Oolivo PDF",24,Color.WHITE,true);name.setSingleLine(true);name.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout.LayoutParams nl=new LinearLayout.LayoutParams(0,-1,1);nl.leftMargin=dp(a,12);bar.addView(name,nl);
        Glyph profile=iconOnly(a,"account","Conta e preferências",Color.WHITE,()->a.switchHome(3));
        surface(profile,0xff294758,0,24,true);bar.addView(profile,dp(a,46),dp(a,46));
    }
    void bottom(){
        LinearLayout rail=horizontal(a);rail.setBackgroundColor(card);rail.setPadding(dp(a,4),dp(a,3),dp(a,4),dp(a,4));
        View rule=new View(a);rule.setBackgroundColor(outline);root.addView(rule,-1,dp(a,1));
        root.addView(rail,-1,dp(a,66));
        String[] names={"Início","Arquivos","Ferramentas","Conta"},icons={"home","folder","tools","account"};
        for(int i=0;i<4;i++){
            final int n=i;boolean selected=a.homeTab==i;
            LinearLayout btn=iconButton(a,icons[i],names[i],selected?accent:muted,selected?(a.tone==2?0xff243f46:0xffe4f5f0):card,0,true,()->a.switchHome(n));
            btn.setSelected(selected);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-1,1);lp.setMargins(dp(a,2),0,dp(a,2),0);rail.addView(btn,lp);
        }
    }
    void space(LinearLayout parent,int dp){View v=new View(a);parent.addView(v,1,OolivoUi.dp(a,dp));}
    void heading(LinearLayout parent,String title){
        TextView h=text(a,title,20,fg,true);parent.addView(h,-1,-2);
        h.setPadding(0,dp(a,6),0,dp(a,9));
        if(android.os.Build.VERSION.SDK_INT>=28)h.setAccessibilityHeading(true);
    }
    void info(LinearLayout parent,String t){
        TextView v=text(a,t,14,muted,false);v.setPadding(dp(a,5),dp(a,6),dp(a,5),dp(a,9));parent.addView(v,-1,-2);
    }
    void search(){
        LinearLayout row=horizontal(a);row.setPadding(dp(a,12),0,dp(a,7),0);surface(row,bg,outline,14,false);body.addView(row,-1,dp(a,48));
        Glyph magnifier=new Glyph(a,"search",muted);row.addView(magnifier,dp(a,22),dp(a,22));
        EditText e=new EditText(a);e.setSingleLine(true);e.setTextColor(fg);e.setHintTextColor(muted);e.setTextSize(15);
        e.setHint("Buscar documentos");e.setInputType(android.text.InputType.TYPE_CLASS_TEXT);e.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH);e.setBackgroundColor(Color.TRANSPARENT);e.setPadding(dp(a,9),0,dp(a,2),0);
        e.setText(a.homeQuery);row.addView(e,new LinearLayout.LayoutParams(0,-1,1));
        TextView clear=text(a,"×",23,muted,true);clear.setGravity(Gravity.CENTER);clear.setContentDescription("Limpar busca");row.addView(clear,dp(a,40),-1);
        clear.setVisibility(a.homeQuery.isEmpty()?View.GONE:View.VISIBLE);clear.setOnClickListener(v->e.setText(""));
        e.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){a.homeQuery=s.toString();clear.setVisibility(s.length()==0?View.GONE:View.VISIBLE);limit=40;refreshResults();}
            public void afterTextChanged(Editable e){}
        });
        e.setOnEditorActionListener((v,id,event)->{
            ((InputMethodManager)a.getSystemService(android.content.Context.INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(e.getWindowToken(),0);
            e.clearFocus();return true;
        });
    }
    void addOpen(){
        LinearLayout btn=horizontal(a);btn.setGravity(Gravity.CENTER);surface(btn,GREEN,0,14,true);
        Glyph g=new Glyph(a,"open",Color.WHITE);btn.addView(g,dp(a,26),dp(a,26));
        TextView t=text(a,"Abrir PDF",19,Color.WHITE,true);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-2,-2);p.leftMargin=dp(a,10);btn.addView(t,p);
        OolivoUi.action(btn,"Abrir PDF",a::pickPdf);space(body,10);body.addView(btn,-1,dp(a,58));
    }
    void start(){
        search();addOpen();
        primaryContent=vertical(a);body.addView(primaryContent,-1,-2);
        String last=a.db.getString("last","");
        if(!last.isEmpty()&&a.db.contains("name:"+last))continueCard(last);
        space(primaryContent,12);heading(primaryContent,"Ferramentas");toolGrid(primaryContent);
        space(body,12);results=vertical(a);body.addView(results,-1,-2);refreshResults();
        // Advertisements remain optional, confined to the library after its content.
        if(a.adult)a.plans.attach(body);
    }
    void continueCard(String id){
        space(primaryContent,12);
        LinearLayout block=vertical(a);block.setPadding(dp(a,12),dp(a,9),dp(a,12),dp(a,11));surface(block,card,outline,14,true);primaryContent.addView(block,-1,-2);
        TextView heading=text(a,"Continuar lendo",18,fg,true);block.addView(heading,-1,-2);
        LinearLayout row=horizontal(a);row.setPadding(0,dp(a,9),0,0);block.addView(row,-1,-2);
        Glyph thumbnail=new Glyph(a,"pdf",0xffe83243);row.addView(thumbnail,dp(a,42),dp(a,50));
        LinearLayout meta=vertical(a);LinearLayout.LayoutParams m=new LinearLayout.LayoutParams(0,-2,1);m.leftMargin=dp(a,10);row.addView(meta,m);
        TextView title=text(a,a.db.getString("name:"+id,"PDF"),15,fg,true);title.setSingleLine(true);title.setEllipsize(TextUtils.TruncateAt.MIDDLE);meta.addView(title,-1,-2);
        int total=Math.max(1,a.db.getInt(id+"total",1)),pos=Math.max(1,Math.min(total,a.db.getInt(id+"pos",0)+1)),pct=pos*100/total;
        LinearLayout r=horizontal(a);r.setPadding(0,dp(a,5),0,dp(a,3));meta.addView(r,-1,-2);
        LinearLayout meter=vertical(a);r.addView(meter,new LinearLayout.LayoutParams(0,dp(a,9),1));a.meter(meter,pct,8,GREEN);
        TextView percent=text(a,pct+"%",12,fg,true);percent.setPadding(dp(a,8),0,0,0);r.addView(percent,-2,-2);
        meta.addView(text(a,"Página "+pos+" de "+total,13,muted,false),-1,-2);
        Glyph arrow=new Glyph(a,"chevron",muted);row.addView(arrow,dp(a,22),dp(a,22));
        OolivoUi.action(block,"Continuar lendo "+a.db.getString("name:"+id,"PDF"),()->a.resumeDoc(id));
    }
    void toolGrid(LinearLayout parent){
        String[] names={"Juntar PDFs","Extrair páginas","Imagem para PDF","Outros formatos"};
        String[] icons={"merge","extract","image","swap"};
        for(int r=0;r<2;r++){
            LinearLayout line=horizontal(a);parent.addView(line,-1,-2);if(r!=0)line.setPadding(0,dp(a,8),0,0);
            for(int k=0;k<2;k++){
                int j=r*2+k;LinearLayout tile=horizontal(a);tile.setPadding(dp(a,10),dp(a,8),dp(a,8),dp(a,8));tile.setMinimumHeight(dp(a,62));
                surface(tile,card,outline,12,true);Glyph g=new Glyph(a,icons[j],accent);lineIcon(tile,g);
                TextView t=text(a,names[j],13,fg,true);t.setMaxLines(2);
                LinearLayout.LayoutParams textLp=new LinearLayout.LayoutParams(0,-2,1);textLp.leftMargin=dp(a,8);tile.addView(t,textLp);
                LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1);if(k>0)lp.leftMargin=dp(a,8);line.addView(tile,lp);
                OolivoUi.action(tile,names[j],()->{if(a.busy)return;if(j==1)a.chooseDocumentForTool(1);else if(j==3)a.otherFormats();else a.pdfTools.choose(j);});
            }
        }
    }
    void lineIcon(LinearLayout l,Glyph g){l.addView(g,dp(a,26),dp(a,26));}
    void files(){
        search();space(body,10);
        LinearLayout filters=horizontal(a);body.addView(filters,-1,dp(a,46));
        for(int n=0;n<2;n++){
            final boolean fav=n==1;TextView t=text(a,fav?"Favoritos":"Todos",14,fg,true);t.setGravity(Gravity.CENTER);
            surface(t,card,outline,12,true);filters.addView(t,new LinearLayout.LayoutParams(0,-1,1));if(n==0)((LinearLayout.LayoutParams)t.getLayoutParams()).rightMargin=dp(a,6);
            t.setOnClickListener(v->{favorites=fav;limit=40;for(int j=0;j<2;j++){View x=filters.getChildAt(j);surface(x,(j==1)==fav?(a.tone==2?0xff28473f:0xffd9f4e9):card,outline,12,true);x.setSelected((j==1)==fav);}refreshResults();});
            if(!fav){surface(t,a.tone==2?0xff28473f:0xffd9f4e9,outline,12,true);t.setSelected(true);}
        }
        TextView sort=text(a,"Ordenar ▾",13,accent,true);sort.setGravity(Gravity.CENTER);filters.addView(sort,new LinearLayout.LayoutParams(0,-1,1));
        sort.setOnClickListener(v->a.menu("Ordenar documentos",new String[]{"Últimos abertos","Nome (A–Z)","Pasta","Progresso"},n->{order=n;refreshResults();}));
        addOpen();space(body,12);results=vertical(a);body.addView(results,-1,-2);refreshResults();
    }
    void refreshResults(){
        if(results==null)return;
        String term=PdfSelection.fold(a.homeQuery.trim());boolean searching=!term.isEmpty();
        if(primaryContent!=null)primaryContent.setVisibility(searching?View.GONE:View.VISIBLE);
        results.removeAllViews();heading(results,searching?"Resultados":a.homeTab==0?"Recentes":favorites?"Favoritos":"Todos os arquivos");
        ArrayList<String> ids=new ArrayList<>();
        for(String k:a.db.getAll().keySet())if(k.startsWith("name:")){
            String id=k.substring(5);if(!id.matches("[0-9a-f]{1,64}"))continue;
            if(favorites&&!a.db.getBoolean(id+"star",false))continue;
            if(searching&&!PdfSelection.fold(a.db.getString(k,"")+" "+a.db.getString(id+"folder","Geral")).contains(term))continue;
            ids.add(id);
        }
        Comparator<String> byName=Comparator.comparing(id->PdfSelection.fold(a.db.getString("name:"+id,"")));
        if(order==1)ids.sort(byName);
        else if(order==2)ids.sort(Comparator.comparing((String id)->PdfSelection.fold(a.db.getString(id+"folder","Geral"))).thenComparing(byName));
        else if(order==3)ids.sort(Comparator.comparingInt((String id)->-(int)(100L*(a.db.getInt(id+"pos",0)+1)/Math.max(1,a.db.getInt(id+"total",1)))));
        else ids.sort((x,y)->Long.compare(a.db.getLong(y+"time",0),a.db.getLong(x+"time",0)));
        if(ids.isEmpty()){info(results,searching?"Nenhum documento encontrado.":favorites?"Nenhum favorito adicionado.":"Abra um PDF para começar sua biblioteca.");return;}
        int max=Math.min(ids.size(),a.homeTab==0&&!searching?4:limit);
        LinearLayout group=vertical(a);surface(group,card,outline,12,false);group.setClipToOutline(true);results.addView(group,-1,-2);
        for(int n=0;n<max;n++){if(n>0){View rule=new View(a);rule.setBackgroundColor(outline);group.addView(rule,-1,dp(a,1));}fileRow(group,ids.get(n));}
        if(ids.size()>max){
            TextView show=text(a,a.homeTab==0&&!searching?"Ver todos os arquivos  ›":"Mostrar mais arquivos  ›",14,accent,true);
            show.setGravity(Gravity.CENTER);results.addView(show,-1,dp(a,48));
            show.setOnClickListener(v->{if(a.homeTab==0&&!searching)a.switchHome(1);else{limit+=40;refreshResults();}});
        }
    }
    void fileRow(LinearLayout parent,String id){
        LinearLayout row=horizontal(a);row.setMinimumHeight(dp(a,64));row.setPadding(dp(a,10),dp(a,8),dp(a,2),dp(a,8));parent.addView(row,-1,-2);
        Glyph icon=new Glyph(a,"pdf",0xffe83243);row.addView(icon,dp(a,32),dp(a,38));
        LinearLayout meta=vertical(a);LinearLayout.LayoutParams ml=new LinearLayout.LayoutParams(0,-2,1);ml.leftMargin=dp(a,9);row.addView(meta,ml);
        LinearLayout fileLine=horizontal(a);meta.addView(fileLine,-1,-2);
        TextView name=text(a,a.db.getString("name:"+id,"PDF"),15,fg,true);name.setSingleLine(true);name.setEllipsize(TextUtils.TruncateAt.MIDDLE);fileLine.addView(name,new LinearLayout.LayoutParams(0,-2,1));
        if(a.db.getBoolean(id+"protected",false)){
            Glyph locked=new Glyph(a,"lock",muted);locked.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);locked.setContentDescription("PDF protegido por senha");fileLine.addView(locked,dp(a,18),dp(a,18));
        }
        if(a.db.getBoolean(id+"star",false)){Glyph star=new Glyph(a,"star",accent);fileLine.addView(star,dp(a,17),dp(a,17));}
        File f=new File(a.getFilesDir(),id+".pdf");String size=android.text.format.Formatter.formatFileSize(a,f.length());
        long t=a.db.getLong(id+"time",0);String when=t>0?android.text.format.DateUtils.getRelativeTimeSpanString(t,System.currentTimeMillis(),android.text.format.DateUtils.MINUTE_IN_MILLIS).toString():"";
        TextView desc=text(a,size+(when.isEmpty()?"":"  •  "+when),12,muted,false);desc.setSingleLine(true);meta.addView(desc,-1,-2);
        Glyph more=iconOnly(a,"more","Opções de "+a.db.getString("name:"+id,"PDF"),muted,()->a.manage(id));row.addView(more,dp(a,44),dp(a,46));
        OolivoUi.action(row,"Abrir "+a.db.getString("name:"+id,"PDF"),()->a.resumeDoc(id));row.setOnLongClickListener(v->{a.manage(id);return true;});
    }
    void tools(){
        heading(body,"Ferramentas PDF");toolGrid(body);space(body,16);
        item(body,"download","Exportar PDF original","Preserva o arquivo original",()->a.chooseDocumentForTool(3));
        item(body,"text","Criar documento","Documento de texto",()->a.edit(false,null));
        item(body,"folder","Criar planilha","Planilha de valores",()->a.edit(true,null));
    }
    void item(LinearLayout parent,String icon,String title,String detail,Runnable task){
        LinearLayout row=horizontal(a);row.setPadding(dp(a,12),dp(a,11),dp(a,10),dp(a,11));row.setMinimumHeight(dp(a,66));surface(row,card,outline,12,true);
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.bottomMargin=dp(a,8);parent.addView(row,p);
        lineIcon(row,new Glyph(a,icon,accent));LinearLayout meta=vertical(a);LinearLayout.LayoutParams m=new LinearLayout.LayoutParams(0,-2,1);m.leftMargin=dp(a,11);row.addView(meta,m);
        meta.addView(text(a,title,16,fg,true),-1,-2);if(detail!=null&&!detail.isEmpty()){TextView d=text(a,detail,13,muted,false);d.setPadding(0,dp(a,3),0,0);meta.addView(d,-1,-2);}
        row.addView(new Glyph(a,"chevron",muted),dp(a,19),dp(a,19));OolivoUi.action(row,title,()->{if(!a.busy)task.run();});
    }
    void account(){
        heading(body,"Conta e preferências");
        if(a.adult){
            item(body,"account",a.account.user().isEmpty()?"Entrar ou criar conta":"Minha conta",a.account.user().isEmpty()?"Acesse sua conta Oolivo":"@"+a.account.user(),a.account::show);
            item(body,"star",a.plans.active?"Oolivo Premium ativo":"Oolivo Premium",a.plans.active?"Gerenciar assinatura":"R$ 5,00/mês • sem anúncios",a.plans::show);
            item(body,"shield","Privacidade dos anúncios",null,a.plans::privacyOptions);
        }
        item(body,"sun","Tema de leitura",new String[]{"Claro","Sépia","Escuro"}[Math.max(0,Math.min(2,a.tone))],()->a.menu("Tema",new String[]{"Claro","Sépia","Escuro"},n->{a.tone=n;a.db.edit().putInt("tone",n).apply();a.theme();}));
        item(body,"settings","Configurações","Leitura, estudos, backup e mais",a::options);
        item(body,"shield","Alterar faixa etária","Preferência salva neste aparelho",a::changeAge);
        item(body,"shield","Política de privacidade",null,a::showPolicy);
        item(body,"download","Verificar atualização",null,a::checkUpdate);
        TextView version=text(a,"Oolivo PDF 3.3",13,muted,false);version.setGravity(Gravity.CENTER);body.addView(version,-1,dp(a,48));
    }
}
