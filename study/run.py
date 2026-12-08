"""Exact finite-state reimplementation of the paper and fixed-budget allocation policies."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
import hashlib, json, platform, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EDGES=[(a,b) for a in range(5) for b in range(a+1,5)]
EDGE={e:1<<i for i,e in enumerate(EDGES)}
def bit(a,b):return EDGE[tuple(sorted((a,b)))]
@lru_cache(None)
def matching(mask,active=31):
 if not active:return 0
 a=(active&-active).bit_length()-1; rest=active&~(1<<a)
 best=matching(mask,rest)
 for b in range(a+1,5):
  if rest>>b&1 and mask&bit(a,b):best=max(best,1+matching(mask,rest&~(1<<b)))
 return best

def enumerate_graph(mask,method):
 @lru_cache(None)
 def rec(active):
  if not active:return {(0,0):F(1)}
  vs=[i for i in range(5) if active>>i&1];out=defaultdict(F)
  neighbors={a:[b for b in vs if b!=a and mask&bit(a,b)] for a in vs}
  for pivot in vs:
   c=neighbors[pivot]; remaining=active&~(1<<pivot)
   for v in c:remaining&=~(1<<v)
   suffix=rec(remaining)
   choices=[neighbors[v] for v in c]
   denom=len(vs)
   for x in choices:denom*=len(x)
   for targets in product(*choices):
    first=dict(zip(c,targets)); sampled=0
    for v,t in first.items():sampled|=bit(v,t)
    eligible=[v for v in c if len(neighbors[v])>1]
    extras=[(0,F(1))]
    if method!='paper' and eligible:
     if method=='degree':donors=[min(eligible,key=lambda v:(-len(neighbors[v]),v))]
     elif method=='collision':
      count=Counter(targets); most=max(count[first[v]] for v in eligible)
      donors=[min(v for v in eligible if count[first[v]]==most)] if most>=2 else eligible
     else:donors=eligible
     extras=[]
     for v in donors:
      opts=[b for b in neighbors[v] if b!=first[v]]
      for b in opts:extras.append((bit(v,b),F(1,len(donors)*len(opts))))
    requests=len(c)+int(method!='paper' and bool(eligible))
    for extra,pe in extras:
     for (tail,cost),ps in suffix.items():out[(sampled|extra|tail,requests+cost)]+=pe*ps/denom
  return dict(out)
 return rec(31)

def rational(x):return [x.numerator,x.denominator]
def build(mask):
 optimum=matching(mask);methods={}
 for method in ['paper','uniform','degree','collision']:
  dist=enumerate_graph(mask,method)
  assert sum(dist.values())==1
  success=sum((p for (edges,cost),p in dist.items() if matching(edges)==optimum),F())
  expected=sum((p*matching(edges) for (edges,cost),p in dist.items()),F())
  requests=sum((p*cost for (edges,cost),p in dist.items()),F())
  methods[method]={'success':rational(success),'expected_size':rational(expected),'ratio':rational(expected/optimum),'requests':rational(requests),'outcomes':[{'edges':e,'requests':c,'probability':rational(p),'matching':matching(e)} for (e,c),p in sorted(dist.items())]}
 return {'id':mask,'edges':[list(e) for i,e in enumerate(EDGES) if mask>>i&1],'optimum':optimum,'methods':methods}
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
 for name,digest in json.loads((ROOT/'SCIENTIFIC_SEAL.json').read_text()).items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
 start=time.monotonic();rows=[]
 for mask in json.loads((ROOT/'inputs/cohort.json').read_text())['graph_masks']:
  assert time.monotonic()-start<300,'Frozen 300-second budget exceeded'
  row=build(mask);rows.append(row);(out/f'{mask:04}.json').write_text(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n')
  if mask%128==0:print('completed',mask,flush=True)
 def value(r,m,k):return F(*r['methods'][m][k])
 summary={'graphs':len(rows),'comparisons':{}}
 for control in ['uniform','degree','paper']:
  deltas=[value(r,'collision','success')-value(r,control,'success') for r in rows]
  summary['comparisons'][control]={'improved':sum(x>0 for x in deltas),'tied':sum(x==0 for x in deltas),'worse':sum(x<0 for x in deltas),'mean_success_delta':rational(sum(deltas,F())/len(rows)),'minimum_delta':rational(min(deltas)),'maximum_delta':rational(max(deltas))}
 summary['means']={m:{k:rational(sum((value(r,m,k) for r in rows),F())/len(rows)) for k in ['success','expected_size','ratio','requests']} for m in ['paper','uniform','degree','collision']}
 (out/'summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
 (out.parent/(out.name+'-runtime.json')).write_text(json.dumps({'seconds':time.monotonic()-start,'python':platform.python_version(),'platform':platform.platform()},indent=2)+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
