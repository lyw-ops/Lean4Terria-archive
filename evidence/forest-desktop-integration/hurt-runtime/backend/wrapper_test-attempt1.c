/* Real-backend check of the hurt / NPC sound wrapper: this translation unit includes the actual
   native/desktop.c, opens the real window and audio device (master volume 0: nothing is audible),
   loads the sounds from the read-only installed Content and calls terria_original_tile_hit_sound
   exactly as OriginalDesktop.lean does. It inspects the wrapper's own instance variables.
   It does not prove what a person hears; it proves which device operations the wrapper performs. */
#include "../../../../native/desktop.c"
#include <stdio.h>

extern void lean_initialize_runtime_module(void);
static int failures = 0;
#define CHECK(condition, text) do { int passed = (condition); printf("%s %s\n", passed ? "ok  " : "FAIL", text); if (!passed) ++failures; } while (0)

static int call_ok(uint32_t type, uint32_t style, uint32_t variation, float volume, float pan, float pitch) {
    lean_obj_res result = terria_original_tile_hit_sound(type, style, variation, volume, pan, pitch);
    int ok = lean_io_result_is_ok(result);
    lean_dec(result);
    return ok;
}

int main(void) {
    lean_initialize_runtime_module();
    lean_object *title = lean_mk_string("Lean4Terria backend wrapper test");
    lean_obj_res opened = terria_open(320, 200, title);
    int open_ok = lean_io_result_is_ok(opened);
    lean_dec(opened);
    lean_dec(title);
    CHECK(open_ok, "terria_open with the installed original Content");
    if (!open_ok) return 2;
    SetMasterVolume(0.0f);
    CHECK(IsAudioDeviceReady(), "audio device ready");
    for (int v = 0; v < 3; ++v) {
        CHECK(IsSoundValid(original_player_hit[v]), "Sounds/Player_Hit_N decoded");
        CHECK(IsSoundValid(original_female_hit[v]), "Sounds/Female_Hit_N decoded");
    }
    CHECK(IsSoundValid(original_player_hit_default), "Sounds/Custom/player_hit_default decoded");
    CHECK(IsSoundValid(original_npc_hit_1), "Sounds/NPC_Hit_1 decoded");
    CHECK(IsSoundValid(original_npc_killed_1), "Sounds/NPC_Killed_1 decoded");

    /* Male, variation 1: a fresh instance; the same variation again replaces it; other slots untouched. */
    CHECK(call_ok(1, 1, 1, 1.0f, 0.0f, 0.0f), "male variation 1 accepted");
    Sound first = original_player_hit_instances[1];
    CHECK(IsSoundValid(first) && IsSoundPlaying(first), "male variation 1: instance created and playing");
    CHECK(!IsSoundValid(original_player_hit_instances[0]) && !IsSoundValid(original_player_hit_instances[2]),
        "male variations 0 and 2: no instance");
    CHECK(call_ok(1, 1, 1, 0.5f, 0.0f, 0.25f), "male variation 1 again accepted");
    Sound second = original_player_hit_instances[1];
    CHECK(IsSoundValid(second) && IsSoundPlaying(second), "male variation 1: replacement instance playing");
    CHECK(second.stream.buffer != first.stream.buffer, "male variation 1: the replacement is a new instance (the old one was stopped and released)");
    CHECK(call_ok(1, 1, 2, 1.0f, 0.0f, 0.0f) && IsSoundPlaying(original_player_hit_instances[2]) &&
        IsSoundPlaying(original_player_hit_instances[1]), "male variation 2 does not stop variation 1");

    /* Female slots are separate from the male ones. */
    CHECK(call_ok(20, 1, 0, 1.0f, 0.0f, 0.35f) && IsSoundPlaying(original_female_hit_instances[0]) &&
        IsSoundPlaying(original_player_hit_instances[1]), "female variation 0 plays beside the male instances");

    /* Default voice: every call adds an overlapping instance; nothing is stopped. */
    size_t before = original_sound_instance_count;
    CHECK(call_ok(42, 317, 0, 0.9f, 0.0f, -0.1f) && call_ok(42, 317, 0, 0.9f, 0.0f, 0.05f), "default voice accepted twice");
    CHECK(original_sound_instance_count == before + 2, "default voice: two more live instances");
    CHECK(original_sound_instance_count >= 2 &&
        IsSoundPlaying(original_sound_instances[original_sound_instance_count - 1]) &&
        IsSoundPlaying(original_sound_instances[original_sound_instance_count - 2]), "default voice: both overlap");

    /* NPCHit1 replaces its previous instance; NPCDeath1 overlaps. */
    CHECK(call_ok(3, 1, 0, 0.8f, -0.2f, 0.03f), "NPCHit1 accepted");
    Sound hit = original_npc_hit_1_instance;
    CHECK(IsSoundValid(hit) && IsSoundPlaying(hit), "NPCHit1 instance playing");
    CHECK(call_ok(3, 1, 0, 0.8f, -0.2f, -0.04f) && original_npc_hit_1_instance.stream.buffer != hit.stream.buffer,
        "NPCHit1 again: replaced by a new instance");
    before = original_sound_instance_count;
    CHECK(call_ok(4, 1, 0, 0.8f, 0.0f, 0.0f) && original_sound_instance_count == before + 1, "NPCDeath1 adds an overlapping instance");

    /* A sound outside the checked backend is an error, not silence. */
    CHECK(!call_ok(20, 1, 3, 1.0f, 0.0f, 0.0f), "female variation 3 is rejected");
    CHECK(!call_ok(42, 318, 0, 1.0f, 0.0f, 0.0f), "trackable style 318 is rejected");

    lean_obj_res closed = terria_close();
    lean_dec(closed);
    printf("%s: %d failure(s)\n", failures ? "BACKEND WRAPPER TEST FAILED" : "BACKEND WRAPPER TEST PASSED", failures);
    return failures ? 1 : 0;
}
