#include <stdatomic.h>
#include "../../native/desktop.c"

extern void lean_initialize_runtime_module(void);
static atomic_uint audible;

static void countSignal(void *buffer, unsigned frames) {
    const float *samples = buffer;
    for (unsigned i = 0; i < frames * 2; ++i) {
        if (fabsf(samples[i]) > 0.001f) {
            atomic_fetch_add(&audible, 1);
            return;
        }
    }
}

int main(int argc, char **argv) {
    if (argc != 2 || (size_t)snprintf(original_content, sizeof(original_content), "%s", argv[1]) >= sizeof(original_content))
        return 2;
    lean_initialize_runtime_module();
    SetTraceLogLevel(LOG_WARNING);
    InitAudioDevice();
    if (!IsAudioDeviceReady()) return 3;
    AttachAudioMixedProcessor(countSignal);
    struct { const char *name; lean_obj_res (*play)(uint8_t); BossMusic *stream; unsigned frames; } cases[] = {
        {"Boss 2", terria_wall_music, &wall_music, 2576384},
        {"The Twins", terria_twins_music, &twins_music, 5723264},
        {"The Destroyer", terria_destroyer_music, &destroyer_music, 5489408},
        {"Skeletron Prime", terria_prime_music, &prime_music, 5118464},
        {"Plantera", terria_plantera_music, &plantera_music, 3386880},
        {"Boss 4", terria_golem_music, &golem_music, 3880832},
        {"Lihzahrd", terria_temple_music, &temple_music, 4293504}
    };
    bool ok = true;
    const struct timespec step = {.tv_nsec = 12000000};
    for (unsigned c = 0; c < sizeof(cases) / sizeof(cases[0]); ++c) {
        atomic_store(&audible, 0);
        for (unsigned i = 0; i < 60; ++i) {
            lean_dec(cases[c].play(true));
            nanosleep(&step, NULL);
        }
        const Music stream = cases[c].stream->stream;
        const unsigned audible_frames = atomic_load(&audible);
        printf("%s: %u frames, %u callbacks with signal\n", cases[c].name, stream.frameCount, audible_frames);
        ok &= IsMusicStreamPlaying(stream) && stream.frameCount == cases[c].frames && audible_frames > 0;
        lean_dec(cases[c].play(false));
        unload_boss_music(cases[c].stream);
    }
    DetachAudioMixedProcessor(countSignal);
    CloseAudioDevice();
    return ok ? 0 : 1;
}
