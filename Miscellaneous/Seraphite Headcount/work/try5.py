import sys,itertools
sys.path.insert(0,'.')
import decrypt_note as d
ties=['01T02','01T07','01T11','03T02','03T07','03T11','12T02','12T07','12T11','14T02','14T07','14T11','23T02','23T07','23T11','34T02','34T07','34T11']
rng=['S07','S16','S19']
parts=[]
for b in ('-725,-99,-409','-451,37,-91'):
    parts.append(b)
tl=','.join(ties);rl=','.join(rng)
n=0
for b in ('-725,-99,-409','-451,37,-91','-725,-99,-409|','-725 -99 -409'):
  for order in itertools.permutations([b,tl,rl]):
    for sep in ('|','||',';','\n',' ','|\n'):
      for suf in ('','\n'):
        c=sep.join(order)+suf;n+=1
        try: d.dec(6,c);print('OK',repr(c));sys.exit()
        except Exception: pass
print('none',n)
