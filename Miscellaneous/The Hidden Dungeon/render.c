/* usage: render <seed> <originX> <originZ> <out.ppm> [y_block]  -> 460x760 biome map like the server's */
#include <stdio.h>
#include <stdlib.h>
#include "generator.h"
#include "util.h"
#include "finders.h"

int main(int argc, char **argv)
{
    uint64_t seed = (uint64_t)_strtoi64(argv[1], NULL, 10);
    int ox = atoi(argv[2]) >> 2, oz = atoi(argv[3]) >> 2;
    int y = argc > 5 ? atoi(argv[5]) >> 2 : 16;
    unsigned char col[256][3];
    initBiomeColors(col);
    Generator g;
    setupGenerator(&g, MC_1_21_WD, 0);
    applySeed(&g, DIM_OVERWORLD, seed);
    /* approximate terrain: flood below sea level, shade by north-west slope */
    static float h[48 * 31], h2[48 * 31];
    SurfaceNoise sn;
    initSurfaceNoise(&sn, DIM_OVERWORLD, seed);
    mapApproxHeight(h, NULL, &g, &sn, ox - 1, oz - 1, 31, 48);
    FILE *f = fopen(argv[4], "wb");
    fprintf(f, "P6 460 760 255\n");
    for (int py = 0; py < 760; py++)
        for (int px = 0; px < 460; px++) {
            int c = (px - 2 + 16) / 16 - 1, r = (py - 15 + 16) / 16 - 1;
            int id = sampleBiomeNoise(&g.bn, NULL, ox + c, y, oz + r, NULL, 0);
            float e = h[(r + 1) * 31 + c + 1], d = e - h[r * 31 + c];
            int base = e < 62.5f ? river : id & 255;
            unsigned char rgb[3];
            for (int k = 0; k < 3; k++) {
                float v = col[base][k] * (1.0f + d * 0.05f);
                rgb[k] = v < 0 ? 0 : v > 255 ? 255 : (unsigned char)v;
            }
            fwrite(rgb, 1, 3, f);
        }
    fclose(f);
    return 0;
}
