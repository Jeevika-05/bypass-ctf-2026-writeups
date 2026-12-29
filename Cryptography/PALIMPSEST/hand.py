import json
D = 'work/pal/'
sr = json.load(open(D + 'short_records.json'))['records']
for r in sr:
    if r['id'] not in ('R11', 'R12', 'R13', 'R14', 'R9', 'R7'): continue
    prev = r['start_windows']
    print(r['id'], r['plaintext'], r['ciphertext'])
    print('   start', prev)
    for t, w in enumerate(r['windows_after_each_press']):
        d = ''.join('+' if (b - a) % 26 == 1 else '-' if (a - b) % 26 == 1 else '.' for a, b in zip(prev, w))
        print('   ', r['plaintext'][t], d, w)
        prev = w
