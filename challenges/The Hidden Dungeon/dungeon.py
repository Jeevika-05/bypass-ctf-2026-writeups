"""Candidate dungeon (monster_room) positions from the 1.18+ Java decoration RNG.
usage: python dungeon.py <worldSeed> <approxX> <approxZ> [tolerance]

Each attempt draws x, z, y (placement) and two radii (feature) before the terrain
checks, so as long as no earlier attempt in the chunk built a room, attempt n
starts 5*n draws after the feature seed."""
import sys

M = (1 << 64) - 1


def mix(z):
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M
    return z ^ (z >> 31)


def rotl(x, k):
    return ((x << k) | (x >> (64 - k))) & M


class Rand:
    """Minecraft WorldgenRandom backed by Xoroshiro128++."""

    def __init__(self, seed):
        self.set_seed(seed)

    def set_seed(self, seed):
        s = (seed & M) ^ 0x6A09E667F3BCC909
        self.lo = mix(s)
        self.hi = mix((s + 0x9E3779B97F4A7C15) & M)

    def raw(self):
        l, h = self.lo, self.hi
        out = (rotl((l + h) & M, 17) + l) & M
        h ^= l
        self.lo = rotl(l, 49) ^ h ^ ((h << 21) & M)
        self.hi = rotl(h, 28)
        return out

    def next(self, bits):
        return self.raw() >> (64 - bits)

    def next_int(self, n):
        if n & (n - 1) == 0:
            return (n * self.next(31)) >> 31
        while True:
            b = self.next(31)
            v = b % n
            if b - v + (n - 1) < (1 << 31):
                return v

    def next_long(self):
        def signed(v):
            return v - (1 << 32) if v >= (1 << 31) else v
        hi = signed(self.next(32))
        lo = signed(self.next(32))
        return ((hi << 32) + lo) & M


def decoration_seed(world, block_x, block_z):
    r = Rand(world)
    a = r.next_long() | 1
    b = r.next_long() | 1
    return ((block_x * a + block_z * b) ^ world) & M


def attempts(world, cx, cz, index, deep):
    step = 3  # UNDERGROUND_STRUCTURES
    r = Rand((decoration_seed(world, cx * 16, cz * 16) + index + 10000 * step) & M)
    for n in range(4 if deep else 10):
        x = cx * 16 + r.next_int(16)
        z = cz * 16 + r.next_int(16)
        y = r.next_int(58) - 58 if deep else r.next_int(320)
        r.next_int(2)
        r.next_int(2)
        yield n, x, y, z


if __name__ == "__main__":
    world, ax, az = (int(v) for v in sys.argv[1:4])
    tol = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    found = []
    for cx in range((ax - tol) >> 4, ((ax + tol) >> 4) + 1):
        for cz in range((az - tol) >> 4, ((az + tol) >> 4) + 1):
            for index in range(8):
                for deep in (False, True):
                    for n, x, y, z in attempts(world, cx, cz, index, deep):
                        if abs(x - ax) <= tol and abs(z - az) <= tol:
                            found.append((abs(x - ax) + abs(z - az), x, z, y, index, deep, n))
    for d, x, z, y, index, deep, n in sorted(found):
        print(f"x={x} z={z} y={y} index={index} {'deep' if deep else 'upper'} attempt={n} off={d}")
