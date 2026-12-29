/* Locate a classified map fragment in a seed, in all 8 orientations (cubiomes, MSVC /openmp).
 * usage: find8 <seed> <template.txt> <rare_biome_id> <max_radius_blocks>
 * Orientation bits: 1 = template x mirrored, 2 = template z mirrored, 4 = transposed. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "generator.h"

#define TW 47
#define TH 28
#define TILE 512
#define PAD 64
#define SIDE (TILE + 2 * PAD)

typedef struct { int x, z, id; } Cell;
static Cell all[8][TW * TH], rare[8][TW * TH];
static int nall, nrare, best = 1 << 30;
static Generator g;

static int biome(int x, int z) { return sampleBiomeNoise(&g.bn, NULL, x, 16, z, NULL, 0); }

static int miss(const Cell *c, int ox, int oz, int n, int lim)
{
    int m = 0;
    for (int i = 0; i < n && m <= lim; i++)
        m += biome(ox + c[i].x, oz + c[i].z) != c[i].id;
    return m;
}

static void tile(int tx, int tz, int rid)
{
    char *seen = calloc(8, SIDE * SIDE);
    for (int z = 0; z < TILE; z += 4)
        for (int x = 0; x < TILE; x += 4) {
            int hx = tx * TILE + x, hz = tz * TILE + z;
            if (biome(hx, hz) != rid) continue;
            for (int o = 0; o < 8; o++)
                for (int i = 0; i < nrare; i++) {
                    int sx = x - rare[o][i].x + PAD, sz = z - rare[o][i].z + PAD;
                    char *s = &seen[(size_t)o * SIDE * SIDE + sz * SIDE + sx];
                    if (*s) continue;
                    *s = 1;
                    int ox = hx - rare[o][i].x, oz = hz - rare[o][i].z;
                    if (miss(all[o], ox, oz, 24, 4) > 4) continue;
                    if (miss(all[o], ox, oz, 120, 18) > 18) continue;
                    int lim = nall * 12 / 100;
                    int m = miss(all[o], ox, oz, nall, lim);
                    if (m > lim) continue;
#pragma omp critical
                    if (m <= best + 25) {
                        if (m < best) best = m;
                        printf("match orient=%d q=%d,%d miss=%d/%d\n", o, ox, oz, m, nall);
                        fflush(stdout);
                    }
                }
        }
    free(seen);
}

int main(int argc, char **argv)
{
    static int tpl[TH][TW];
    if (argc < 5) return 1;
    FILE *f = fopen(argv[2], "r");
    for (int z = 0; z < TH; z++)
        for (int x = 0; x < TW; x++)
            if (fscanf(f, "%d", &tpl[z][x]) != 1) return 2;
    fclose(f);
    int rid = atoi(argv[3]);
    for (int i = 0; i < TW * TH; i++) {     /* 521 is coprime to 47*28: spreads the anchors */
        int k = (i * 521) % (TW * TH), x = k % TW, z = k / TW, id = tpl[z][x];
        int use = id == 185 || id == 1 || id == 4 || id == 16 || id == 7;
        if (!use) continue;
        for (int o = 0; o < 8; o++) {
            int a = (o & 1) ? TW - 1 - x : x, b = (o & 2) ? TH - 1 - z : z;
            Cell c = {(o & 4) ? b : a, (o & 4) ? a : b, id};
            all[o][nall] = c;
            if (id == rid) rare[o][nrare] = c;
        }
        nall++;
        nrare += id == rid;
    }
    setupGenerator(&g, MC_1_21_WD, 0);
    applySeed(&g, DIM_OVERWORLD, (uint64_t)_strtoi64(argv[1], NULL, 10));
    printf("%d constraint cells, %d rare cells\n", nall, nrare);
    int rad = atoi(argv[4]) / (TILE * 4);
    if (rad < 1) rad = 1;
    for (int lo = 0; lo < rad; lo += 4) {
        int hi = lo + 4, tz;
#pragma omp parallel for schedule(dynamic, 1)
        for (tz = -hi; tz < hi; tz++)
            for (int tx = -hi; tx < hi; tx++)
                if (!(tx >= -lo && tx < lo && tz >= -lo && tz < lo))
                    tile(tx, tz, rid);
        printf("radius %d blocks done, best miss=%d\n", hi * TILE * 4, best);
        fflush(stdout);
        if (best <= nall * 3 / 100) break;
    }
    return 0;
}
