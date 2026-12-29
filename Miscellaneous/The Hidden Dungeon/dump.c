/* Print the 47x28 biome grid at a quart origin, same format as the template.
 * usage: dump <seed> <qx> <qz> [yquart] */
#include <stdio.h>
#include <stdlib.h>
#include "generator.h"
int main(int argc, char **argv)
{
    Generator g;
    setupGenerator(&g, MC_1_21_WD, 0);
    applySeed(&g, DIM_OVERWORLD, (uint64_t)_strtoi64(argv[1], NULL, 10));
    int qx = atoi(argv[2]), qz = atoi(argv[3]), y = argc > 4 ? atoi(argv[4]) : 16;
    for (int z = 0; z < 28; z++) {
        for (int x = 0; x < 47; x++)
            printf("%d ", sampleBiomeNoise(&g.bn, NULL, qx + x, y, qz + z, NULL, 0));
        printf("\n");
    }
    return 0;
}
