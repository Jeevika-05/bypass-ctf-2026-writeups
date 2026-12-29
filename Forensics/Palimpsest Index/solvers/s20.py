"""Solvers for record 20 puzzle types."""
import collections
import hashlib
import json
import zlib


def factory_interlock(header, files):
    d = json.loads(files["job-shop.json"])
    jobs, machines = d["jobs"], d["machines"]
    total = sum(len(j) for j in jobs)
    best = [float("inf"), None]
    seen = set()

    def search(done, ready, free, sequence):
        if len(sequence) == total:
            span = max(ready)
            if span < best[0]:
                best[:] = [span, list(sequence)]
            return
        bound = max(ready[j] + sum(t for _, t in job[done[j]:]) for j, job in enumerate(jobs))
        for m in range(machines):
            bound = max(bound, free[m] + sum(t for j, job in enumerate(jobs) for mm, t in job[done[j]:] if mm == m))
        if bound >= best[0]:
            return
        state = (done, ready, free)  # visited earlier with a lexicographically smaller prefix
        if state in seen:
            return
        seen.add(state)
        for j, job in enumerate(jobs):
            if done[j] == len(job):
                continue
            machine, duration = job[done[j]]
            end = max(ready[j], free[machine]) + duration
            search(done[:j] + (done[j] + 1,) + done[j + 1:], ready[:j] + (end,) + ready[j + 1:],
                   free[:machine] + (end,) + free[machine + 1:], sequence + [j])

    search((0,) * len(jobs), (0,) * len(jobs), (0,) * machines, [])
    return "%d|%s" % (best[0], ",".join(map(str, best[1])))


def state_echo(header, files):
    d = json.loads(files["compound-traces.json"])
    record = json.loads(files["recording.json"])
    states, symbols, traces = d["states"], d["input_symbols"], d["traces"]
    out = {}
    for t in traces:
        key = t["start"], t["inputs"][0]
        assert out.setdefault(key, t["outputs"][0]) == t["outputs"][0]
    assert len(out) == len(states) * len(symbols)
    nxt = {}
    for s in states:
        for a in symbols:
            votes = collections.Counter()
            for t in traces:
                if t["start"] == s and t["inputs"][0] == a:
                    votes.update(u for u in states if out[u, t["inputs"][1]] == t["outputs"][1])
            ranked = votes.most_common(2)
            assert len(ranked) == 1 or ranked[0][1] > ranked[1][1], (s, a, ranked)
            nxt[s, a] = ranked[0][0]
    state, message = record["initial"], []
    for byte in record["encoded"]:
        a = next(a for a in symbols if out[state, a] == byte)
        message.append(a)
        state = nxt[state, a]
    message = "".join(message)
    assert state == record["terminal"] and zlib.crc32(message.encode()) == record["crc32"]
    table = "\n".join("%s,%s,%d,%s" % (s, a, out[s, a], nxt[s, a]) for s in sorted(states) for a in symbols)
    return message + "|" + hashlib.sha256(table.encode()).hexdigest()


SOLVERS = {"Factory Interlock": factory_interlock, "State Echo": state_echo}
