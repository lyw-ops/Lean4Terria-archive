#include "native/desktop.c"
#include <assert.h>

extern void lean_initialize_runtime_module(void);

static void checked(lean_obj_res value) {
    assert(lean_io_result_is_ok(value));
    lean_dec(value);
}

int main(void) {
    lean_initialize_runtime_module();
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(32, 32, "Lean4Terria waterfall atlas check");
    assert(IsWindowReady());
    const char *content = getenv("LEAN4TERRIA_ORIGINAL_CONTENT");
    if (content) snprintf(original_content, sizeof(original_content), "%s", content);
    else snprintf(original_content, sizeof(original_content),
        "%s/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Content",
        getenv("HOME"));
    assert(open_cabinet_library());
    unsigned changed = 0;
    for (unsigned style = 0; style < 28; style++) {
        char name[32];
        snprintf(name, sizeof(name), "Waterfall_%u", style);
        Texture2D texture = original_texture(name);
        assert(texture.id && texture.width >= 16 && texture.height >= 16);
        Image source = LoadImageFromTexture(texture);
        lean_object *asset = lean_mk_string(name);
        checked(terria_begin_liquid_layer(1, 48, 32));
        checked(terria_waterfall_quad(asset, 0, 0, 16, 16, 3, 5,
            0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 0));
        checked(terria_waterfall_quad(asset, 0, 0, 16, 16, 25, 5,
            0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff, 1));
        checked(terria_end_liquid_layer());
        Image target = LoadImageFromTexture(original_liquid_layers[1].texture);
        for (int y = 0; y < 16; y++) {
            for (int x = 0; x < 16; x++) {
                Color normal = GetImageColor(target, x + 3, target.height - 1 - (y + 5));
                Color flipped = GetImageColor(target, x + 25, target.height - 1 - (y + 5));
                Color expected = GetImageColor(source, x, y);
                Color mirror = GetImageColor(source, 15 - x, y);
                assert(memcmp(&expected, &normal, sizeof(Color)) == 0);
                assert(memcmp(&mirror, &flipped, sizeof(Color)) == 0);
                changed += memcmp(&normal, &flipped, sizeof(Color)) != 0;
            }
        }
        UnloadImage(source);
        UnloadImage(target);
        lean_dec(asset);
    }
    assert(changed > 0);
    UnloadRenderTexture(original_liquid_layers[1]);
    CloseWindow();
    printf("28/28 original waterfall atlases and 14,336/14,336 rendered pixels; %u pixels show the horizontal reversal\n", changed);
}
