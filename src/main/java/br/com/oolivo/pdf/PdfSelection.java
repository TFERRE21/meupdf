package br.com.oolivo.pdf;

import java.text.Normalizer;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;

/** Pure selection and search logic; no Android dependencies. */
final class PdfSelection {
    private PdfSelection() {}

    static String fold(String value) {
        return Normalizer.normalize(value == null ? "" : value, Normalizer.Form.NFD)
                .replaceAll("\\p{M}+", "").toLowerCase(Locale.ROOT);
    }

    static List<Integer> pages(String input, int total) {
        if (input == null || total < 1 || input.length() > 10000)
            throw new IllegalArgumentException("Informe páginas válidas.");
        LinkedHashSet<Integer> selected = new LinkedHashSet<>();
        for (String part : input.split(",", -1)) {
            String[] ends = part.trim().split("-", -1);
            if (ends.length > 2 || !ends[0].trim().matches("[0-9]+")
                    || (ends.length == 2 && !ends[1].trim().matches("[0-9]+")))
                throw new IllegalArgumentException("Use páginas ou intervalos, como 1-3, 5.");
            int start, end;
            try {
                start = Integer.parseInt(ends[0].trim());
                end = ends.length == 1 ? start : Integer.parseInt(ends[1].trim());
            } catch (NumberFormatException ex) {
                throw new IllegalArgumentException("Número de página inválido.");
            }
            if (start < 1 || end < start || end > total)
                throw new IllegalArgumentException("Escolha páginas entre 1 e " + total + ".");
            if (end - (long) start + 1 > 1000)
                throw new IllegalArgumentException("Selecione até 1000 páginas por arquivo.");
            for (long n = start; n <= end; n++) {
                selected.add((int) n - 1);
                if (selected.size() > 1000)
                    throw new IllegalArgumentException("Selecione até 1000 páginas por arquivo.");
            }
        }
        return new ArrayList<>(selected);
    }
}
