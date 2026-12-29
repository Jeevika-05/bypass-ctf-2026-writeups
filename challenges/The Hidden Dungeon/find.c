/* Locate a classified map fragment in a seed (cubiomes, MSVC /openmp).
 * usage: find <seed> <template.txt> <rare_biome_id> <max_radius_blocks>
 * Scans outwards for the rare biome every 16 blocks, then tests every origin that would
 * put one of the template's rare cells on that hit. Prints origins (quart cell 0,0). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "generator.h"

#define TW 47
#define TH 28
#define TILE 512
#define PAD 64
#define SIDE (TILE + 2 * PAD)

static int tpl[TH][TW];
typedef struct { int x, z, id; } Cell;
static Cell all[TW * TH], rare[TW * TH];
static int nall, nrare, best = 1 << 30;
static Generator g;

static int biome(int x, int z) { return sampleBiomeNoise(&g.bn, NULL, x, 16, z, NULL, 0); }

static int miss(int ox, int oz, int n, int lim)
{
    int m = 0;
    for (int i = 0; i < n && m <= lim; i++)
        m += biome(ox + all[i].x, oz + all[i].z) != all[i].id;
    return m;
}

static void tile(int tx, int tz, int rid)
{
    char *seen = calloc(SIDE, SIDE);
    for (int z = 0; z < TILE; z += 4)
        for (int x = 0; x < TILE; x += 4) {
            int hx = tx * TILE + x, hz = tz * TILE + z;
            if (biome(hx, hz) != rid) continue;
            for (int i = 0; i < nrare; i++) {
                int sx = x - rare[i].x + PAD, sz = z - rare[i].z + PAD;
                if (seen[sz * SIDE + sx]) continue;
                seen[sz * SIDE + sx] = 1;
                int ox = hx - rare[i].x, oz = hz - rare[i].z;
                if (miss(ox, oz, 24, 4) > 4) continue;
                if (miss(ox, oz, 120, 18) > 18) continue;
                int lim = nall * 12 / 100;
                int m = miss(ox, oz, nall, lim);
                if (m > lim) continue;
#pragma omp critical
                if (m <= best + 25) {
                    if (m < best) best = m;
                    printf("match q=%d,%d miss=%d/%d -> dungeon near x=%d z=%d\n", ox, oz, m, nall, ox * 4 + 95, oz * 4 + 55);
                    fflush(stdout);
                }
            }
        }
    free(seen);
}

int main(int argc, char **argv)
{
    if (argc < 5) return 1;
    FILE *f = fopen(argv[2], "r");
    for (int z = 0; z < TH; z++)
        for (int x = 0; x < TW; x++)
            if (fscanf(f, "%d", &tpl[z][x]) != 1) return 2;
    fclose(f);
    int rid = atoi(argv[3]);
    for (int i = 0; i < TW * TH; i++) {     /* 521 is coprime to 47*28: spreads the anchors */
        int k = (i * 521) % (TW * TH), x = k % TW, z = k / TW, id = tpl[z][x];
        Cell c = {x, z, id};
        if (id == 185 || id == 1 || id == 4 || id == 16 || id == 7) all[nall++] = c;
        if (id == rid) rare[nrare++] = c;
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
