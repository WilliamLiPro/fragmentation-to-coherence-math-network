"""Independent audit; stdlib only. Run from workspace: python research_revision/validate_network.py
Preserves historical files. No import of generators (which overwrite historical outputs).
Graph outputs are model calculations, not student observations.
"""
from pathlib import Path
import sys, json, csv, random, statistics, hashlib, itertools, zipfile
from collections import Counter, deque
from xml.etree import ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'knowledge_graph'))
import graph_def as G
SEED, R = 20261121, 5000
old = json.loads((ROOT/'knowledge_graph/graph_data.json').read_text(encoding='utf-8'))
N = {n['id']: n for n in old['nodes']}
V = sorted(n for n in N if not n.startswith('APP.'))
PUBLIC = {'MA','LA','PR'}
def course(n): return n.split('.')[0]
def edge(a,b): return tuple(sorted((a,b)))
def edges(pairs): return {edge(a,b) for a,b in pairs if a in V and b in V and a!=b}
raw_pre = G.MA_PRE+G.LA_PRE+G.PR_PRE+G.GAP_BASE
base = edges(raw_pre+G.GAP_PRE)
raw_cross = edges([(a,b) for a,b,_,_ in G.CROSS_EDGES])
# Exclude a mathematically invalid equivalence, without silently replacing it by a different edge.
rejected = {edge('MA.12.2','FUN.3')}
candidates = sorted(raw_cross-base-rejected)
aug = base | set(candidates)
hist_full = edges([(e['s'],e['t']) for e in old['edges'] if e['type'] in ('pre','gap','cross')])
hist_base = edges([(e['s'],e['t']) for e in old['edges'] if e['type'] in ('pre','gap')])
def distances(es, vertices=V):
    adj = {v:[] for v in vertices}
    for a,b in sorted(es):
        if a in adj and b in adj: adj[a].append(b); adj[b].append(a)
    D={}
    for s in vertices:
        d={s:0}; q=deque([s])
        while q:
            u=q.popleft()
            for v in adj[u]:
                if v not in d: d[v]=d[u]+1; q.append(v)
        D[s]=d
    return D

def pairs(ids): return list(itertools.combinations(sorted(ids),2))
def mean_pair(ids,D):
    ds=[D[a].get(b) for a,b in pairs(ids)]
    if not ds or any(d is None for d in ds): return None
    return statistics.mean(ds)
def scope_stats(ps,D):
    out={}
    for label in ('same','cross'):
        selected=[(a,b) for a,b in ps if (course(a)==course(b))==(label=='same')]
        ds=[D[a].get(b) for a,b in selected]
        reach=[d for d in ds if d is not None]
        out[label]={'n_pairs':len(ds),'unreachable':len(ds)-len(reach),'mean_reachable':statistics.mean(reach) if reach else None}
    return out

def summary(es,vertices=V):
    D=distances(es,vertices); ps=pairs(vertices)
    ds=[D[a].get(b) for a,b in ps]; good=[d for d in ds if d is not None]
    remain=set(vertices); c=0
    while remain:
        s=min(remain); remain-=set(D[s]); c+=1
    m=sum(a in vertices and b in vertices for a,b in es)
    return {'n':len(vertices),'m':m,'components':c,'cycle_rank':m-len(vertices)+c,
            'density':m/len(ps),'unreachable':len(ds)-len(good),
            'mean_reachable':statistics.mean(good),'diameter_reachable':max(good),
            'global_efficiency':sum(0 if d is None else 1/d for d in ds)/len(ds)}
D0,D1,Dh0,Dh1=map(distances,(base,aug,hist_base,hist_full))
assert all(len(d)==len(V) for d in D0.values()), 'Baseline disconnected: use efficiency rather than mean.'
req=sorted(set(G.APP_REQ))
case_sets={c['id']:sorted({b for a,b in req if a in c['apps']}) for c in G.CASES}
pool={c:sorted(n for n in V if course(n)==c) for c in sorted({course(n) for n in V})}
def null(ids,D,matched,seed):
    rng=random.Random(seed); counts=Counter(map(course,ids)); vals=[]
    for _ in range(R):
        sample = sum((rng.sample(pool[c],counts[c]) for c in sorted(counts)),[]) if matched else rng.sample(V,len(ids))
        vals.append(mean_pair(sample,D))
    obs=mean_pair(ids,D); vals.sort(); mu=statistics.mean(vals); sd=statistics.pstdev(vals)
    return {'mean':mu,'sd':sd,'q025':vals[int(.025*R)],'q975':vals[int(.975*R)],
            'z_descriptive':(obs-mu)/sd if sd else None,
            'p_upper_mc':(1+sum(v>=obs for v in vals))/(R+1)}
rows=[]
for i,c in enumerate(G.CASES):
    ids=case_sets[c['id']]
    row={'id':c['id'],'name':c['name'],'needs':ids,'n':len(ids),'courses':len(set(map(course,ids))),
         'public_direct':sum(course(n) in PUBLIC for n in ids),
         'historical_base':mean_pair(ids,Dh0),'historical_aug':mean_pair(ids,Dh1),
         'baseline':mean_pair(ids,D0),'augmented':mean_pair(ids,D1)}
    row['reduction']=row['baseline']-row['augmented']
    row['uniform_base']=null(ids,D0,False,SEED+i)
    row['course_matched_base']=null(ids,D0,True,SEED+100+i)
    rows.append(row)
