# wrapper: prepares the cwd layout the Firefly Radio Silence spectrum solver expects, then runs frs/f_spectrum2.py
# usage: f_spectrum3.py rec.json answerfile   (run from any cwd; uses a temp dir)
import sys, os, json, base64, shutil, tempfile, runpy
rec_json, ans = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
here = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
os.makedirs(f'{tmp}/work/rec'); os.makedirs(f'{tmp}/solvers')
shutil.copy(rec_json, f'{tmp}/work/rec/r11_1.json')
obs = {e['name']: e for e in json.load(open(rec_json))['observations']}
for n in ('training.wav', 'recording.wav'):
    open(f'{tmp}/work/{n}', 'wb').write(base64.b64decode(obs[n]['base64']))
shutil.copy(f'{here}/frs/f_spectrum.py', f'{tmp}/solvers/f_spectrum.py')
os.chdir(tmp)
sys.argv = ['f_spectrum2.py', ans]
runpy.run_path(f'{here}/frs/f_spectrum2.py', run_name='__main__')
