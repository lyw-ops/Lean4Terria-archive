#include <stdatomic.h>
#include "../../native/desktop.c"

extern void lean_initialize_runtime_module(void);
static atomic_uint dungeon_signal, skeletron_signal, mixed_signal, stream_calls, mixed_calls;

static void countSignal(void *buffer, unsigned frames, atomic_uint *counter) {
    const float *samples = buffer;
    for (unsigned i = 0; i < 2 * frames; ++i) {
        if (fabsf(samples[i]) > 0.001f) {
            atomic_fetch_add(counter, 1);
            return;
        }
    }
}

static void dungeonSignal(void *buffer, unsigned frames) {
    atomic_fetch_add(&stream_calls, 1);
    countSignal(buffer, frames, &dungeon_signal);
}

static void skeletronSignal(void *buffer, unsigned frames) {
    countSignal(buffer, frames, &skeletron_signal);
}

static void mixedSignal(void *buffer, unsigned frames) {
    atomic_fetch_add(&mixed_calls, 1);
    countSignal(buffer, frames, &mixed_signal);
}

static void mix(bool dungeon_playing, float dungeon_gain, bool skeletron_playing, float skeletron_gain) {
    lean_dec(terria_dungeon_music(dungeon_playing, dungeon_gain, skeletron_playing, skeletron_gain));
}

static void advance(bool lt, float lg, bool rt, float rg) {
    const struct timespec step = {.tv_nsec = 12000000};
    for (int i = 0; i < 76; ++i) {
        mix(lt, lg, rt, rg);
        nanosleep(&step, NULL);
    }
}

int main(int argc, char **argv) {
    if (argc != 2 || (size_t)snprintf(original_content, sizeof(original_content), "%s", argv[1]) >= sizeof(original_content))
        return 2;
    lean_initialize_runtime_module();
    SetTraceLogLevel(LOG_WARNING);
    InitAudioDevice();
    if (!IsAudioDeviceReady()) return 3;
    AttachAudioMixedProcessor(mixedSignal);
    mix(true, 0, false, 0);
    if (!IsMusicValid(dungeon_music.stream) || !IsMusicStreamPlaying(dungeon_music.stream) ||
        IsMusicValid(skeletron_music.stream)) return 4;
    AttachAudioStreamProcessor(dungeon_music.stream.stream, dungeonSignal);
    advance(true, 0.2f, false, 0);
    mix(true, 0.2f, true, 0);
    if (!IsMusicValid(skeletron_music.stream) || !IsMusicStreamPlaying(skeletron_music.stream)) return 5;
    AttachAudioStreamProcessor(skeletron_music.stream.stream, skeletronSignal);
    advance(true, 0.2f, true, 0.2f);
    float dungeon_at_overlap = GetMusicTimePlayed(dungeon_music.stream);
    float boss_at_overlap = GetMusicTimePlayed(skeletron_music.stream);
    unsigned dungeon_callbacks = atomic_load(&dungeon_signal);
    unsigned skeletron_callbacks = atomic_load(&skeletron_signal);
    mix(false, 0, true, 0.2f);
    if (IsMusicStreamPlaying(dungeon_music.stream) || !IsMusicStreamPlaying(skeletron_music.stream)) return 6;
    advance(true, 0.2f, true, 0.2f);
    float dungeon_after_restart = GetMusicTimePlayed(dungeon_music.stream);
    mix(true, 0.2f, false, 0);
    bool return_to_dungeon = IsMusicStreamPlaying(dungeon_music.stream) && !IsMusicStreamPlaying(skeletron_music.stream);
    printf("Dungeon frames %u; Skeletron frames %u; overlapped at %.3fs / %.3fs; audio callbacks %u / %u; Dungeon restarted at %.3fs\n",
        dungeon_music.stream.frameCount, skeletron_music.stream.frameCount, dungeon_at_overlap,
        boss_at_overlap, dungeon_callbacks, skeletron_callbacks, dungeon_after_restart);
    printf("callback calls %u stream / %u mixed; mixed signal callbacks %u\n",
        atomic_load(&stream_calls), atomic_load(&mixed_calls), atomic_load(&mixed_signal));
    DetachAudioMixedProcessor(mixedSignal);
    bool ok = dungeon_music.stream.frameCount == 4441472 && skeletron_music.stream.frameCount == 5726976 &&
        dungeon_at_overlap > 0.5f && boss_at_overlap > 0 && dungeon_callbacks > 0 && skeletron_callbacks > 0 &&
        atomic_load(&mixed_signal) > 0 && return_to_dungeon && dungeon_after_restart > 0 && dungeon_after_restart < dungeon_at_overlap;
    DetachAudioStreamProcessor(dungeon_music.stream.stream, dungeonSignal);
    DetachAudioStreamProcessor(skeletron_music.stream.stream, skeletronSignal);
    unload_boss_music(&dungeon_music);
    unload_boss_music(&skeletron_music);
    CloseAudioDevice();
    return ok ? 0 : 1;
}
