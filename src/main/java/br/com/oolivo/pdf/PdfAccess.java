package br.com.oolivo.pdf;

import android.graphics.pdf.PdfRenderer;
import android.os.ParcelFileDescriptor;
import com.tom_roush.pdfbox.io.MemoryUsageSetting;
import com.tom_roush.pdfbox.pdmodel.PDDocument;
import java.io.File;
import java.io.IOException;

/** Passwords are session-only; the library retains the encrypted original. */
final class PdfAccess {
    static final String TEMP_PREFIX = "oolivo-unlocked-";
    static final String INPUT_PREFIX = "oolivo-import-";
    private PdfAccess() {}

    static PdfRenderer renderer(File file) throws IOException {
        ParcelFileDescriptor fd = ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY);
        try { return new PdfRenderer(fd); }
        catch (IOException | RuntimeException | Error ex) {
            try { fd.close(); } catch (IOException ignored) {}
            throw ex;
        }
    }

    static MemoryUsageSetting memory(File cache) {
        return MemoryUsageSetting.setupMixed(16L * 1024 * 1024).setTempDir(cache);
    }

    static PDDocument load(File file, String password, File cache) throws IOException {
        return PDDocument.load(file, password == null ? "" : password, memory(cache));
    }

    static PdfRenderer open(File file, String password, File cache) throws IOException {
        // Keep the fast native path for ordinary PDFs.
        if (password == null) {
            try { return renderer(file); }
            catch (SecurityException | IllegalArgumentException | IOException nativeFailure) {
                try (PDDocument doc = load(file, "", cache)) {
                    if (!doc.isEncrypted()) throw nativeFailure;
                    return unlockedRenderer(doc, cache);
                }
            }
        }
        try (PDDocument doc = load(file, password, cache)) {
            return unlockedRenderer(doc, cache);
        }
    }

    private static PdfRenderer unlockedRenderer(PDDocument document, File cache) throws IOException {
        File temp = File.createTempFile(TEMP_PREFIX, ".pdf", cache);
        PdfRenderer opened = null;
        try {
            document.setAllSecurityToBeRemoved(true);
            document.save(temp);
            opened = renderer(temp);
            // On Android (Linux), the renderer keeps its open fd after unlinking.
            // Never leave a readable, decrypted PDF in the persistent library.
            if (!temp.delete()) throw new IOException("Unable to unlink temporary PDF");
            PdfRenderer result = opened;
            opened = null;
            return result;
        } finally {
            if (opened != null) opened.close();
            if (temp.exists()) temp.delete();
        }
    }

    private static boolean cleaned;
    static synchronized void cleanup(File cache) {
        if (cleaned) return;
        cleaned = true;
        File[] files = cache.listFiles((dir, name) ->
                name.startsWith(TEMP_PREFIX) || name.startsWith(INPUT_PREFIX));
        if (files != null) for (File file : files) file.delete();
    }
}
