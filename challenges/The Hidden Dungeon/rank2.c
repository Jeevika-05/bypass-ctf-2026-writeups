/* Full-template biome rank: W and B cells only (water ignored). Linux/gcc.
 * usage: rank2 <seed> <template.txt> <candidates.txt> */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "generator.h"

typedef struct { int x, z, mb, mw, nb, nw; } Res;
static int cmp(const void *a, const void *b) { const Res *p = a, *q = b; return (p->mb + p->mw) - (q->mb + q->mw); }

int main(int argc, char **argv)
{
    static char tpl[46][50], line[512];
    static Res res[200000];
    int TH = 0, n = 0;
    uint64_t seed = (uint64_t)strtoll(argv[1], NULL, 10);
    FILE *f = fopen(argv[2], "r");
    while (TH < 46 && fscanf(f, "%46s", tpl[TH]) == 1) TH++;
    fclose(f);
    int TW = (int)strlen(tpl[0]);
    f = fopen(argv[3], "r");
    while (fgets(line, sizeof line, f) && n < 200000)
        if (sscanf(line, "match origin x=%d z=%d", &res[n].x, &res[n].z) == 2) n++;
    fclose(f);
    Generator g;
    setupGenerator(&g, MC_1_21_WD, 0);
    applySeed(&g, DIM_OVERWORLD, seed);
    int i;
#pragma omp parallel for schedule(dynamic, 8)
    for (i = 0; i < n; i++) {
        Res *r = &res[i];
        for (int z = 0; z < TH; z++)
            for (int x = 0; x < TW; x++) {
                char t = tpl[z][x];
                if (t != 'B' && t != 'W') continue;
                int id = sampleBiomeNoise(&g.bn, NULL, (r->x >> 2) + x, 16, (r->z >> 2) + z, NULL, 0);
                if (t == 'B') { r->nb++; r->mb += id != badlands && id != eroded_badlands; }
                else { r->nw++; r->mw += id != wooded_badlands; }
            }
    }
    qsort(res, n, sizeof *res, cmp);
    printf("%d candidates\n", n);
    for (i = 0; i < 200 && i < n; i++)
        printf("miss B %d/%d W %d/%d  origin %d %d  spawner near %d %d\n", res[i].mb, res[i].nb, res[i].mw, res[i].nw,
               res[i].x, res[i].z, res[i].x + 57, res[i].z + 91);
    return 0;
}
