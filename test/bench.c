/* Host timing of the engine (a rough guide only: the Force is measured with the framework's tools/bench.sh). */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "engine.h"
#include "mk.h"
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
int main(void)
{
    const mpc_engine_t *E = mpc_engine(); int16_t o[256]; char b[16];
    for (int kit = 0; kit < 16; kit += 5) {
        void *I = E->create(NULL); Mk *x = I; double worst = 0, sum = 0; int n = 0;
        snprintf(b, sizeof b, "%d", kit); E->set_param(I, "kit", b);
        for (int t = 0; t < 16; t++) for (int i = 0; i < 16; i += 2) x->p.pats[0].t[t].s[i].on = 1;   /* every track trigged on every 8th */
        E->set_param(I, "play", "1");
        for (int k = 0; k < 3000; k++) { double a = now(), d; E->render(I, o, 128); d = now() - a; if (k > 50) { sum += d; n++; if (d > worst) worst = d; } }
        printf("kit %2d: all 16 tracks playing: average %.0f us, worst %.0f us per 128-frame block (the block lasts 2902 us)\n", kit + 1, sum / n, worst);
        E->destroy(I);
    }
    return 0;
}
