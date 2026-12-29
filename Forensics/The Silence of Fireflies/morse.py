# Decode OOK 700 Hz Morse from Transmission_0N.wav (dot=70ms)
import wave, sys, numpy as np
M={'.-':'A','-...':'B','-.-.':'C','-..':'D','.':'E','..-.':'F','--.':'G','....':'H','..':'I','.---':'J','-.-':'K','.-..':'L','--':'M','-.':'N','---':'O','.--.':'P','--.-':'Q','.-.':'R','...':'S','-':'T','..-':'U','...-':'V','.--':'W','-..-':'X','-.--':'Y','--..':'Z','-----':'0','.----':'1','..---':'2','...--':'3','....-':'4','.....':'5','-....':'6','--...':'7','---..':'8','----.':'9'}
def runs(path):
    w=wave.open(path); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)
    t=np.arange(n)/24000
    c=np.convolve(x*np.exp(-2j*np.pi*700*t),np.ones(120)/120,mode='same')
    a=(np.abs(c)*2)[60::120]
    lv=(a>8700).astype(int)
    out=[];cur=lv[0];cnt=1
    for v in lv[1:]:
        if v==cur: cnt+=1
        else: out.append((cur,cnt));cur=v;cnt=1
    out.append((cur,cnt)); return out
for i in (1,2,3):
    r=runs(f"work/zip/Transmission_0{i}.wav")
    s=''
    for v,c in r:
        if v: s+='.' if c<=20 else ('-' if c<=60 else '?')
        else: s+='' if c<=20 else (' ' if c<=60 else ' / ')
    print(i,s)
    print(i,''.join(M.get(l,'?') if l!='/' else ' ' for l in s.split(' ')))
