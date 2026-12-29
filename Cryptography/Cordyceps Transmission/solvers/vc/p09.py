"""Note 9: infer a prefix-free variable-length dictionary from three-symbol compounds.

Constraint propagation: each symbol keeps a set of candidate lexemes; a candidate survives only
if every example using the symbol still has a segmentation with it. Branch when stuck.
"""
import itertools, zlib


def solve(page):
    ev = {e["name"]: e["json"] for e in page["evidence"]}
    lex, target = ev["compound-lexicon.json"], ev["long-inscription.json"]
    symbols = lex["symbols"]
    sizes = range(lex["minimum_lexeme_length"], lex["maximum_lexeme_length"] + 1)
    examples = []
    for e in lex["examples"]:
        gloss, text = e["gloss"], e["encoded"]
        cuts = []
        for lengths in itertools.product(sizes, repeat=len(gloss)):
            if sum(lengths) == len(text):
                edges = [0] + list(itertools.accumulate(lengths))
                parts = tuple(text[a:b] for a, b in zip(edges, edges[1:]))
                seen = {}
                if all(seen.setdefault(s, p) == p for s, p in zip(gloss, parts)):
                    cuts.append(parts)
        examples.append((gloss, cuts))

    domains = {s: None for s in symbols}
    for gloss, cuts in examples:
        for i, s in enumerate(gloss):
            here = {c[i] for c in cuts}
            domains[s] = here if domains[s] is None else domains[s] & here

    def propagate(dom):
        changed = True
        while changed:
            changed = False
            for gloss, cuts in examples:
                live = [c for c in cuts if all(p in dom[s] for s, p in zip(gloss, c))]
                for i, s in enumerate(gloss):
                    keep = dom[s] & {c[i] for c in live}
                    if keep != dom[s]:
                        dom[s], changed = keep, True
                        if not keep:
                            return False
            for s in symbols:
                if len(dom[s]) == 1:
                    word = next(iter(dom[s]))
                    for t in symbols:
                        if t != s:
                            keep = {w for w in dom[t] if not (w.startswith(word) or word.startswith(w))}
                            if keep != dom[t]:
                                dom[t], changed = keep, True
                                if not keep:
                                    return False
        return True

    solutions = []

    def decode(dom):
        inverse = {next(iter(dom[s])): s for s in symbols}
        text, out, i = target["encoded"], [], 0
        while i < len(text):
            k = next((k for k in sizes if text[i:i + k] in inverse), None)
            if k is None:
                return
            out.append(inverse[text[i:i + k]])
            i += k
        message = "".join(out)
        if len(message) == target["symbol_count"] and zlib.crc32(message.encode()) == target["crc32"]:
            solutions.append("%s|%s" % (message, ",".join(next(iter(dom[s])) for s in symbols)))

    def search(dom):
        if solutions or not propagate(dom):
            return
        open_symbols = [s for s in symbols if len(dom[s]) > 1]
        if not open_symbols:
            decode(dom)
            return
        s = min(open_symbols, key=lambda t: len(dom[t]))
        for word in sorted(dom[s]):
            child = {k: set(v) for k, v in dom.items()}
            child[s] = {word}
            search(child)

    search(domains)
    return solutions[0]
