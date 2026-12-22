package br.com.oolivo.pdf;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.PersistableBundle;
import com.tom_roush.pdfbox.pdmodel.PDDocument;
import com.tom_roush.pdfbox.text.PDFTextStripper;
import java.io.File;
import java.io.IOException;

/** On-device extraction; the original PDF and its copy permissions remain intact. */
final class PdfCopy {
    private PdfCopy() {}

    static final class Restricted extends IOException {
        Restricted() { super("PDF text extraction is restricted"); }
    }

    static String page(File original, String password, File cache, int pageIndex) throws IOException {
        try (PDDocument doc = PdfAccess.load(original, password, cache)) {
            if (!doc.getCurrentAccessPermission().canExtractContent()) throw new Restricted();
            if (pageIndex < 0 || pageIndex >= doc.getNumberOfPages()) throw new IOException("Invalid page");
            PDFTextStripper stripper = new PDFTextStripper();
            stripper.setSortByPosition(true);
            stripper.setStartPage(pageIndex + 1);
            stripper.setEndPage(pageIndex + 1);
            stripper.setLineSeparator("\n");
            return stripper.getText(doc).trim();
        }
    }

    static void put(Context context, CharSequence text) {
        ClipboardManager manager = (ClipboardManager) context.getSystemService(Context.CLIPBOARD_SERVICE);
        ClipData clip = ClipData.newPlainText("Oolivo PDF", text);
        // Avoid exposing document data in the Android 13+ clipboard preview.
        PersistableBundle extras = new PersistableBundle();
        extras.putBoolean("android.content.extra.IS_SENSITIVE", true);
        clip.getDescription().setExtras(extras);
        manager.setPrimaryClip(clip);
    }
}
