import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "winter"))
import s_lineofsight


def solve(files):
    return s_lineofsight.solve(files["observations.json"])
