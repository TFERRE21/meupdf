package br.com.oolivo.pdf;

import org.junit.Test;
import java.util.Arrays;
import static org.junit.Assert.*;

public class PdfSelectionTest {
    @Test public void selectionPreservesOrderWithoutDuplicates() {
        assertEquals(Arrays.asList(4, 0, 1, 2, 3), PdfSelection.pages("5, 1-3, 3-5", 5));
    }
    @Test public void selectsOnePage() { assertEquals(Arrays.asList(0), PdfSelection.pages("1", 1)); }
    @Test public void rejectsInvalidSelections() {
        for (String value : new String[]{"", "0", "1,", "2-1", "1-6", "a", "1--2", "999999999999"}) {
            try { PdfSelection.pages(value, 5); fail(value); }
            catch (IllegalArgumentException expected) {}
        }
    }
    @Test public void boundsSelectionSize() {
        try { PdfSelection.pages("1-1001", 1001); fail(); }
        catch (IllegalArgumentException expected) {}
    }
    @Test public void acceptsAccentsAndCase() {
        assertEquals("educacao, acao e revisao", PdfSelection.fold("Educação, AÇÃO e Revisão"));
        assertEquals("", PdfSelection.fold(null));
    }
}
