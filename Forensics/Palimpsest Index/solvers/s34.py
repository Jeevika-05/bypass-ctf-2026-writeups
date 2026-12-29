"""Solvers for record 34 puzzle types."""
import json
import zlib


def within_two(a, b):
    """Levenshtein distance <= 2."""
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (x != y)))
        previous = current
    return previous[-1] <= 2


def scarred_inscription(header, files):
    d = json.loads(files["inscriptions.json"])
    alphabet, length = d["alphabet"], d["original_length"]

    def originals(record):
        for copy in record["copies"]:
            if len(copy) == length - 1:  # a deletion happened: insert one, then substitute
                bases = (copy[:i] + c + copy[i:] for i in range(len(copy) + 1) for c in alphabet)
            else:
                bases = (copy[:i] + copy[i + 1:] for i in range(len(copy)))
            seen = set()
            for base in bases:
                for i in range(length):
                    for c in alphabet:
                        text = base[:i] + c + base[i + 1:]
                        if text not in seen:
                            seen.add(text)
                            if zlib.crc32(text.encode()) == record["crc32"] and all(
                                    within_two(text, other) for other in record["copies"]):
                                return text
        raise ValueError(record["index"])

    return "".join(originals(r) for r in sorted(d["records"], key=lambda r: r["index"]))


def shared_rig(header, files):
    d = json.loads(files["schedule.json"])
    jobs, crews = d["jobs"], d["crews"]
    charge = int(d["travel_charge"])
    options = []  # per crew: (pair, cost, task mask, rig time mask)
    for c, crew in enumerate(crews):
        mine = []
        for a, first in enumerate(jobs):
            for b, second in enumerate(jobs):
                if a == b or d["fees"][c][a] is None or d["fees"][c][b] is None:
                    continue
                s1 = max(first["earliest"], crew["ready"] + d["initial_travel"][c][a])
                f1 = s1 + first["duration"]
                s2 = max(second["earliest"], f1 + d["transfer_time"][a][b])
                f2 = s2 + second["duration"]
                if f1 > first["latest_finish"] or f2 > second["latest_finish"]:
                    continue
                rig = 0
                for job, start, end in ((first, s1, f1), (second, s2, f2)):
                    if job["equipment"]:
                        rig |= (1 << end) - (1 << start)
                cost = (d["fees"][c][a] + d["fees"][c][b] + d["transfer_fee"][a][b]
                        + d["initial_travel"][c][a] * charge)
                mine.append(((a, b), cost, 1 << a | 1 << b, rig))
        options.append(mine)
    full, inf = (1 << len(jobs)) - 1, float("inf")
    memo = {}

    def bound(c, used):  # cheapest completion ignoring the rig
        if c == len(crews):
            return 0 if used == full else inf
        if (c, used) not in memo:
            memo[c, used] = min((cost + bound(c + 1, used | tasks)
                                 for _, cost, tasks, _ in options[c] if not tasks & used), default=inf)
        return memo[c, used]

    best = [inf, None]

    def search(c, used, rig, total, chosen):
        if c == len(crews):
            if total < best[0]:
                best[:] = [total, list(chosen)]
            return
        for pair, cost, tasks, busy in options[c]:
            if tasks & used or busy & rig or total + cost + bound(c + 1, used | tasks) >= best[0]:
                continue
            chosen.append(pair)
            search(c + 1, used | tasks, rig | busy, total + cost, chosen)
            chosen.pop()

    search(0, 0, 0, 0, [])
    return "|".join("%s:%s>%s" % (crews[c]["id"], jobs[a]["id"], jobs[b]["id"])
                    for c, (a, b) in enumerate(best[1])) + "|%d" % best[0]


SOLVERS = {"Scarred Inscription": scarred_inscription, "Red Dispatch: Shared Rig": shared_rig}
