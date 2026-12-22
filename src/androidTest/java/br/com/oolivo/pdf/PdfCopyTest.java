package br.com.oolivo.pdf;

import android.content.Context;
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
import static org.junit.Assert.*;

@RunWith(AndroidJUnit4.class)
public class PdfCopyTest {
    final Context context=InstrumentationRegistry.getInstrumentation().getTargetContext();

    File fixture(boolean encrypted,boolean allowCopy)throws Exception{
        PDFBoxResourceLoader.init(context);
        File file=File.createTempFile("copy-test-",".pdf",context.getCacheDir());
        try(PDDocument doc=new PDDocument()){
            PDPage page=new PDPage();doc.addPage(page);
            try(PDPageContentStream stream=new PDPageContentStream(doc,page)){
                stream.beginText();stream.setFont(PDType1Font.HELVETICA,14);stream.newLineAtOffset(50,740);stream.setLeading(22);
                stream.showText("Fatura 1234567890");stream.newLine();stream.showText("Valor R$ 123,45");stream.endText();
            }
            doc.addPage(new PDPage());
            if(encrypted){
                AccessPermission permissions=new AccessPermission();permissions.setCanExtractContent(allowCopy);
                StandardProtectionPolicy policy=new StandardProtectionPolicy("owner-secret","123456",permissions);
                policy.setEncryptionKeyLength(128);policy.setPreferAES(true);doc.protect(policy);
            }
            doc.save(file);
        }
        return file;
    }

    @Test public void pageTextKeepsNumbersAndLinesAndBlankPageIsEmpty()throws Exception{
        File f=fixture(false,true);
        try{
            String text=PdfCopy.page(f,"",context.getCacheDir(),0);
            assertEquals("Fatura 1234567890\nValor R$ 123,45",text);
            assertEquals("",PdfCopy.page(f,"",context.getCacheDir(),1));
        }finally{f.delete();}
    }

    @Test public void unlockedPdfAllowsCopyAndRestrictedPdfRejectsCopy()throws Exception{
        File allowed=fixture(true,true),restricted=fixture(true,false);
        try{
            assertTrue(PdfCopy.page(allowed,"123456",context.getCacheDir(),0).contains("1234567890"));
            try{PdfCopy.page(restricted,"123456",context.getCacheDir(),0);fail("Protected copy permission must be respected");}
            catch(PdfCopy.Restricted expected){}
            assertTrue(PdfCopy.page(restricted,"owner-secret",context.getCacheDir(),0).contains("1234567890"));
        }finally{allowed.delete();restricted.delete();}
    }
}
