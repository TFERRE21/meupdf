package br.com.oolivo.pdf;

import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.net.Uri;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.TextView;
import android.content.ClipboardManager;
import android.content.ClipData;
import android.text.Selection;
import android.text.Spannable;
import androidx.test.core.app.ActivityScenario;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader;
import com.tom_roush.pdfbox.pdmodel.PDDocument;
import com.tom_roush.pdfbox.pdmodel.PDPage;
import com.tom_roush.pdfbox.pdmodel.PDPageContentStream;
import com.tom_roush.pdfbox.pdmodel.font.PDType1Font;
import com.tom_roush.pdfbox.pdmodel.encryption.AccessPermission;
import com.tom_roush.pdfbox.pdmodel.encryption.StandardProtectionPolicy;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import java.io.FileOutputStream;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Predicate;
import static org.junit.Assert.*;

@RunWith(AndroidJUnit4.class)
public class WorkspaceUiTest {
    final Instrumentation ins=InstrumentationRegistry.getInstrumentation();
    final Context context=ins.getTargetContext();
    View find(View v,Predicate<View> match){
        if(match.test(v))return v;
        if(v instanceof ViewGroup){ViewGroup g=(ViewGroup)v;for(int i=0;i<g.getChildCount();i++){View child=find(g.getChildAt(i),match);if(child!=null)return child;}}
        return null;
    }
    View control(View v,String label){return find(v,x->label.contentEquals(x.getContentDescription()==null?"":x.getContentDescription()));}
    void await(ActivityScenario<Main> scenario,Predicate<Main> condition){
        long limit=System.currentTimeMillis()+30000;
        while(System.currentTimeMillis()<limit){
            AtomicBoolean ok=new AtomicBoolean();scenario.onActivity(a->ok.set(condition.test(a)));if(ok.get())return;
            android.os.SystemClock.sleep(150);
        }fail("Timed out waiting for UI");
    }
    File fixture(String name,boolean locked)throws Exception{
        PDFBoxResourceLoader.init(context);
        File f=new File(context.getCacheDir(),name);
        try(PDDocument doc=new PDDocument()){
            for(int n=1;n<=3;n++){
                PDPage page=new PDPage();doc.addPage(page);
                try(PDPageContentStream stream=new PDPageContentStream(doc,page)){
                    stream.beginText();stream.setFont(PDType1Font.HELVETICA_BOLD,22);stream.newLineAtOffset(52,730);stream.showText("Oolivo PDF - Documento "+n);stream.endText();
                    stream.beginText();stream.setFont(PDType1Font.HELVETICA,14);stream.newLineAtOffset(52,680);stream.setLeading(23);
                    for(int i=0;i<15;i++){stream.showText("Exemplo de leitura, estudos e anotacoes.");stream.newLine();}
                    stream.endText();
                }
            }
            if(locked){StandardProtectionPolicy p=new StandardProtectionPolicy("owner-test","123456",new AccessPermission());p.setEncryptionKeyLength(128);p.setPreferAES(true);doc.protect(p);}
            doc.save(f);
        }return f;
    }
    void screenshot(String name)throws Exception{
        ins.waitForIdleSync();android.os.SystemClock.sleep(400);
        Bitmap bitmap=ins.getUiAutomation().takeScreenshot();assertNotNull(bitmap);
        try(FileOutputStream out=new FileOutputStream(new File(context.getFilesDir(),name))){bitmap.compress(Bitmap.CompressFormat.PNG,100,out);}finally{bitmap.recycle();}
    }
    @Test public void workspaceNavigationReaderAndPassword()throws Exception{
        File first=fixture("Material de estudos.pdf",false),locked=fixture("Fatura protegida.pdf",true);
        Intent i=new Intent(context,Main.class).putExtra("adult",false);
        try(ActivityScenario<Main> scenario=ActivityScenario.launch(i)){
            scenario.onActivity(a->{assertNotNull(control(a.home,"Abrir PDF"));assertNotNull(control(a.home,"Ferramentas"));a.open(Uri.fromFile(first));});
            await(scenario,a->!a.busy&&a.pdf!=null&&!a.home.isShown()&&a.visibleSheet()!=null&&a.visibleSheet().page!=null);
            scenario.onActivity(a->{
                assertNotNull(control(a.top,"Ajustar"));assertNotNull(control(a.top,"Modo foco"));
                assertTrue(a.tools.isShown());assertTrue(control(a.tools,"Grifar").performClick());assertEquals(1,a.mode);
                assertTrue(control(a.tools,"Mover").performClick());assertEquals(0,a.mode);
                a.readerBookmark.performClick();assertTrue(a.db.getBoolean(a.id+"pin"+a.index,false));
                a.focus(true);assertFalse(a.tools.isShown());assertFalse(a.header.isShown());
                a.focus(false);assertTrue(a.header.isShown());assertTrue(a.tools.isShown());a.go(1);
            });
            await(scenario,a->a.visibleSheet()!=null&&a.visibleSheet().page!=null);
            screenshot("ui-reader.png");
            scenario.onActivity(a->{assertTrue(control(a.tools,"Copiar").performClick());});
            await(scenario,a->!a.busy&&a.copyDialog!=null&&a.copyDialog.isShowing()&&a.copyDialog.getWindow().getDecorView().hasWindowFocus());
            scenario.onActivity(a->{
                View dialog=a.copyDialog.getWindow().getDecorView();
                TextView text=(TextView)control(dialog,"Texto da página");
                assertNotNull(text);assertTrue(text.getText().toString().contains("Oolivo PDF - Documento"));
                Selection.setSelection((Spannable)text.getText(),0,6);
                assertTrue(control(dialog,"Copiar seleção").performClick());
                ClipboardManager clipboard=(ClipboardManager)a.getSystemService(Context.CLIPBOARD_SERVICE);
                ClipData selected=clipboard.getPrimaryClip();assertNotNull(selected);
                assertEquals("Oolivo",selected.getItemAt(0).getText().toString());
                assertTrue(selected.getDescription().getExtras().getBoolean("android.content.extra.IS_SENSITIVE"));
                assertTrue(control(dialog,"Copiar página").performClick());
                ClipData all=clipboard.getPrimaryClip();assertNotNull(all);
                assertTrue(all.getItemAt(0).getText().toString().contains("Exemplo de leitura"));
                a.copyDialog.dismiss();
            });

            scenario.onActivity(a->{a.dashboard();a.open(Uri.fromFile(locked));});
            await(scenario,a->!a.busy&&a.passwordDialog!=null&&a.passwordDialog.isShowing());
            scenario.onActivity(a->{EditText field=(EditText)find(a.passwordDialog.getWindow().getDecorView(),v->v instanceof EditText);assertNotNull(field);field.setText("123456");a.passwordDialog.getButton(-1).performClick();});
            await(scenario,a->!a.busy&&a.db.getBoolean(a.id+"protected",false)&&!a.home.isShown());
            scenario.onActivity(a->{assertEquals("123456",a.documentPassword);a.copyPage(a.index);});
            await(scenario,a->!a.busy&&a.copyDialog!=null&&a.copyDialog.isShowing());
            scenario.onActivity(a->{
                TextView text=(TextView)control(a.copyDialog.getWindow().getDecorView(),"Texto da página");
                assertNotNull(text);assertTrue(text.getText().toString().contains("Oolivo PDF"));
                a.copyDialog.dismiss();a.dashboard();assertNotNull(control(a.home,"PDF protegido por senha"));
            });
            screenshot("ui-home.png");
            scenario.onActivity(a->{
                control(a.home,"Arquivos").performClick();assertEquals(1,a.homeTab);
                EditText search=(EditText)find(a.home,v->v instanceof EditText);assertNotNull(search);search.setText("fatura");
                assertNotNull(control(a.home,"Abrir Fatura protegida.pdf"));assertNull(control(a.home,"Abrir Material de estudos.pdf"));
                control(a.home,"Ferramentas").performClick();assertEquals(2,a.homeTab);assertNotNull(control(a.home,"Juntar PDFs"));assertNotNull(control(a.home,"Extrair páginas"));
                control(a.home,"Conta").performClick();assertEquals(3,a.homeTab);assertNotNull(control(a.home,"Tema de leitura"));
                a.onBackPressed();assertEquals(0,a.homeTab);
            });
        }finally{first.delete();locked.delete();}
    }
}
