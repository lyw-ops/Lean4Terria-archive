#include "desktop.c"
#include <assert.h>
extern void lean_initialize_runtime_module(void);


int main(int argc, char **argv) {
    assert(argc == 2);
    lean_initialize_runtime_module();
    assert(strlen(argv[1]) < sizeof(original_content));
    strcpy(original_content, argv[1]);
    assert(open_cabinet_library());
    SetTraceLogLevel(LOG_WARNING);
    InitAudioDevice();
    assert(IsAudioDeviceReady());
    Sound *splash = &sounds[bucket_splash_sound];
    *splash = load_original_sound("Splash_1");
    assert(IsSoundValid(*splash));
    SetMasterVolume(0.0f);
    assert(!bucket_splash_ready());
    SetMasterVolume(0.01f);
    assert(bucket_splash_ready());
    lean_dec(terria_bucket_splash(0.03, 0.9, -0.1));
    assert(IsSoundPlaying(*splash));
    assert(!bucket_splash_ready());
    StopSound(*splash);
    assert(bucket_splash_ready());
    printf("Loaded and played the original Splash_1 XNB (%u frames). Muted and in-progress states block another roll.\n",
           splash->frameCount);
    UnloadSound(*splash);
    CloseAudioDevice();
}
