#!/usr/bin/env python3
"""Radio / 'Borrowed voices'."""
POWER = "061001535311534"
ORDER = "EADCGBFH"                                   # from Dispatch
STOLEN = {ORDER[i-1] for i in (2, 3, 7)}             # replayed callers -> A, D, F
TAPE = dict(zip("ABCDEFGH", "1546230 5236410 3452016 6514203 3621504 3254601 1320546 1635204".split()))

# drift plate: head = (pulse-1)*d mod 7 with input 0; bench log (1,0) (3,5) (6,2)
d = next(d for d in range(7) if all((p-1)*d % 7 == h for p, h in [(1,0),(3,5),(6,2)]))

# roster backwards, starting on the first caller: first, last, ...
roster = ORDER[0] + ORDER[1:][::-1]
out = ""
for i, digit in enumerate(POWER):
    c = roster[i % 8]
    tape = TAPE[c][::-1] if c in STOLEN else TAPE[c]
    out += tape[(int(digit) + i*d) % 7]
print("drift", d, "roster", roster, "stolen", sorted(STOLEN), "->", out)
