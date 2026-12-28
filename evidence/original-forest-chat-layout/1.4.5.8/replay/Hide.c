#include <raylib.h>
#include <lean/lean.h>
lean_obj_res test_hide_chat_window(void) {
  SetConfigFlags(FLAG_WINDOW_HIDDEN);
  return lean_io_result_mk_ok(lean_box(0));
}
