/* Link-time stand-in for the application's native file encryption. The codec replays work on
   plaintext and never call it; if anything did, the process stops. */
#include <lean/lean.h>
lean_obj_res terria_player_crypt(uint8_t encrypt, b_lean_obj_arg key, b_lean_obj_arg input) { __builtin_trap(); }
