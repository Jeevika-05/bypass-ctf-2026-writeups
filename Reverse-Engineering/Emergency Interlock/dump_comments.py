import re,sys,base64,json
s=open('work/Emergency_Interlock.vcd').read()
cs=re.findall(r'\$comment (.*?) \$end',s,re.S)
for c in cs:
    name,body=c.split(' ',1)
    print(name,len(body))
    open('work/'+name+'.txt','w').write(body)
n=json.loads(base64.b64decode(open('work/NOTES4.txt').read()))
print({k:v for k,v in n.items() if k!='pages'})
print(len(n['pages']),[ (p.keys(),len(p['body'])) for p in n['pages'][:3]])
json.dump(n,open('work/notes4.json','w'))
