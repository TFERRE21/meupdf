package br.com.oolivo.pdf;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.pdf.PdfDocument;
import android.media.ExifInterface;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.widget.EditText;

import com.tom_roush.pdfbox.io.MemoryUsageSetting;
import com.tom_roush.pdfbox.multipdf.PDFMergerUtility;
import com.tom_roush.pdfbox.pdmodel.PDDocument;
import com.tom_roush.pdfbox.pdmodel.PDPage;

import java.io.*;
import java.util.*;

final class PdfTools {
    static final int PICK_PDFS = 71, PICK_IMAGES = 72, OUTPUT = 73;
    private static final long MAX_INPUT_BYTES = 512L * 1024 * 1024;
    private final Main app;
    private Job pending;
    private interface Job { void write(File out) throws Exception; }

    PdfTools(Main app) { this.app = app; }

    void show() {
        app.menu("Ferramentas PDF • offline",
                new String[]{"Juntar PDFs", "Extrair páginas", "Imagens para PDF", "Exportar PDF original"},
                this::choose);
    }
    void choose(int i) {
                    if (i == 0) app.menu("Origem dos PDFs", new String[]{"Arquivos do aparelho", "Biblioteca Oolivo"},
                            n -> { if (n == 0) pick(false); else mergeLibrary(); });
                    if (i == 1) extract();
                    if (i == 2) pick(true);
                    if (i == 3) original();
    }

    private void pick(boolean images) {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType(images ? "image/*" : "application/pdf")
                .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        app.startActivityForResult(intent, images ? PICK_IMAGES : PICK_PDFS);
    }

    boolean handles(int request) { return request == PICK_PDFS || request == PICK_IMAGES || request == OUTPUT; }

    void result(int request, int result, Intent data) {
        if (result != Activity.RESULT_OK || data == null) { pending = null; return; }
        if (request == OUTPUT) {
            Job job = pending;
            pending = null;
            Uri destination = data.getData();
            if (job == null || destination == null) {
                app.toast("Selecione a ferramenta novamente.");
                return;
            }
            if (app.busy) { app.toast("Aguarde a operação atual e tente novamente."); return; }
            android.app.ProgressDialog progress = new android.app.ProgressDialog(app);
            progress.setTitle("Gerando PDF");
            progress.setMessage("Processando no aparelho. Aguarde...");
            progress.setCancelable(false);
            progress.show();
            app.work(() -> {
                File temp = null;
                try {
                    temp = File.createTempFile("oolivo-output-", ".pdf", app.getCacheDir());
                    job.write(temp);
                    if (!temp.isFile() || temp.length() == 0) throw new IOException("Empty output");
                    try (InputStream in = new FileInputStream(temp);
                         OutputStream out = app.getContentResolver().openOutputStream(destination, "wt")) {
                        if (out == null) throw new IOException("Unavailable output");
                        copy(in, out, Long.MAX_VALUE);
                    }
                    app.runOnUiThread(() -> {
                        if (app.isFinishing() || app.isDestroyed()) return;
                        progress.dismiss();
                        new AlertDialog.Builder(app).setTitle("PDF salvo")
                                .setMessage("Seu arquivo foi criado em uma nova cópia. Os originais foram preservados.")
                                .setPositiveButton("Abrir no Oolivo", (d, w) -> app.open(destination))
                                .setNegativeButton("Fechar", null).show();
                    });
                } catch (Exception | OutOfMemoryError | LinkageError ex) {
                    app.runOnUiThread(() -> app.toast("Não foi possível gerar o PDF. Confira os arquivos e o espaço livre. Para unir PDFs protegidos, use cópias autorizadas sem senha. A saída pode estar vazia ou incompleta."));
                } finally {
                    if (temp != null) temp.delete();
                    app.runOnUiThread(() -> { if (!app.isFinishing() && !app.isDestroyed()) progress.dismiss(); });
                }
            });
            return;
        }

        List<Uri> items = new ArrayList<>();
        ClipData clip = data.getClipData();
        if (clip != null) for (int i = 0; i < clip.getItemCount(); i++) {
            Uri uri = clip.getItemAt(i).getUri();
            if (uri != null && !items.contains(uri)) items.add(uri);
        }
        if (items.isEmpty() && data.getData() != null) items.add(data.getData());
        boolean images = request == PICK_IMAGES;
        int min = images ? 1 : 2;
        if (items.size() < min || items.size() > 30) {
            app.toast("Selecione de " + min + " a 30 arquivos.");
            return;
        }
        order(items, this::name, ordered -> {
            if (images) output("Imagens-Oolivo.pdf", out -> images(ordered, out));
            else output("PDFs-unidos-Oolivo.pdf", out -> {
                List<File> tempFiles = new ArrayList<>();
                long remaining = MAX_INPUT_BYTES;
                try {
                    for (Uri uri : ordered) {
                        File file = File.createTempFile("oolivo-input-", ".pdf", app.getCacheDir());
                        tempFiles.add(file);
                        try (InputStream in = app.getContentResolver().openInputStream(uri);
                             OutputStream dst = new FileOutputStream(file)) {
                            if (in == null) throw new IOException("Unavailable input");
                            remaining -= copy(in, dst, remaining);
                        }
                    }
                    merge(tempFiles, out);
                } finally { for (File file : tempFiles) file.delete(); }
            });
        });
    }

