#include "native/desktop.c"
#include <assert.h>

extern void lean_initialize_runtime_module(void);

static void checked(lean_obj_res result) {
    assert(lean_io_result_is_ok(result));
    lean_dec(result);
}

int main(void) {
    lean_initialize_runtime_module();
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(32, 32, "Lean4Terria water atlas check");
    assert(IsWindowReady());
    const char *content = getenv("LEAN4TERRIA_ORIGINAL_CONTENT");
    if (content) snprintf(original_content, sizeof(original_content), "%s", content);
    else snprintf(original_content, sizeof(original_content),
        "%s/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Content",
        getenv("HOME"));
    assert(open_cabinet_library());
    unsigned styles[] = {0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13};
    Color style_zero[256];
    for (size_t index = 0; index < sizeof(styles) / sizeof(styles[0]); index++) {
        char name[32];
        snprintf(name, sizeof(name), "Misc/water_%u", styles[index]);
        Texture2D source_texture = original_texture(name);
        assert(source_texture.id && source_texture.width >= 16 && source_texture.height >= 16);
        Image source = LoadImageFromTexture(source_texture);
        lean_object *asset = lean_mk_string(name);
        checked(terria_begin_liquid_layer(1, 32, 32));
        checked(terria_liquid_quad(asset, 0, 0, 16, 16, 4, 8,
            0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff));
        checked(terria_end_liquid_layer());
        Image target = LoadImageFromTexture(original_liquid_layers[1].texture);
        unsigned diff = 0;
        for (int y = 0; y < 16; y++) {
            for (int x = 0; x < 16; x++) {
                Color expected = GetImageColor(source, x, y);
                Color actual = GetImageColor(target, x + 4, target.height - 1 - (y + 8));
                assert(memcmp(&expected, &actual, sizeof(Color)) == 0);
                if (index == 0) style_zero[y * 16 + x] = actual;
                else if (memcmp(&actual, &style_zero[y * 16 + x], sizeof(Color)) != 0) diff++;
            }
        }
        printf("style %2u: 256/256 correct source pixels, %u differ from style 0\n", styles[index], diff);
        if (index == 1) assert(diff > 0);
        UnloadImage(source);
        UnloadImage(target);
        lean_dec(asset);
    }
    UnloadRenderTexture(original_liquid_layers[1]);
    CloseWindow();
    puts("12/12 installed XNB textures, 3,072/3,072 atlas pixels");
}
