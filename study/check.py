"""Independent permutation-based reference and exhaustive edge-subset matching checks."""
import argparse,json,itertools,hashlib,time
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
E=list(itertools.combinations(range(5),2))
def maximum(mask):
 best=0
 sub=mask
 while sub:
  used=[];valid=True
  for i,(a,b) in enumerate(E):
   if sub&(1<<i):
    if a in used or b in used:valid=False;break
    used.extend([a,b])
  if valid:best=max(best,len(used)//2)
  sub=(sub-1)&mask
 return best
MATCH=[maximum(i) for i in range(1024)]
def ref(graph,policy):
 edges=[e for i,e in enumerate(E) if graph&(1<<i)];total=defaultdict(Fraction)
 def visit(order,active,chosen,requests,prob):
  if not active:
   code=sum(1<<E.index(e) for e in set(chosen));total[(code,requests)]+=prob;return
  pivot=next(v for v in order if v in active)
  def nbr(v):return [b if a==v else a for a,b in edges if v in (a,b) and a in active and b in active]
  group=sorted(nbr(pivot));nextactive=active-{pivot}-set(group)
  lists=[nbr(v) for v in group];denom=1
  for choices in lists:denom*=len(choices)
  for targets in itertools.product(*lists):
   selected=[tuple(sorted((v,w))) for v,w in zip(group,targets)]
   eligible=[v for v in group if len(nbr(v))>=2]
   if policy=='paper' or not eligible:visit(order,nextactive,chosen+selected,requests+len(group),prob/denom);continue
   if policy=='uniform':donors=eligible
   elif policy=='degree':
    d=max(len(nbr(v)) for v in eligible);donors=[min(v for v in eligible if len(nbr(v))==d)]
   else:
    counts={v:targets.count(targets[group.index(v)]) for v in eligible};n=max(counts.values());donors=[min(v for v in eligible if counts[v]==n)] if n>=2 else eligible
   for donor in donors:
    candidates=[v for v in nbr(donor) if v!=targets[group.index(donor)]]
    for t in candidates:visit(order,nextactive,chosen+selected+[tuple(sorted((donor,t)))],requests+len(group)+1,prob/(denom*len(donors)*len(candidates)))
 for order in itertools.permutations(range(5)):visit(order,set(range(5)),[],0,Fraction(1,120))
 return total

def validate(row):
 graph=row['id'];assert row['edges']==[list(e) for i,e in enumerate(E) if graph>>i&1];assert row['optimum']==MATCH[graph]
 budgets={}
 for method,record in row['methods'].items():
  mass=Fraction();expected=Fraction();success=Fraction();requests=Fraction();budget=defaultdict(Fraction);seen=set()
  for o in record['outcomes']:
   edges=o['edges'];cost=o['requests'];p=Fraction(*o['probability']);assert edges&~graph==0 and p>0 and 0<=cost<=8;assert (edges,cost) not in seen;seen.add((edges,cost))
   assert o['matching']==MATCH[edges]<=row['optimum'];mass+=p;expected+=p*MATCH[edges];success+=p*(MATCH[edges]==row['optimum']);requests+=p*cost;budget[cost]+=p
  assert mass==1
  assert expected==Fraction(*record['expected_size']);assert expected/row['optimum']==Fraction(*record['ratio']);assert success==Fraction(*record['success']);assert requests==Fraction(*record['requests']);budgets[method]=dict(budget)
 assert budgets['uniform']==budgets['degree']==budgets['collision']
 assert Fraction(*row['methods']['collision']['success'])>=Fraction(*row['methods']['paper']['success'])
 return True

def main():
 parser=argparse.ArgumentParser();parser.add_argument('directory');args=parser.parse_args();directory=Path(args.directory);start=time.monotonic();rows=[json.loads(f.read_text()) for f in sorted(directory.glob('[0-9]*.json'))];assert len(rows)==1023
 for row in rows:validate(row)
 masks={1,3,7,15,31,63,127,255,511,1023}|set(range(31,1024,31))
 checked=0
 for row in rows:
  if row['id'] not in masks:continue
  for method,record in row['methods'].items():
   actual={(o['edges'],o['requests']):Fraction(*o['probability']) for o in record['outcomes']}
   assert actual==ref(row['id'],method),(row['id'],method);checked+=1
 mutations=[]
 for field in ['probability','matching','edges','requests']:
  row=json.loads(json.dumps(rows[-1]));o=row['methods']['collision']['outcomes'][0]
  if field=='probability':o[field]=[1,1]
  elif field=='matching':o[field]=99
  elif field=='edges':o[field]=1024
  else:o[field]=99
  try:validate(row)
  except (AssertionError,KeyError,IndexError):mutations.append(field)
  else:raise AssertionError('corruption not rejected: '+field)
 for field in ['expected_size','success','ratio','requests']:
  row=json.loads(json.dumps(rows[-1]));row['methods']['collision'][field]=[99,1]
  try:validate(row)
  except AssertionError:mutations.append(field)
  else:raise AssertionError('corruption not rejected: '+field)
 assert MATCH[0]==0 and MATCH[1]==1 and MATCH[1023]==2
 from run import enumerate_graph
 fixtures=[0,1,19,145,15,1023]
 for graph in fixtures:
  for method in ['paper','uniform','degree','collision']:
   assert enumerate_graph(graph,method)==ref(graph,method),(graph,method)
 summary=json.loads((directory/'summary.json').read_text())
 for control in ['uniform','degree','paper']:
  deltas=[Fraction(*r['methods']['collision']['success'])-Fraction(*r['methods'][control]['success']) for r in rows]
  c=summary['comparisons'][control]
  assert c['improved']==sum(x>0 for x in deltas) and c['worse']==sum(x<0 for x in deltas) and c['tied']==sum(x==0 for x in deltas)
  assert Fraction(*c['mean_success_delta'])==sum(deltas)/1023
  assert Fraction(*c['minimum_delta'])==min(deltas) and Fraction(*c['maximum_delta'])==max(deltas)
 for method,metrics in summary['means'].items():
  for key,value in metrics.items():assert Fraction(*value)==sum(Fraction(*r['methods'][method][key]) for r in rows)/1023
 report={'analytic_fixture_distributions':24,'summary_recomputed':True,'graphs_checked':len(rows),'matching_masks_independently_checked':1024,'permutation_reference_graphs':len(masks),'permutation_reference_method_distributions':checked,'mutations_rejected':mutations,'seconds':time.monotonic()-start}
 (directory.parent/(directory.name+'-independent.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
