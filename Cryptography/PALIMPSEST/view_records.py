import json
D = 'work/pal/'
sr = json.load(open(D + 'short_records.json'))['records']
for r in sr:
    prev = r['start_windows']
    print(r['id'], 'start', prev, 'pt', r['plaintext'], 'ct', r['ciphertext'])
    for t, w in enumerate(r['windows_after_each_press']):
        delta = [(b - a) % 26 for a, b in zip(prev, w)]
        print('   ', t, r['plaintext'][t], r['ciphertext'][t], 'win', w, 'delta', delta)
        prev = w
sm = json.load(open(D + 'samples.json'))['messages']
print(len(sm), 'samples; keys', list(sm[0].keys()))
for m in sm:
    print(m.get('id'), len(m['plaintext']), m['word_lengths'])
