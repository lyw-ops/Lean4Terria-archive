// The Faeling uses only comparisons of the centre tile with 40 and with maxTiles - 40 (>= 0 for any real world: maxTiles >= 40).
// For those, `(int)v >> 4` (ToTileCoordinates) and `(int)v / 16` (the glow code) decide identically: they differ only for negative v,
// where both are below every threshold T >= 0. Exhaustive over all int32 for T in {40, 160, 4160, 8360}.
#include <stdint.h>
#include <stdio.h>
int main(void) {
  static const int T[] = {40, 160, 4160, 8360};
  uint64_t bad = 0;
  for (int64_t v = INT32_MIN; v <= INT32_MAX; v++) {
    int32_t s = (int32_t)v >> 4, d = (int32_t)v / 16;
    for (int k = 0; k < 4; k++)
      if ((s < T[k]) != (d < T[k]) || (s > T[k]) != (d > T[k])) { if (bad++ < 5) printf("diff v=%lld T=%d\n", (long long)v, T[k]); }
  }
  printf("shr/div threshold equivalence: %llu differing\n", (unsigned long long)bad);
  return bad == 0 ? 0 : 1;
}
