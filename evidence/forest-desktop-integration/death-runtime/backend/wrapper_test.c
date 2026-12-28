/* Real-backend check of the hurt / NPC sound wrapper: this translation unit includes the actual
   native/desktop.c, opens the real window and audio device (master volume 0: nothing is audible),
   loads the sounds from the read-only installed Content and calls terria_original_tile_hit_sound
   exactly as OriginalDesktop.lean does. It inspects the wrapper's own instance variables.
   It does not prove what a person hears; it proves which device operations the wrapper performs. */
#include <stdio.h>
#include <string.h>
#include "raylib.h"

/* Device operations of the wrapper, in order, by alias identity. A freed alias's buffer address can
   be reused by the next one (the first attempt compared addresses and was wrong: run-attempt1-…),
   so every LoadSoundAlias gets its own sequence number, kept while the alias is alive. */
enum { op_capacity = 256 };
static struct { const char *op; int id; } ops[op_capacity];
static int op_count = 0, next_alias = 1;
static struct { void *buffer; int id; } live[op_capacity];
static int live_count = 0;
static int alias_id(Sound sound) {
    for (int i = 0; i < live_count; ++i) if (live[i].buffer == (void *)sound.stream.buffer) return live[i].id;
    return 0; /* 0: a base sound, not an alias */
}
static void note(const char *op, int id) { if (op_count < op_capacity) { ops[op_count].op = op; ops[op_count].id = id; ++op_count; } }
static Sound traced_load(Sound source) {
    Sound alias = LoadSoundAlias(source);
    if (alias.stream.buffer && live_count < op_capacity) { live[live_count].buffer = alias.stream.buffer; live[live_count].id = next_alias++; ++live_count; }
    note("load", alias_id(alias));
    return alias;
}
static void traced_unload(Sound alias) {
    int id = alias_id(alias);
    note("unload", id);
    for (int i = 0; i < live_count; ++i) if (live[i].id == id) { live[i] = live[--live_count]; break; }
    UnloadSoundAlias(alias);
}
static void traced_stop(Sound sound) { note("stop", alias_id(sound)); StopSound(sound); }
static void traced_play(Sound sound) { note("play", alias_id(sound)); PlaySound(sound); }
#define LoadSoundAlias traced_load
#define UnloadSoundAlias traced_unload
#define StopSound traced_stop
#define PlaySound traced_play
#include "../../../../native/desktop.c"
#undef LoadSoundAlias
#undef UnloadSoundAlias
#undef StopSound
#undef PlaySound

