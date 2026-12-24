import importlib.util,json,subprocess,random,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('m',root/'closed_form_mcp.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=(root/'web/index.html').read_text();js=s[s.index('function checkRuleObservations'):s.index('function showRuleObservations')]
bin=root/'closed_forms'
def br(v,rs):
 q=subprocess.run(['node','-e',js+"\nconst i=JSON.parse(require('fs').readFileSync(0,'utf8')); try{console.log(JSON.stringify(ambiguityWitness(checkRuleObservations(i.v,i.raw),i.v)))}catch(e){console.log(JSON.stringify({rejected:true}))}"],input=json.dumps({'v':list(map(str,v)),'raw':'\n'.join(f'{n} {y}' for n,y in rs)}),text=True,capture_output=True,check=True);return json.loads(q.stdout)
def core(v,rs):
 return m.call_core(bin,'closed_form_ambiguity',dict(y0=str(v[0]),d0=str(v[1]),c=str(v[2]),observations=[[str(n),str(y)] for n,y in rs]))
rng=random.Random(61224);count=0;bad=0
for k in [1,2,3,5,8,16,64,128]:
 for j in range(3):
  ns=rng.sample(range(10001),k) if j else list(range(k))
  v=tuple(rng.randint(-100000,100000) for _ in range(3))
  q=lambda n:v[0]+n*v[1]+v[2]*n*(n-1)//2
  rs=[(n,q(n)) for n in ns];a=core(v,rs);assert a==br(v,rs)
  w=a['witness'];n=int(w['index']);p=math.prod(n-i for i in ns)
  assert n not in ns and p and int(w['difference'])==p and int(w['declared_prediction'])==q(n) and int(w['alternative_prediction'])==q(n)+p and all(math.prod(i-z for z in ns)==0 for i in ns) and not a['proof']
  assert core(v,list(reversed(rs)))==a
  rs[0]=(rs[0][0],rs[0][1]+1);b=core(v,rs);assert b==br(v,rs) and b['witness'] is None and not b['proof'];bad+=1
  count+=1
for rs in ([],[(1,1),(1,1)],[(-1,1)],[(10001,1)]):
 try:a=core((0,1,2),rs);assert a.get('status') not in ('finite_observations_underdetermine_rule','rule_conflicts_with_observations')
 except ValueError:pass
 assert br((0,1,2),rs)=={'rejected':True}
 bad+=1
print(json.dumps(dict(valid_cases=count,conflicts_or_invalid=bad,native_core_unchanged=True,proof_flag=False,parity='native declared predictor / MCP / offline browser / independent product arithmetic')))
