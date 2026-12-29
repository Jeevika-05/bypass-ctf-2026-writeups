import json,networkx as nx
e=json.load(open('page19.json'))['evidence'][0]['json'];n=e['nodes']
G=nx.DiGraph();idmap={}
for pid,a,b,cap,cost in e['edges']:
    assert not G.has_edge(a,b)
    G.add_edge(a,b,capacity=cap,weight=cost);idmap[(a,b)]=pid
G.add_node(0,demand=-e['demand']);G.add_node(n-1,demand=e['demand'])
for v in range(n): G.add_node(v)
G.nodes[0]['demand']=-e['demand'];G.nodes[n-1]['demand']=e['demand']
for v in G.nodes:
    if v not in (0,n-1): G.nodes[v]['demand']=0
flow=nx.min_cost_flow(G);cost=nx.cost_of_flow(G,flow)
pos=sorted((idmap[(a,b)],f) for a in flow for b,f in flow[a].items() if f>0)
ans='%d|%s'%(cost,','.join('%s:%d'%p for p in pos));print(ans);open('ans/19.txt','w').write(ans)
