"""L16: transport-delay event simulation. Per time step: apply all events in insertion order, then evaluate every gate
whose input wire actually changed (increasing index), scheduling its output after its delay."""
import heapq, os

GATES = {
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def solve(puzzle):
    mode = os.environ.get("L16_MODE", "changed")
    d = puzzle["data"]
    n, edges, ops, delays = d["input_count"], d["edges"], d["operations"], d["delays"]
    w = [0] * (n + len(edges))
    for k, (a, b) in enumerate(edges):
        w[n + k] = GATES[ops[k]](w[a], w[b])
    heap, seq = [], 0
    for t, wire, v in d["input_events"]:
        heapq.heappush(heap, (t, seq, wire, v)); seq += 1
    last, trans = n + len(edges) - 1, []
    fan = {}
    for k, (a, b) in enumerate(edges):
        fan.setdefault(a, set()).add(k); fan.setdefault(b, set()).add(k)
    while heap:
        t = heap[0][0]
        touched = set()
        while heap and heap[0][0] == t:
            _, _, wire, v = heapq.heappop(heap)
            changed = w[wire] != v
            if changed:
                w[wire] = v
            if wire == last and (changed or mode == "all"):
                trans.append([t, wire, v])
            if changed or mode == "assigned":
                touched |= fan.get(wire, set())
        for k in sorted(touched):
            a, b = edges[k]
            heapq.heappush(heap, (t + delays[k], seq, n + k, GATES[ops[k]](w[a], w[b]))); seq += 1
    return trans
