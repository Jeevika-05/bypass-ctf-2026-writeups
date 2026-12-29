/* Re-score candidate locations against the whole fragment.
 * usage: rank <seed> <template.txt> <candidates.txt>                        */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "generator.h"

typedef struct { int x, z, mb, mw, mr, total; double auc; } Res;
static int cmp(const void *a, const void *b) { double d = ((const Res *)b)->auc - ((const Res *)a)->auc; return d > 0 ? 1 : d < 0 ? -1 : 0; }

int main(int argc, char **argv)
{
    static char tpl[46][50], line[512];
    static Res res[200000];
    int TH = 0, n = 0;
    uint64_t seed = (uint64_t)_strtoi64(argv[1], NULL, 10);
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
        double wat[1288], land[1288];
        int nw = 0, nl = 0;
        for (int z = 0; z < TH; z++)
            for (int x = 0; x < TW; x++) {
                char t = tpl[z][x];
                if (t == '?') continue;
                int64_t np[6];
                int id = sampleBiomeNoise(&g.bn, np, (r->x >> 2) + x, 16, (r->z >> 2) + z, NULL, 0);
                double hgt = np[NP_DEPTH] / 76.0 + 65.79;
                if (t == 'R') wat[nw++] = hgt; else land[nl++] = hgt;
                int river_ = id == river || id == frozen_river;
                int ocean_ = isOceanic(id);
                if (t == 'B') r->mb += id != badlands && id != eroded_badlands;
                else if (t == 'W') r->mw += id != wooded_badlands;
                else r->mr += !river_ && !ocean_ && np[NP_DEPTH] / 76.0 + 65.79 >= 66;
            }
        r->total = r->mb + r->mw + r->mr;
        /* chance that a blue cell is lower than a land cell */
        double wins = 0;
        for (int a = 0; a < nw; a++)
            for (int b = 0; b < nl; b++)
                wins += wat[a] < land[b] ? 1 : 0;
        r->auc = (r->mb <= 6 && r->mw <= 40) ? wins / ((double)nw * nl) : 0;
    }
    qsort(res, n, sizeof *res, cmp);
    printf("%d candidates\n", n);
    for (i = 0, TH = 0; i < n && TH < 15; i++) {
        int dup = 0;
        for (int j = 0; j < i; j++)
            if (abs(res[j].x - res[i].x) < 120 && abs(res[j].z - res[i].z) < 120) { dup = 1; break; }
        if (dup) continue;
        TH++;
        printf("auc=%.3f ", res[i].auc);
        printf("total=%d orange=%d tan=%d water=%d  origin %d %d  spawner near x=%d z=%d\n",
               res[i].total, res[i].mb, res[i].mw, res[i].mr, res[i].x, res[i].z,
               res[i].x + 57, res[i].z + 91);
    }
    return 0;
}
