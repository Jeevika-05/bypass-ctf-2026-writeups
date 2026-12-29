import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "winter"))
import s_obliquedatum


def solve(files):
    return s_obliquedatum.solve(files["observations.json"])
