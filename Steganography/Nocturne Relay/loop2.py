import sys
import auto2

start = int(sys.argv[1]) if len(sys.argv) > 1 else 1
end = int(sys.argv[2]) if len(sys.argv) > 2 else 61

for N in range(start, end + 1):
    try:
        ok, answers = auto2.run(N)
    except Exception as e:
        print(f"record {N} decrypt/parse FAILED: {e}")
        import traceback; traceback.print_exc()
        break
    if not ok:
        print(f"STOPPED at record {N} (unmapped or error)")
        break
    print(f"--- record {N} done ---")
