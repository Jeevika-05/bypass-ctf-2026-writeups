"""Stage 31: Serpentine Film and Latent Channel (Viterbi with lexicographic ties)."""
import json, hashlib
o = json.load(open('work/s31/r1/observations.json'))
img = {}
for y, px, m in o['rows']:
    row = [v ^ (m ^ 17) for v in px]
    img[y] = row[::-1] if y % 2 else row
flat = [v for y in sorted(img) for v in img[y]]
a1 = ''.join(o['alphabet'][flat[i]] for i in o['indices'])
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s31/r2/automaton.json'))
T, E, obs, S = q['transition_cost'], q['emission_cost'], q['observations'], q['states']
n = len(S)
suf = {i: (0, '') if i == q['terminal'] else None for i in range(n)}
for sym in reversed(obs):
    suf = {i: min((T[i][j] + E[j][sym] + suf[j][0], S[j] + suf[j][1]) for j in range(n) if suf[j] is not None) for i in range(n)}
cost, path = suf[q['start']]
a2 = f'{cost}|{path}'; print(a2)
open('work/s31/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
