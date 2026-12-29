# Firefly Archive solve

Files: challenge.py, jet_spec.py, instance.json (challenge), decomp.py (library), run1.py, run2.py, run3.py (solver).

Run in order (about 15 s total):

    python3 -I run1.py   # decompose vellum and glass into 21 jets each -> jets.pkl
    python3 -I run2.py   # find 7 lines (vellum) and 7 conics (glass)   -> struct.pkl
    python3 -I run3.py   # Cremona map, arrangement match, pullback, decrypt -> flag

Needs Python 3 and sympy.
