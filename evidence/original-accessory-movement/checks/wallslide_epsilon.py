"""Equivalence proof for accessory-movement mutant `wallslide-epsilon` (0x3727C5AC -> 0x3727C5AD in
`(-g + eps) * gd`): for EVERY float32 g in [0.0625, 1) the two sums are bit-identical. Exhaustive, in C (float32
arithmetic, FLT_EVAL_METHOD 0 on arm64). gd = +-1 multiplies exactly, so the sum decides. Exit 0 = proved."""
import os, subprocess, sys, tempfile
C = r'''
#include <stdio.h>
#include <string.h>
#include <stdint.h>
static float f(uint32_t b){float x; memcpy(&x,&b,4); return x;}
static uint32_t u(float x){uint32_t b; memcpy(&b,&x,4); return b;}
int main(void){
  float e0=f(0x3727C5ACu), e1=f(0x3727C5ADu); volatile float g; unsigned long n=0, diff=0;
  for(uint32_t b=u(0.0625f); b<u(1.0f); b++){ g=f(b); float a=-g+e0, c=-g+e1; n++; if(u(a)!=u(c)) diff++; }
  printf("checked %lu float32 g in [0.0625,1): %lu differences\n", n, diff); return diff?1:0; }
'''
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "c.c"), "w").write(C)
    subprocess.run(["/usr/bin/clang", "-O2", "-ffp-contract=off", "-o", os.path.join(d, "c"), os.path.join(d, "c.c")], check=True)
    sys.exit(subprocess.run([os.path.join(d, "c")]).returncode)
