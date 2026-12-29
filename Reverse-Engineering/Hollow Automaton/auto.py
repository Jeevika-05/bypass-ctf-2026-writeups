"""python auto.py : unlock records one by one and solve every puzzle type we already have a solver for"""
import os,sys,ast,shutil,tempfile,subprocess,io,contextlib,json,time
ROOT=os.path.dirname(os.path.abspath(__file__));os.chdir(ROOT);sys.path[:0]=[ROOT,os.path.join(ROOT,'solvers')]
import lib
FUNCS={1:('nonogram','route'),2:('ledger','expo'),3:('bus','quad'),4:('log','net'),5:('powers','relay'),6:('order','mural'),7:('poly','frag'),
8:('tree','clock'),9:('codec','grid'),10:('feistel','rat'),11:('carrier','pend'),12:('tele','trellis'),13:('img','tri'),14:('conv','post'),
15:('clocks','bus'),16:('aff','film'),17:('roots','rec'),18:('mirror','traj'),19:('press','inv'),20:('plates','lang'),21:('cell','stable'),
22:('place','choirs'),23:('scar','lat'),24:('carry','nonlin'),25:('lifts','arch'),26:('aff','cong'),27:('radix','tour'),28:('parse','mesh'),
29:('lex','split'),30:('knap','plate'),31:('col','pred'),32:('alpha','ghost'),33:('align','vm'),34:('ham','part'),35:('sub','mealy'),
36:('cages','spec'),37:('spec','half'),38:('shop','nonc'),39:('filt','scans'),40:('shares','vm'),41:('bus','rack'),42:('mob','mirr'),
43:('hmm','loom'),44:('seat','rig'),45:('datum','lab'),46:('choir','ghost'),47:('vault','prism')}
def module(n):
    tree=ast.parse(open(os.path.join(ROOT,'solvers','r%02d.py'%n),encoding='utf-8').read())
    tree.body=[x for x in tree.body if isinstance(x,(ast.Import,ast.ImportFrom,ast.FunctionDef)) or (isinstance(x,ast.Assign) and isinstance(x.value,(ast.Constant,ast.Dict)))]
    g={'__name__':'r%02d'%n};exec(compile(tree,'r%02d'%n,'exec'),g);return g
def title(n,p):
    f=os.path.join(ROOT,'work/rec/%02d/%d/SPEC'%(n,p));return open(f,encoding='utf-8').read().split('\n')[0] if os.path.exists(f) else None
def table():
    T={}
    for n in sorted(FUNCS):
        for p in (1,2):
            t=title(n,p)
            if t:T.setdefault(t,(n,p))
    return T
def run(n,p,n0,p0):
    tmp=tempfile.mkdtemp();d=os.path.join(tmp,'work/rec/%02d/%d'%(n0,p0))
    shutil.copytree(os.path.join(ROOT,'work/rec/%02d/%d'%(n,p)),d)
    try:
        os.chdir(tmp)
        with contextlib.redirect_stdout(io.StringIO()):return module(n0)[FUNCS[n0][p0-1]]()
    finally:os.chdir(ROOT);shutil.rmtree(tmp,ignore_errors=True)
def main():
    T=table()
    while True:
        out=subprocess.run([sys.executable,'chain.py'],capture_output=True,text=True,encoding='utf-8').stdout
        head=out.split('\n')[0]
        if not head.startswith('OPEN record'):print(out[:1500]);return
        n=int(head.split()[2]);k=int(head.split()[-1]);ans=[]
        for p in range(1,k+1):
            t=title(n,p)
            if t not in T:print('NEW TYPE record',n,'part',p,t);print(out[:2500]);return
            t0=time.time()
            try:a=run(n,p,*T[t]);assert a
            except BaseException as e:print('SOLVER FAILED record',n,'part',p,t,'from',T[t],repr(e)[:600]);return
            ans.append(a);print('record',n,'part',p,t,'ok %.0fs'%(time.time()-t0),flush=True)
        lib.save(n,ans)
main()
