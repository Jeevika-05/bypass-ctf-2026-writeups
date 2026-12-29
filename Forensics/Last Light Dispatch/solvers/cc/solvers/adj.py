import hashlib
def adjacent(case):
    j = case["observations"][0]["json"]
    n = len(j["probes"])
    q = {x: y for x, y, _ in j["probes"]}        # q = p^k
    p = {q[x]: r for x, _, r in j["probes"]}     # p(p^k(x)) = p^(k+1)(x)
    assert len(p) == n
    pre = {v: k for k, v in p.items()}
    assert len(pre) == n
    answer = ",".join(str(pre[t]) for t in j["target"])
    assert hashlib.sha256(answer.encode()).hexdigest() == j["answer_sha256"]
    return answer
