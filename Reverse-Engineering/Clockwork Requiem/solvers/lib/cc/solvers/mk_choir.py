# builds solvers/f_choir2.py from frs/f_choir.py: reads rec json from argv[1], writes WAVs to cwd, prints best message, saves it to argv[2]
import re
s = open('solvers/frs/f_choir.py').read()
s = s.replace("card = {e['name']: e for e in json.load(open('work/rec/r5_0.json'))['observations']}['receiver-card.json']['json']",
"import base64\nobs = {e['name']: e for e in json.load(open(sys.argv[1]))['observations']}\ncard = obs['receiver-card.json']['json']\nfor n in ('pilot.wav', 'receiver.wav'): open(n, 'wb').write(base64.b64decode(obs[n]['base64']))")
s = s.replace("load('work/pilot.wav')", "load('pilot.wav')").replace("load('work/receiver.wav')", "load('receiver.wav')")
# capture crc-valid message
s += "\n"
open('solvers/f_choir2.py', 'w').write(s)
print(s[-1500:])
