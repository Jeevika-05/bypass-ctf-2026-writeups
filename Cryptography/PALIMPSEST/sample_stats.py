import json
D = 'work/pal/'
sm = json.load(open(D + 'samples.json'))['messages']
tot = [0] * 10
nletters = 0
rows = []
for m in sm:
    prev = m['start_windows']; pos = 0
    for wl, we in zip(m['word_lengths'], m['word_end_windows']):
        d = [((b - a + 13) % 26) - 13 for a, b in zip(prev, we)]
        rows.append((m['id'], wl, d))
        for w in range(10): tot[w] += d[w]
        nletters += wl; prev = we
print('letters', nletters, 'net displacement per wheel over all samples', tot)
print('per-letter step rate per wheel', [round(t / nletters, 2) for t in tot])
for r in rows[:14]: print(r)
mx = max(abs(x) for r in rows for x in r[2]); print('max |net per word|', mx, 'max word len', max(r[1] for r in rows))
# sanity: is any wheel's net displacement ever negative (reversals visible) ?
print('negative net entries:', [(r[0], w, r[2][w]) for r in rows for w in range(10) if r[2][w] < 0][:10])