    private String name(Uri uri) {
        try (Cursor c = app.getContentResolver().query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst() && c.getString(0) != null) return c.getString(0);
        } catch (Exception ignored) {}
        return uri.getLastPathSegment() == null ? "Arquivo" : uri.getLastPathSegment();
    }

    private <T> void order(List<T> source, java.util.function.Function<T, String> name,
                           java.util.function.Consumer<List<T>> done) {
        List<T> items = new ArrayList<>(source);
        String[] labels = new String[items.size()];
        for (int n = 0; n < items.size(); n++) labels[n] = (n + 1) + ". " + name.apply(items.get(n));
        new AlertDialog.Builder(app).setTitle("Ordem dos originais • toque para mover")

                .setItems(labels, (d, index) -> app.menu("Mover " + name.apply(items.get(index)),
                        new String[]{"Para cima", "Para baixo", "Manter ordem"}, move -> {
                            int target = move == 0 ? index - 1 : move == 1 ? index + 1 : index;
                            if (target >= 0 && target < items.size()) Collections.swap(items, index, target);
                            order(items, name, done);
                        }))
                .setPositiveButton("Continuar", (d, w) -> done.accept(items))
                .setNegativeButton("Cancelar", null).show();
    }

    private void mergeLibrary() {
        List<String> ids = new ArrayList<>();
        for (String key : app.db.getAll().keySet()) {
            String id = key.startsWith("name:") ? key.substring(5) : "";
            if (id.matches("[0-9a-f]{1,64}") && new File(app.getFilesDir(), id + ".pdf").isFile()) ids.add(id);
        }
        ids.sort(Comparator.comparing(id -> PdfSelection.fold(app.db.getString("name:" + id, ""))));
        if (ids.size() < 2) { app.toast("Adicione pelo menos dois PDFs à biblioteca."); return; }
        String[] names = new String[ids.size()];
        for (int i = 0; i < ids.size(); i++) names[i] = app.db.getString("name:" + ids.get(i), "PDF");
        boolean[] selected = new boolean[ids.size()];
        new AlertDialog.Builder(app).setTitle("Selecione os originais (sem marcas locais)")
                .setMultiChoiceItems(names, selected, (d, i, checked) -> selected[i] = checked)
                .setPositiveButton("Continuar", (d, w) -> {
                    List<String> picked = new ArrayList<>();
                    for (int i = 0; i < ids.size(); i++) if (selected[i]) picked.add(ids.get(i));
                    if (picked.size() < 2 || picked.size() > 30) { app.toast("Selecione de 2 a 30 PDFs."); return; }
                    order(picked, id -> app.db.getString("name:" + id, "PDF"), ordered -> {
                        List<File> inputs = new ArrayList<>();
                        for (String id : ordered) inputs.add(new File(app.getFilesDir(), id + ".pdf"));
                        output("PDFs-unidos-Oolivo.pdf", out -> merge(inputs, out));
                    });
                }).setNegativeButton("Cancelar", null).show();
    }

    private MemoryUsageSetting memory() {
        return MemoryUsageSetting.setupTempFileOnly().setTempDir(app.getCacheDir());
    }

    private void merge(List<File> files, File output) throws IOException {
        long remaining = MAX_INPUT_BYTES;
        PDFMergerUtility merger = new PDFMergerUtility();
        for (File file : files) {
            if (!file.isFile() || (remaining -= file.length()) < 0) throw new IOException("Input too large");
            merger.addSource(file);
        }
        merger.setDestinationFileName(output.getAbsolutePath());
        merger.mergeDocuments(memory());
    }

    private File currentOriginal() {
        if (app.pdf == null || app.id.isEmpty() || app.home.isShown()) {
            app.toast("Abra o PDF desejado antes de usar esta ferramenta.");
            return null;
        }
        return new File(app.getFilesDir(), app.id + ".pdf");
    }

    private void extract() {
        File original = currentOriginal();
        if (original == null) return;
        final String password=app.documentPassword;
        EditText field = new EditText(app);
        field.setSingleLine(true);
        field.setHint("Ex.: 1-3, 5, 8-10");
        field.setText(String.valueOf(app.index + 1));
        int total = app.count;
        AlertDialog dialog = new AlertDialog.Builder(app).setTitle("Extrair páginas")
                .setMessage("Documento com " + total + " páginas. A nova cópia preserva o conteúdo das páginas, sem as marcações locais do Oolivo. Se o original for protegido, a nova cópia não manterá a senha.")
                .setView(field).setPositiveButton("Continuar", null).setNegativeButton("Cancelar", null).create();
        dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            try {
                List<Integer> pages = PdfSelection.pages(field.getText().toString(), total);
                dialog.dismiss();
                output("Paginas-Oolivo.pdf", out -> {
                    try (PDDocument src = PdfAccess.load(original, password, app.getCacheDir()); PDDocument dst = new PDDocument(memory())) {
                        if (!src.getCurrentAccessPermission().canExtractContent()) throw new IOException("Extração não permitida pelo documento");
                        for (int n : pages) {
                            PDPage originalPage = src.getPage(n);
                            PDPage page = dst.importPage(originalPage);
                            page.setResources(originalPage.getResources());
                            page.setRotation(originalPage.getRotation());
                        }
                        dst.save(out);
                    }
                });
            } catch (IllegalArgumentException ex) { field.setError(ex.getMessage()); }
        }));
        dialog.show();
    }

    void original() {
        File original = currentOriginal();
        if (original == null) return;
        output("Original-Oolivo.pdf", out -> {
            try (InputStream in = new FileInputStream(original); OutputStream stream = new FileOutputStream(out)) {
                copy(in, stream, Long.MAX_VALUE);
            }
        });
    }

    private void output(String title, Job job) {
        pending = job;
        app.startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("application/pdf").putExtra(Intent.EXTRA_TITLE, title), OUTPUT);
    }

    private static long copy(InputStream in, OutputStream out, long limit) throws IOException {
        byte[] buffer = new byte[65536];
        long total = 0;
        for (int n; (n = in.read(buffer)) != -1;) {
            if (n > limit - total) throw new IOException("Input too large");
            out.write(buffer, 0, n);
            total += n;
        }
        return total;
    }

    private Bitmap decode(Uri uri) throws IOException {
        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inJustDecodeBounds = true;
        try (InputStream in = app.getContentResolver().openInputStream(uri)) { BitmapFactory.decodeStream(in, null, options); }
        if (options.outWidth < 1 || options.outHeight < 1) throw new IOException("Invalid image");
        options.inSampleSize = 1;
        while (Math.max(options.outWidth, options.outHeight) / options.inSampleSize > 2200)
            options.inSampleSize *= 2;
        options.inJustDecodeBounds = false;
        options.inPreferredConfig = Bitmap.Config.ARGB_8888;
        Bitmap bmp;
        try (InputStream in = app.getContentResolver().openInputStream(uri)) { bmp = BitmapFactory.decodeStream(in, null, options); }
        if (bmp == null) throw new IOException("Invalid image");
        int orientation = 1;
        try (InputStream in = app.getContentResolver().openInputStream(uri)) {
            orientation = new ExifInterface(in).getAttributeInt(ExifInterface.TAG_ORIENTATION, 1);
        } catch (Exception ignored) {}
        Matrix matrix = new Matrix();
        switch (orientation) {
            case 2: matrix.setScale(-1, 1); break;
            case 3: matrix.setRotate(180); break;
            case 4: matrix.setScale(1, -1); break;
            case 5: matrix.setRotate(90); matrix.postScale(-1, 1); break;
            case 6: matrix.setRotate(90); break;
            case 7: matrix.setRotate(-90); matrix.postScale(-1, 1); break;
            case 8: matrix.setRotate(-90); break;
        }
        if (matrix.isIdentity()) return bmp;
        try {
            Bitmap rotated = Bitmap.createBitmap(bmp, 0, 0, bmp.getWidth(), bmp.getHeight(), matrix, true);
            if (rotated != bmp) bmp.recycle();
            return rotated;
        } catch (RuntimeException | OutOfMemoryError ex) { bmp.recycle(); throw ex; }
    }

    private void images(List<Uri> uris, File output) throws IOException {
        PdfDocument doc = new PdfDocument();
        try {
            int number = 0;
            for (Uri uri : uris) {
                Bitmap bmp = decode(uri);
                try {
                    boolean landscape = bmp.getWidth() > bmp.getHeight();
                    int width = landscape ? 842 : 595, height = landscape ? 595 : 842;
                    PdfDocument.Page page = doc.startPage(new PdfDocument.PageInfo.Builder(width, height, ++number).create());
                    Canvas canvas = page.getCanvas();
                    canvas.drawColor(Color.WHITE);
                    float scale = Math.min((width - 24f) / bmp.getWidth(), (height - 24f) / bmp.getHeight());
                    float w = bmp.getWidth() * scale, h = bmp.getHeight() * scale;
                    canvas.drawBitmap(bmp, null, new RectF((width-w)/2, (height-h)/2, (width+w)/2, (height+h)/2),
                            new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG));
                    doc.finishPage(page);
                } finally { bmp.recycle(); }
            }
            try (OutputStream out = new FileOutputStream(output)) { doc.writeTo(out); }
        } finally { doc.close(); }
    }
}


