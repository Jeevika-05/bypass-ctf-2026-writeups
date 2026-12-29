import json
D = 'work/pal/'
M = json.load(open(D + 'machine.json')); ENG = [set(e) for e in M['engage']]
sm = json.load(open(D + 'samples.json'))['messages']
per = {w: [] for w in range(10)}
for m in sm:
    prev = m['start_windows']
    for wl, we in zip(m['word_lengths'], m['word_end_windows']):
        for w in range(10):
            net = ((we[w] - prev[w] + 13) % 26) - 13
            per[w].append((prev[w], we[w], net, wl))
        prev = we
for w in range(10):
    rows = sorted(per[w])
    print(f'wheel {w}  E={sorted(ENG[w])}')
    print('   (start->end:net)', ' '.join(f'{a}->{b}:{n:+d}' for a, b, n, wl in rows))
    # direction vs start window
neg = {w: sum(1 for a, b, n, wl in per[w] if n < 0) for w in range(10)}
pos = {w: sum(1 for a, b, n, wl in per[w] if n > 0) for w in range(10)}
print('words with negative net per wheel', neg); print('words with positive net per wheel', pos)
