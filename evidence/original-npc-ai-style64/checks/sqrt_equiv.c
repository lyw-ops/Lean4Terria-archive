// (float)sqrt((double)x) == sqrtf(x) for every binary32 x (NaN payloads aside): the double square root rounded to float is the
// correctly rounded float square root (53 >= 2*24+2). Exhaustive over all 2^32 bit patterns.
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
int main(void) {
  uint64_t bad = 0;
  for (uint64_t b = 0; b < (1ULL << 32); b++) {
    uint32_t u = (uint32_t)b; float x; memcpy(&x, &u, 4);
    float a = (float)sqrt((double)x), c = sqrtf(x);
    uint32_t ua, uc; memcpy(&ua, &a, 4); memcpy(&uc, &c, 4);
    if (ua != uc && !(isnan(a) && isnan(c))) { if (bad++ < 5) printf("diff %08x: %08x %08x\n", u, ua, uc); }
  }
  printf("float sqrt equivalence: %llu differing of 2^32\n", (unsigned long long)bad);
  return bad == 0 ? 0 : 1;
}
