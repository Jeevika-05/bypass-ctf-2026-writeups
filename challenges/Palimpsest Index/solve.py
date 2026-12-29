#!/usr/bin/env python3
"""Palimpsest Index: walk the PLX4 record chain, solving every puzzle.

Needs work/plx4/ (python plx4.py) - record 1 is keyed by the dispatch from chain.py.
Answers are cached in work/answers/NN.txt so a rerun resumes where it stopped.
"""
import glob
import hashlib
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stage  # noqa: E402

DISPATCH = "DISPATCH-DA1A39E06F54B507FA8DF85514F6775DDE6CC6230B467659"
ANSWERS = os.path.join(HERE, "work", "answers")
SOLVERS = {}
for path in sorted(glob.glob(os.path.join(HERE, "solvers", "*.py"))):
    SOLVERS_MODULE = os.path.splitext(os.path.basename(path))[0]
    sys.path.insert(0, os.path.join(HERE, "solvers"))
    SOLVERS.update(importlib.import_module(SOLVERS_MODULE).SOLVERS)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(ANSWERS, exist_ok=True)
    previous = DISPATCH
    for seq in range(1, 62):
        cache = os.path.join(ANSWERS, "%02d.txt" % seq)
        if os.path.exists(cache):
            previous = open(cache, encoding="utf-8", newline="").read()
            continue
        if seq == 61:
            print("RECORD 61:", stage.open_record(seq, previous))
            return
        puzzles = stage.parse(stage.open_record(seq, previous))
        out = os.path.join(HERE, "work", "records", "%02d" % seq)
        answers, missing = [], []
        for number, (header, files) in enumerate(puzzles, 1):
            folder = os.path.join(out, "%02d" % number)
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "header.json"), "w", encoding="utf-8") as f:
                json.dump(header, f, indent=1)
            for name, content in files.items():
                open(os.path.join(folder, os.path.basename(name)), "wb").write(content)
            solver = SOLVERS.get(header["record"])
            if not solver:
                missing.append((number, header, files))
                continue
            started = time.time()
            answer = solver(header, files)
            expected = [json.loads(c).get("answer_sha256") for n, c in files.items()
                        if n.endswith(".json") and c.lstrip()[:1] == b"{"]
            expected = [e for e in expected if e]
            if expected:
                assert hashlib.sha256(answer.encode()).hexdigest() == expected[0], (seq, number, answer)
            print("record %d puzzle %d %s: %.1fs %s" % (
                seq, number, header["record"], time.time() - started,
                "sha256 ok" if expected else "unverified"), flush=True)
            answers.append(answer)
        if missing:
            print("\nrecord %d has %d puzzles, unsolved types:" % (seq, len(puzzles)))
            for number, header, files in missing:
                print("=== %02d %s" % (number, header["record"]))
                print(header.get("specification"))
                extra = {k: v for k, v in header.items() if k not in ("record", "specification")}
                if extra:
                    print("header:", json.dumps(extra)[:600])
                for name, content in list(files.items())[:3]:
                    print("-- %s (%d bytes): %r" % (name, len(content), content[:220]))
                print("-- %d files" % len(files))
            return
        previous = "\n".join(answers)
        with open(cache, "w", encoding="utf-8", newline="") as f:
            f.write(previous)


if __name__ == "__main__":
    main()
