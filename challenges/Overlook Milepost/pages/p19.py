"""Note 19: assign each alias to the base signature at Hamming distance exactly 11."""
import hashlib


def solve(page):
    j = page["evidence"][0]["json"]
    locs = j["locations"]
    options = [[n for n, s in locs if sum(a != b for a, b in zip(s, sig)) == 11] for _, sig in j["aliases"]]
    sols = []

    def rec(chosen):
        if len(sols) > 1:
            return
        if len(chosen) == len(options):
            sols.append(list(chosen))
            return
        for n in options[len(chosen)]:
            if n not in chosen:
                rec(chosen + [n])

    rec([])
    assert len(sols) == 1, (len(sols), [len(o) for o in options])
    answer = ",".join(sols[0])
    assert hashlib.sha256(answer.encode()).hexdigest() == j["answer_sha256"]
    return answer
