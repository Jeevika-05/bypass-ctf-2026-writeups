import os, runpy, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import solve, search  # their own output is already recorded
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "search2.py"), run_name="__main__")