# Holm familywise correction, descriptive randomization inference conditional on this fixed graph.
order=sorted(range(len(rows)),key=lambda i:rows[i]['course_matched_base']['p_upper_mc'])
prev=0
for rank,i in enumerate(order):
    prev=max(prev,min(1,(len(rows)-rank)*rows[i]['course_matched_base']['p_upper_mc']))
    rows[i]['matched_holm_p']=prev

# Equal case weight. Greedy restricted candidate set, not globally optimal, no pedagogical effectiveness claim.
def objective(D): return statistics.mean(mean_pair(ids,D) for ids in case_sets.values())
def add_distance(D,e):
    u,v=e
    return {a:{b:min(D[a][b],D[a][u]+1+D[v][b],D[a][v]+1+D[u][b]) for b in V} for a in V}
def obj_added(D,e):
    u,v=e
    return statistics.mean(statistics.mean(min(D[a][b],D[a][u]+1+D[v][b],D[a][v]+1+D[u][b])
                           for a,b in pairs(ids)) for ids in case_sets.values())
chosen=[]; current=D0; greedy=[{'budget':0,'mean_case_distance':objective(D0),'edge':None}]
for k in range(1,min(8,len(candidates))+1):
    best=min((e for e in candidates if e not in chosen), key=lambda e:(obj_added(current,e),e))
    current=add_distance(current,best); chosen.append(best)
    greedy.append({'budget':k,'mean_case_distance':objective(current),'edge':best})
# Random valid candidate choices under the same edge budget; 200 repetitions, endpoints retained.
random_control=[]; rng=random.Random(SEED+500)
for k in (1,3,5,8):
    vals=[]
    for _ in range(200):
        D=distances(base|set(rng.sample(candidates,k))); vals.append(objective(D))
    vals.sort(); random_control.append({'budget':k,'mean':statistics.mean(vals),'q025':vals[5],'q975':vals[194]})
# Synthetic node-budget demonstration: path/star same n,m; long chord added to path.
synV=[str(i) for i in range(30)]
path={edge(str(i),str(i+1)) for i in range(29)}
star={edge('0',str(i)) for i in range(1,30)}
# Helper summary has vertex filtering, independent of course labels.
synthetic={name:summary(es,synV) for name,es in [('path',path),('star',star),('path_plus_chord',path|{edge('0','29')})]}
nonpublic=Counter(b for a,b in req if course(b) not in PUBLIC)
freq_by_course=Counter()
for b,f in nonpublic.items(): freq_by_course[course(b)]+=f
all_case_pairs=sorted(set(p for ids in case_sets.values() for p in pairs(ids)))
result={'metadata':{'seed':SEED,'random_samples':R,'source_sha256':hashlib.sha256((ROOT/'knowledge_graph/graph_def.py').read_bytes()).hexdigest(),
        'interpretation':'Illustrative encoded graph; no observed student outcomes; unweighted undirected distances.'},
        'network':{name:summary(es) for name,es in [('historical_base',hist_base),('historical_aug',hist_full),('baseline',base),('augmented',aug)]},
        'courses':{c:summary(edges(raw_pre),[n for n in V if course(n)==c]) for c in sorted(PUBLIC)},
        'overwritten_pre_relations':sorted(raw_cross&base),'rejected_cross':sorted(rejected),
        'candidate_edges':candidates,'cases':rows,'synthetic':synthetic,
        'scope_deduplicated_cases':{'baseline':scope_stats(all_case_pairs,D0),'augmented':scope_stats(all_case_pairs,D1)},
        'nonpublic':{'unique':len(nonpublic),'req_edge_count':sum(nonpublic.values()),'by_course':dict(freq_by_course),
                    'excluding_FUN_unique':sum(course(n)!='FUN' for n in nonpublic),
                    'excluding_FUN_req_edges':sum(f for n,f in nonpublic.items() if course(n)!='FUN')},
        'greedy':greedy,'random_candidate_control':random_control}
(OUT/'validation_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'case_revalidation.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(['案例','名称','直接需求数','课程数','公共课直接标注数','历史去cross距离','恢复多关系后基线距离','增强距离','缩短','均匀零模型上尾p','课程匹配零模型上尾p','Holm校正p'])
    for r in rows:w.writerow([r['id'],r['name'],r['n'],r['courses'],r['public_direct'],r['historical_base'],r['baseline'],r['augmented'],r['reduction'],r['uniform_base']['p_upper_mc'],r['course_matched_base']['p_upper_mc'],r['matched_holm_p']])
with (OUT/'shortcut_candidates.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['源','目标','源名称','目标名称','基线距离','贪心选择次序'])
    for a,b in candidates:w.writerow([a,b,N[a]['name'],N[b]['name'],D0[a][b],chosen.index((a,b))+1 if (a,b) in chosen else ''])
# Save DOCX paragraph text for reading; standard OOXML, no editing the original.
doc=ROOT/'观点与假设.docx'
if doc.exists():
    with zipfile.ZipFile(doc) as z: xml=ET.fromstring(z.read('word/document.xml'))
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    paragraphs=[''.join(p.itertext()) for p in []]  # text is selected only from w:t below
    paragraphs=[''.join(t.text or '' for t in p.findall('.//w:t',ns)) for p in xml.findall('.//w:p',ns)]
    (OUT/'观点与假设_提取文本.txt').write_text('\n'.join(paragraphs),encoding='utf-8')
print(json.dumps({k:result[k] for k in ('network','courses','nonpublic','overwritten_pre_relations','synthetic','greedy','random_candidate_control')},ensure_ascii=False,indent=2))
print('CASES',[(r['id'],round(r['baseline'],3),round(r['augmented'],3),round(r['course_matched_base']['p_upper_mc'],4)) for r in rows])
