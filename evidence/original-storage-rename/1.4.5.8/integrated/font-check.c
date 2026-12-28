#include "desktop.c"

int main(void) {
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(64, 64, "Original font metrics");
    open_originals();
    if (!terraria_font.glyph || !death_font.glyph) return 2;
    char sample[2048];
    while (fgets(sample, sizeof(sample), stdin)) {
        sample[strcspn(sample, "\n")] = 0;
        TerrariaFont *font = rename_font_for(sample);
        float width = terraria_font_width(font, sample);
        uint32_t bits;
        memcpy(&bits, &width, sizeof(bits));
        printf("%08x %u\n", bits, font->page_count);
    }
    close_originals();
    CloseWindow();
    return 0;
}
