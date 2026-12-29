"""Note 5: fit each clock local = a*tick + b (mod 10007), then order the events."""
import hashlib
from collections import Counter, defaultdict

M = 10007


def solve(page):
    j = page["evidence"][0]["json"]
    cal = defaultdict(list)
    for c, g, l in j["calibration"]:
        cal[c].append((g, l))
    fit = {}
    bad = 0
    for c, rows in cal.items():
        score, a, b = max((n, a, b) for a in range(2, 8)
                          for b, n in Counter((l - a*g) % M for g, l in rows).items())
        fit[c] = (a, b)
        bad += len(rows) - score
    assert bad == 10, bad
    seen = defaultdict(Counter)
    for c, event, local in j["logs"]:
        a, b = fit[c]
        t = (local - b)*pow(a, -1, M) % M
        if 1000 <= t <= 4000:
            seen[event][t] += 1
    events = []
    for event, times in seen.items():
        t, n = times.most_common(1)[0]
        if n >= 2:
            events.append((t, event))
    answer = ",".join(e for _, e in sorted(events))
    assert hashlib.sha256(answer.encode()).hexdigest() == j["answer_sha256"], (len(events), sorted(events)[:5])
    return answer