/* The operations since `from` must be exactly `expected` (a string like "stop 1,unload 1,load 2,play 2"). */
static int ops_are(int from, const char *expected) {
    char text[1024] = "";
    for (int i = from; i < op_count; ++i) {
        char one[64];
        snprintf(one, sizeof one, "%s%s %d", i > from ? "," : "", ops[i].op, ops[i].id);
        strncat(text, one, sizeof text - strlen(text) - 1);
    }
    int same = !strcmp(text, expected);
    if (!same) printf("     operations: [%s], expected [%s]\n", text, expected);
    return same;
}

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
    for (int v = 0; v < 3; ++v) CHECK(IsSoundValid(original_zombie[v]), "Sounds/Zombie_N decoded");
    CHECK(IsSoundValid(sounds[player_death_sound]), "Sounds/Player_Killed decoded");

    /* Male, variation 1: a fresh instance; the same variation again replaces it; other slots untouched. */
    int mark = op_count;
    CHECK(call_ok(1, 1, 1, 1.0f, 0.0f, 0.0f), "male variation 1 accepted");
    CHECK(ops_are(mark, "load 1,play 1"), "male variation 1, empty slot: one new instance, played, nothing stopped");
    CHECK(IsSoundPlaying(original_player_hit_instances[1]), "male variation 1: the slot's instance is playing");
    CHECK(!IsSoundValid(original_player_hit_instances[0]) && !IsSoundValid(original_player_hit_instances[2]),
        "male variations 0 and 2: no instance");
    mark = op_count;
    CHECK(call_ok(1, 1, 1, 0.5f, 0.0f, 0.25f), "male variation 1 again accepted");
    CHECK(ops_are(mark, "stop 1,unload 1,load 2,play 2"), "male variation 1 again: the slot's old instance is stopped and released, a new one played");
    mark = op_count;
    CHECK(call_ok(1, 1, 2, 1.0f, 0.0f, 0.0f), "male variation 2 accepted");
    CHECK(ops_are(mark, "load 3,play 3") && IsSoundPlaying(original_player_hit_instances[1]), "male variation 2 does not touch variation 1's instance");

    /* Female slots are separate from the male ones. */
    mark = op_count;
    CHECK(call_ok(20, 1, 1, 1.0f, 0.0f, 0.35f), "female variation 1 accepted");
    CHECK(ops_are(mark, "load 4,play 4") && IsSoundPlaying(original_player_hit_instances[1]), "female variation 1 does not stop the male instance of variation 1");

    /* Default voice: every call adds an overlapping instance; nothing is stopped. */
    size_t before = original_sound_instance_count;
    mark = op_count;
    CHECK(call_ok(42, 317, 0, 0.9f, 0.0f, -0.1f) && call_ok(42, 317, 0, 0.9f, 0.0f, 0.05f), "default voice accepted twice");
    CHECK(ops_are(mark, "load 5,play 5,load 6,play 6"), "default voice twice: two new instances, no stop");
    CHECK(original_sound_instance_count == before + 2 &&
        IsSoundPlaying(original_sound_instances[original_sound_instance_count - 1]) &&
        IsSoundPlaying(original_sound_instances[original_sound_instance_count - 2]), "default voice: both instances overlap");

    /* NPCHit (any style, loaded on first use) replaces its previous instance of that style;
       NPCKilled overlaps. */
    mark = op_count;
    CHECK(call_ok(3, 1, 0, 0.8f, -0.2f, 0.03f) && call_ok(3, 1, 0, 0.8f, -0.2f, -0.04f), "NPCHit1 accepted twice");
    CHECK(original_npc_hit_tried[1] && IsSoundValid(original_npc_hit[1]), "Sounds/NPC_Hit_1 loaded on first use");
    CHECK(ops_are(mark, "load 7,play 7,stop 7,unload 7,load 8,play 8"), "NPCHit1 twice: the second stops and releases the first");
    mark = op_count;
    CHECK(call_ok(3, 2, 0, 0.8f, 0.1f, 0.0f), "NPCHit2 accepted");
    CHECK(ops_are(mark, "load 9,play 9") && IsSoundPlaying(original_npc_hit_instance[1]), "NPCHit2 has its own slot and does not stop NPCHit1");
    mark = op_count;
    CHECK(call_ok(4, 1, 0, 0.8f, 0.0f, 0.0f) && call_ok(4, 1, 0, 0.8f, 0.0f, 0.0f), "NPCDeath1 accepted twice");
    CHECK(ops_are(mark, "load 10,play 10,load 11,play 11"), "NPCDeath1: two overlapping instances, nothing stopped");

    /* Player_Killed (type 5) replaces its previous instance; the zombie groan (type 14) overlaps. */
    mark = op_count;
    CHECK(call_ok(5, 1, 0, 0.9f, -0.1f, 0.0f) && call_ok(5, 1, 0, 0.9f, -0.1f, 0.0f), "Player_Killed accepted twice");
    CHECK(ops_are(mark, "load 12,play 12,stop 12,unload 12,load 13,play 13"), "Player_Killed twice: the second stops the first");
    mark = op_count;
    CHECK(call_ok(14, 1, 2, 0.4f, 0.3f, 0.0f) && call_ok(14, 1, 2, 0.4f, 0.3f, 0.0f), "Zombie_2 accepted twice");
    CHECK(ops_are(mark, "load 14,play 14,load 15,play 15"), "Zombie groans overlap");

    /* A sound outside the checked backend is an error, not silence. */
    CHECK(!call_ok(20, 1, 3, 1.0f, 0.0f, 0.0f), "female variation 3 is rejected");
    CHECK(!call_ok(42, 318, 0, 1.0f, 0.0f, 0.0f), "trackable style 318 is rejected");

    lean_obj_res closed = terria_close();
    lean_dec(closed);
    printf("%s: %d failure(s)\n", failures ? "BACKEND WRAPPER TEST FAILED" : "BACKEND WRAPPER TEST PASSED", failures);
    return failures ? 1 : 0;
}
