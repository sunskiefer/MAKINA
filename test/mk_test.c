/* Differential test driver: plays a scenario file through one translated machine and writes the blocks.
   scenario: u32 type, track, blocks, efx; then per block: u32 trig, 8 words, 4 x 32 input words. */
#include <stdio.h>
#include <stdlib.h>
#include "../src/machines/machines.h"
int main(int argc, char **argv) {
  FILE *f = fopen(argv[1], "rb"), *o = fopen(argv[2], "wb"); u32 h[4];
  fread(h, 4, 4, f); MKInst m; mk_open(&m); mk_load(&m, (int)h[0], (int)h[1]);
  for (u32 b = 0; b < h[2]; b++) {
    u32 t, w[8], in[4][32]; fread(&t, 4, 1, f); fread(w, 4, 8, f); fread(in, 4, 128, f);
    for (int k = 0; k < 8; k++) m.c.y[MK_R6 + 1 + k] = w[k];
    if (h[3]) { for (int i = 0; i < 32; i++) { mk_in(&m, 0)[i] = in[0][i]; mk_in(&m, 1)[i] = in[1][i]; mk_in(&m, 2)[i] = in[2][i]; mk_out(&m)[i] = in[3][i]; } }
    if (t) mk_call(&m, MK_TRIG);
    mk_call(&m, MK_RENDER);
    fwrite(mk_out(&m), 4, 32, o);
  }
  fclose(o); return 0;
}
