#include <time.h>
#include "../../native/desktop.c"

int main(int argc, char **argv) {
    if (argc != 2 || snprintf(original_content, sizeof(original_content), "%s", argv[1]) >= sizeof(original_content))
        return 2;
    SetTraceLogLevel(LOG_WARNING);
    InitAudioDevice();
    if (!IsAudioDeviceReady()) return 3;
    update_music(&skeletron_music, 0.01f, 103, 5726976, 6263880);
    bool valid = IsMusicValid(skeletron_music.stream);
    float length = valid ? GetMusicTimeLength(skeletron_music.stream) : 0;
    for (int step = 0; step < 28; ++step) {
        update_music(&skeletron_music, 0.01f, 103, 5726976, 6263880);
        nanosleep(&(struct timespec){ .tv_nsec = 12000000 }, NULL);
    }
    bool playing = valid && IsMusicStreamPlaying(skeletron_music.stream);
    float played = valid ? GetMusicTimePlayed(skeletron_music.stream) : 0;
    update_music(&skeletron_music, 0.0f, 103, 5726976, 6263880);
    bool stopped = valid && !IsMusicStreamPlaying(skeletron_music.stream);
    printf("valid=%d frames=%u seconds=%.4f playing=%d played=%.4f stopped=%d\n",
        valid, skeletron_music.stream.frameCount, length, playing, played, stopped);
    unload_boss_music(&skeletron_music);
    CloseAudioDevice();
    return valid && playing && stopped && length > 129 && length < 131 && played > 0 ? 0 : 1;
}
