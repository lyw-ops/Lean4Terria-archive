#include "native/desktop.c"
#include <assert.h>
int main(void) {
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(128, 128, "Life HUD assets");
    open_originals();
    assert(terraria_font.texture.id);
    assert(death_font.texture.id);
    assert(terraria_font.texture.id != death_font.texture.id);
    assert(original_texture("Heart").width == 22);
    assert(original_texture("Heart2").width == 22);
    assert(original_texture("Bubble").width == 22);
    assert(original_texture("Buff_24").width == 32);
    assert(original_texture("Buff_48").width == 32);
    assert(terraria_font_width(&death_font, "You were slain...") > 0);
    printf("Death_Text native atlas %dx%d, line spacing %u, width %.3f\n",
        death_font.texture.width, death_font.texture.height, death_font.line_spacing,
        terraria_font_width(&death_font, "You were slain..."));
    close_originals();
    CloseWindow();
}
