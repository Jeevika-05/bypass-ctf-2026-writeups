# Concatenate the 3 fragments' sample streams and decode as one Morse stream
import sys
sys.argv=['x']
exec(open('morse.py').read().split("for i in (1,2,3):")[0])
allr=[]
for i in (1,2,3):
    r=runs(f"work/zip/Transmission_0{i}.wav")
    if i==1: r=r[1:] if r[0][0]==0 else r   # drop leading silence
    if allr and allr[-1][0]==r[0][0]: allr[-1]=(r[0][0],allr[-1][1]+r[0][1]); r=r[1:]
    allr+=r
s=''
for v,c in allr:
    if v: s+='.' if c<=20 else '-'
    else: s+='' if c<=20 else (' ' if c<=60 else ' / ')
txt=''.join(M.get(l,{'..--.-':'_','-.--.':'{','-.--.-':'}'}.get(l,'?')) if l!='/' else ' ' for l in s.split(' '))
print(s); print(txt)
