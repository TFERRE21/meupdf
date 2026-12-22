package br.com.oolivo.pdf;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.pdf.PdfRenderer;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader;
import com.tom_roush.pdfbox.pdmodel.PDDocument;
import com.tom_roush.pdfbox.pdmodel.PDPage;
import com.tom_roush.pdfbox.pdmodel.encryption.AccessPermission;
import com.tom_roush.pdfbox.pdmodel.encryption.InvalidPasswordException;
import com.tom_roush.pdfbox.pdmodel.encryption.StandardProtectionPolicy;
import org.junit.Test;
import org.junit.runner.RunWith;
import java.io.File;
import static org.junit.Assert.*;

@RunWith(AndroidJUnit4.class)
public class PdfAccessTest {
    private Context context() {
        Context c=InstrumentationRegistry.getInstrumentation().getTargetContext();
        PDFBoxResourceLoader.init(c);return c;
    }
    private File create(Context c, int bits) throws Exception {
        File f=File.createTempFile("test-protected-", ".pdf", c.getCacheDir());
        try (PDDocument doc=new PDDocument()) {
            doc.addPage(new PDPage());
            if(bits>0){
                StandardProtectionPolicy p=new StandardProtectionPolicy("owner123","123456",new AccessPermission());
                p.setEncryptionKeyLength(bits);
                p.setPreferAES(true);
                doc.protect(p);
            }
            doc.save(f);
        }
        return f;
    }
    @Test public void readsPlainPdf() throws Exception {
        Context c=context();File f=create(c,0);
        try(PdfRenderer r=PdfAccess.open(f,null,c.getCacheDir())){assertEquals(1,r.getPageCount());}
        finally {f.delete();}
    }
    @Test public void rejectsMissingAndWrongPasswordThenRenders128Bit() throws Exception { checkProtected(128); }
    @Test public void rejectsMissingAndWrongPasswordThenRenders256Bit() throws Exception { checkProtected(256); }
    private void checkProtected(int bits) throws Exception {
        Context c=context();File f=create(c,bits);
        try {
            for(String password:new String[]{null,"wrong"}){
                try(PdfRenderer ignored=PdfAccess.open(f,password,c.getCacheDir())){fail("Protected PDF opened without the correct password");}
                catch(InvalidPasswordException expected){}
            }
            try(PdfRenderer r=PdfAccess.open(f,"123456",c.getCacheDir())){
                assertEquals(1,r.getPageCount());
                try(PdfRenderer.Page page=r.openPage(0)){
                    Bitmap b=Bitmap.createBitmap(100,100,Bitmap.Config.ARGB_8888);
                    b.eraseColor(Color.WHITE);
                    page.render(b,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
                    b.recycle();
                }
            }
            try(PDDocument original=PdfAccess.load(f,"123456",c.getCacheDir())){assertTrue(original.isEncrypted());}
            try(PDDocument ignored=PdfAccess.load(f,"",c.getCacheDir())){fail("Original protection lost");}
            catch(InvalidPasswordException expected){}
            File[] unsealed=c.getCacheDir().listFiles((dir,name)->name.startsWith(PdfAccess.TEMP_PREFIX));
            assertNotNull(unsealed);assertEquals(0,unsealed.length);
        }finally {f.delete();}
    }
}
