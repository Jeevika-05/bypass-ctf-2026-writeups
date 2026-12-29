/* Find where the map fragment occurs in a seed's overworld (cubiomes).
 * usage: search <seed> <template.txt> <max_radius_blocks>
 * The server draws a terrain view: land below sea level is painted as water,
 * so each cell is predicted from both the biome and the approximate height.
 * Tiles are visited from spawn outwards in square rings.                     */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "generator.h"

#define MD 46                         /* largest template side */
#define TILE 64                       /* quarts (256 blocks) */
#define WW (TILE + MD + 4)
#define WH (TILE + MD + 4)
#define SEA 62.5

static char tpl[MD][MD + 4];
static int TW, TH;
static Generator g;

typedef struct { int n; int x[MD * MD], z[MD * MD]; char t[MD * MD]; } Cells;
static Cells all, eB, eW;             /* all usable cells; even B / W cells */
static int nB, best = 1 << 30, searched;

static char predict(int x, int z)     /* quart coordinates -> W, B, R or . */
{
    int64_t np[6];
    int id = sampleBiomeNoise(&g.bn, np, x, 16, z, NULL, 0);
    double height = np[NP_DEPTH] / 76.0 + 65.79;    /* np sampled at y=64 */
    if (height < SEA) return 'R';
    switch (id) {
    case badlands: case eroded_badlands: return 'B';
    case wooded_badlands: return 'W';
    default: return '.';
    }
}

static char at(char *win, int ox, int oz, int x, int z)     /* cached */
{
    char *p = &win[z * WW + x];
    if (!*p) *p = predict(ox + x, oz + z);
    return *p;
}

static int count(char *win, int ox, int oz, int x0, int z0, const Cells *c, int lim)
{
    int m = 0;
    for (int i = 0; i < c->n && m <= lim; i++)
        m += at(win, ox, oz, x0 + c->x[i], z0 + c->z[i]) != c->t[i];
    return m;
}

static void add(Cells *c, int x, int z, char t)
{
    c->x[c->n] = x; c->z[c->n] = z; c->t[c->n] = t; c->n++;
}

static void tile(int tx, int tz)
{
    char win[WW * WH];
    int ox = tx * TILE, oz = tz * TILE, b = 0, w = 0;
    memset(win, 0, sizeof win);
    for (int z = 4; z < WH && !(b && w); z += 7)
        for (int x = 4; x < WW && !(b && w); x += 7) {
            char c = at(win, ox, oz, x, z);
            b |= c == 'B';
            w |= c == 'W';
        }
    if (!(b && w)) return;
#pragma omp atomic
    searched++;
    for (int az = 0; az < TILE; az += 2)
        for (int ax = 0; ax < TILE; ax += 2) {
            if (count(win, ox, oz, ax, az, &eB, eB.n / 3) > eB.n / 3) continue;
            if (count(win, ox, oz, ax, az, &eW, eW.n / 4) > eW.n / 4) continue;
            for (int dz = 0; dz < 2; dz++)
                for (int dx = 0; dx < 2; dx++) {
                    int x0 = ax + dx, z0 = az + dz, lim = all.n * 15 / 100;
                    int m = count(win, ox, oz, x0, z0, &all, lim);
                    if (m > lim) continue;
#pragma omp critical
                    if (m <= best + 10) {
                        if (m < best) best = m;
                        printf("match origin x=%d z=%d  miss=%d/%d  -> spawner near x=%d z=%d\n",
                               (ox + x0) * 4, (oz + z0) * 4, m, all.n,
                               (ox + x0) * 4 + 57, (oz + z0) * 4 + 91);
                        fflush(stdout);
                    }
                }
        }
}

int main(int argc, char **argv)
{
    if (argc < 4) return 1;
    uint64_t seed = (uint64_t)_strtoi64(argv[1], NULL, 10);
    FILE *f = fopen(argv[2], "r");
    while (TH < MD && fscanf(f, "%46s", tpl[TH]) == 1) TH++;
    fclose(f);
    if (!TH) return 2;
    TW = (int)strlen(tpl[0]);
    int rad = atoi(argv[3]) / (TILE * 4);
    for (int i = 0; i < TW * TH; i++) {
        int k = (i * 521) % (TW * TH), x = k % TW, z = k / TW;
        char t = tpl[z][x];
        if (t == '?') continue;
        add(&all, x, z, t);
        nB += t == 'B';
        if (!(x & 1) && !(z & 1) && t != 'R') add(t == 'B' ? &eB : &eW, x, z, t);
    }
    setupGenerator(&g, MC_1_21_WD, 0);
    applySeed(&g, DIM_OVERWORLD, seed);
    printf("%d usable cells (%d orange)\n", all.n, nB);

    for (int lo = 0; lo < rad; lo += 32) {
        int hi = lo + 32, tz;
#pragma omp parallel for schedule(dynamic, 1)
        for (tz = -hi; tz < hi; tz++)
            for (int tx = -hi; tx < hi; tx++)
                if (!(tx >= -lo && tx < lo && tz >= -lo && tz < lo))
                    tile(tx, tz);
        printf("radius %d blocks done, best miss=%d, tiles searched=%d\n",
               hi * TILE * 4, best, searched);
        fflush(stdout);
    }
    return 0;
}
