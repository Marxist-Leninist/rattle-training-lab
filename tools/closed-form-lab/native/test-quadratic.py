from pathlib import Path
import json,random,subprocess,sys
exe=Path(sys.argv[1]).resolve();local=Path(__file__).resolve().parent
def call(*args,rc=0):
 p=subprocess.run([exe,*map(str,args)],cwd=local,text=True,capture_output=True,check=False)
 assert p.returncode==rc,(args,p.returncode,p.stdout,p.stderr)
 q=json.loads(p.stdout);assert q['schema']=='rattle.closed_form.v1'
 return q
def check(y,d,c,n):
 q=call('quadratic-json',y,d,c,n);a,b=y,d
 for _ in range(n):a,b=a+b,b+c
 assert int(q['last_value'])==a==y+n*d+c*n*(n-1)//2
 assert int(q['last_difference'])==b==d+c*n
 assert q['checked']==n+1
 assert q['proof']==all(0<=x<=10**9 for x in (y,d,c))
 return q
g=random.Random(36819)
for i in range(160):
 a=[g.randint(-10**8,10**8) for _ in range(3)] if i%2 else [g.randint(0,10**9) for _ in range(3)]
 check(*a,g.randint(0,800))
ex=[check(0,1,2,10000),check(10**9,10**9,10**9,10000),check(-17,19,-4,10000),check(-2**127,2**127-1,-2**127,1)]
ok=call('quadratic-check-json',0,1,2,'observations-match.tsv');assert not ok['proof'] and ok['matches']==6
wrong=call('quadratic-check-json',0,1,2,'observations-contradict.tsv',rc=1)
assert wrong['status']=='recurrence_counterexample' and not wrong['proof']
assert [{k:v for k,v in x.items() if k!='matches'} for x in wrong['cases'] if not x['matches']]==[dict(n='10', observed='101', predicted='100')]
assert call('quadratic-json',2**127-1,1,0,10,rc=1)['status']=='integer_overflow'
assert call('quadratic-json',0,1,2,10001,rc=1)['status']=='invalid_step_count'
print(json.dumps({'random_cases':160,'edge_cases':len(ex),'known_square_receipt':ex[0],'max_certified_receipt':ex[1],
                  'signed_example':ex[2],'concrete_observation_failure':wrong,'overflow_and_bad_steps_rejected':True},indent=2))
