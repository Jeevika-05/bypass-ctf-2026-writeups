# usage: loop.py start -> run auto.py N, N+1... until a record is unmapped / unanswered or page fails to decrypt
import subprocess, sys, os, json
N = int(sys.argv[1])
while N <= 20:
    subprocess.run([sys.executable, 'addmap.py', str(N)], capture_output=True) if os.path.exists(f'work/pages/p{N}.json') else None
    out = subprocess.run([sys.executable, 'auto.py', str(N)], capture_output=True, text=True).stdout
    nxt = os.path.exists(f'work/pages/a{N}.txt') and os.path.exists(f'work/pages/p{N+1}.json')
    print(f'### page {N}: answered={os.path.exists(f"work/pages/a{N}.txt")} next_opened={nxt}')
    if not nxt:
        print(out[-2500:]); break
    N += 1
print('stopped at page', N)
