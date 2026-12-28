#include "native/desktop.c"
#include <assert.h>

extern void lean_initialize_runtime_module(void);

static void checked(lean_obj_res value) {
    assert(lean_io_result_is_ok(value));
    lean_dec(value);
}

static void assert_color(Image image, int x, int y, Color expected) {
    Color actual = GetImageColor(image, x, image.height - 1 - y);
    if (memcmp(&actual, &expected, sizeof(Color)) != 0) {
        fprintf(stderr, "(%d,%d): rgba %u %u %u %u expected %u %u %u %u\n", x, y,
            actual.r, actual.g, actual.b, actual.a, expected.r, expected.g, expected.b, expected.a);
        exit(1);
    }
}

int main(void) {
    lean_initialize_runtime_module();
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(80, 80, "Lean4Terria liquid compositor check");
    assert(IsWindowReady());
    strcpy(original_content, "synthetic atlas");
    const char *atlas_name = "TestLiquidQuad";
    unsigned hash = 2166136261u;
    for (const unsigned char *p = (const unsigned char *)atlas_name; *p; ++p)
        hash = (hash ^ *p) * 16777619u;
    const unsigned idx = hash % asset_capacity;
    strcpy(assets[idx].name, atlas_name);
    Image white = GenImageColor(16, 16, WHITE);
    assets[idx].texture = LoadTextureFromImage(white);
    UnloadImage(white);
    lean_object *atlas = lean_mk_string(atlas_name);

    // Use a non-symmetric origin and a signed camera offset in the composite.
    checked(terria_begin_liquid_layer(1, 48, 48));
    checked(terria_liquid_quad(atlas, 0, 0, 16, 16, 10, 14,
        0x40200080, 0x40200080, 0x40200080, 0x40200080));
    checked(terria_liquid_quad(atlas, 0, 0, 8, 8, 14, 18,
        0x00305000, 0x00305000, 0x00305000, 0x00305000));
    checked(terria_end_liquid_layer());
    Image transparent = LoadImageFromTexture(original_liquid_layers[1].texture);
    assert_color(transparent, 0, 0, (Color){0, 0, 0, 0});
    assert_color(transparent, 12, 16, (Color){64, 32, 0, 128});
    assert_color(transparent, 16, 20, (Color){64, 80, 80, 128});
    UnloadImage(transparent);

    RenderTexture2D canvas = LoadRenderTexture(32, 40);
    BeginTextureMode(canvas);
    ClearBackground((Color){40, 62, 100, 255});
    checked(terria_draw_liquid_layer(1, (uint32_t)-6, (uint32_t)-9));
    EndTextureMode();
    Image composite = LoadImageFromTexture(canvas.texture);
    assert_color(composite, 0, 0, (Color){40, 62, 100, 255});
    assert_color(composite, 6, 7, (Color){84, 63, 50, 255});
    assert_color(composite, 10, 11, (Color){84, 111, 130, 255});
    UnloadImage(composite);

    const char *content = getenv("LEAN4TERRIA_ORIGINAL_CONTENT");
    if (content) snprintf(original_content, sizeof(original_content), "%s", content);
    else snprintf(original_content, sizeof(original_content),
        "%s/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/Resources/Content",
        getenv("HOME"));
    assert(open_cabinet_library());
    Texture2D liquid = original_texture("Liquid_1");
    assert(liquid.id && liquid.width == 16 && liquid.height == 16);
    Image source = LoadImageFromTexture(liquid);
    Color edge = GetImageColor(source, 8, 15);
    Color wrap = GetImageColor(source, 8, 0);
    assert(memcmp(&edge, &wrap, sizeof(Color)) != 0);
    lean_object *real = lean_mk_string("Liquid_1");
    checked(terria_begin_liquid_layer(0, 64, 64));
    checked(terria_liquid_quad(real, 8, 16, 1, 1, 3, 4,
        0xffffffff, 0xffffffff, 0xffffffff, 0xffffffff));
    checked(terria_end_liquid_layer());
    Image clipped = LoadImageFromTexture(original_liquid_layers[0].texture);
    assert_color(clipped, 3, 4, edge);
    UnloadImage(clipped);
    UnloadImage(source);
    lean_dec(real);
    UnloadTexture(liquid);
    UnloadRenderTexture(original_liquid_layers[0]);

    lean_dec(atlas);
    UnloadTexture(assets[idx].texture);
    UnloadRenderTexture(canvas);
    UnloadRenderTexture(original_liquid_layers[1]);
    CloseWindow();
    puts("7/7 OpenGL pixel checks: transparent target, zero-alpha glow, negative offset, vertical flip, original atlas clamp");
    return 0;
}
