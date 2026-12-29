/* List large wooded-badlands blobs (4-block cells) in a seed. Linux/gcc.
 * usage: blobs <seed> <radius_blocks> <min_W_cells>
 * Scans 2048x2048-cell tiles (8192 blocks) with genBiomes scale 4, labels connected
 * components of {badlands, eroded_badlands, wooded_badlands}, prints those with
 * enough wooded_badlands cells and at least one badlands cell. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "generator.h"

#define T 2048

static int find(int *p, int a) { while (p[a] != a) { p[a] = p[p[a]]; a = p[a]; } return a; }

int main(int argc, char **argv)
{
    uint64_t seed = strtoull(argv[1], NULL, 10);
    if (argv[1][0] == '-') seed = (uint64_t)strtoll(argv[1], NULL, 10);
    int rad = atoi(argv[2]) / (T * 4) + 1, minw = atoi(argv[3]);
    Generator g;
    setupGenerator(&g, MC_1_21_WD, 0);
    applySeed(&g, DIM_OVERWORLD, seed);
    Range r = {4, 0, 0, T, T, 15, 1};
    int tz;
#pragma omp parallel for schedule(dynamic, 1)
    for (tz = -rad; tz < rad; tz++) {
        int *cache = malloc(sizeof(int) * T * T);
        int *par = malloc(sizeof(int) * T * T);
        int *nw = calloc(T * T, sizeof(int)), *nb = calloc(T * T, sizeof(int));
        int *x0 = malloc(sizeof(int) * T * T), *x1 = malloc(sizeof(int) * T * T);
        int *z0 = malloc(sizeof(int) * T * T), *z1 = malloc(sizeof(int) * T * T);
        Generator gl = g;
        for (int tx = -rad; tx < rad; tx++) {
            Range rr = r; rr.x = tx * T; rr.z = tz * T;
            genBiomes(&gl, cache, rr);
            for (int i = 0; i < T * T; i++) {
                int id = cache[i];
                par[i] = (id == badlands || id == eroded_badlands || id == wooded_badlands) ? i : -1;
                nw[i] = nb[i] = 0;
            }
            for (int z = 0; z < T; z++)
                for (int x = 0; x < T; x++) {
                    int i = z * T + x;
                    if (par[i] < 0) continue;
                    if (x > 0 && par[i - 1] >= 0) { int a = find(par, i), b = find(par, i - 1); if (a != b) par[a] = b; }
                    if (z > 0 && par[i - T] >= 0) { int a = find(par, i), b = find(par, i - T); if (a != b) par[a] = b; }
                }
            for (int i = 0; i < T * T; i++) {
                if (par[i] < 0) continue;
                int c = find(par, i);
                if (cache[i] == wooded_badlands) nw[c]++; else nb[c]++;
                int x = i % T, z = i / T;
                if (nw[c] + nb[c] == 1) { x0[c] = x1[c] = x; z0[c] = z1[c] = z; }
                else { if (x < x0[c]) x0[c] = x; if (x > x1[c]) x1[c] = x; if (z < z0[c]) z0[c] = z; if (z > z1[c]) z1[c] = z; }
            }
            for (int i = 0; i < T * T; i++)
                if (par[i] == i && nw[i] >= minw && nb[i] > 0)
#pragma omp critical
                {
                    printf("blob W=%d B=%d bbox quart x[%d,%d] z[%d,%d] blocks x[%d,%d] z[%d,%d]\n", nw[i], nb[i],
                           tx * T + x0[i], tx * T + x1[i], tz * T + z0[i], tz * T + z1[i],
                           (tx * T + x0[i]) * 4, (tx * T + x1[i]) * 4, (tz * T + z0[i]) * 4, (tz * T + z1[i]) * 4);
                    fflush(stdout);
                }
        }
        free(cache); free(par); free(nw); free(nb); free(x0); free(x1); free(z0); free(z1);
    }
    return 0;
}
