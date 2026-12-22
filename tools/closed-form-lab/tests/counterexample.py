import itertools,json,subprocess,sys,tempfile,os
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import closed_form_mcp as m
work=tempfile.TemporaryDirectory()
os.chdir(work.name)
train=[[n,n*n] for n in range(5)]
fixtures=[(train,list(xs)) for xs in itertools.permutations([[10,0],[9,2],[-2,7],[7,49]])]
fixtures += [(train,[[6,36],[7,49]]),([[n,0] for n in range(5)],[[9007199254740993,1],[9007199254740992,-2]])]
def tsv(rows):return ''.join(f'{x}\t{y}\n' for x,y in rows)
browser_payload=[dict(train=tsv(a),holdout=tsv(b)) for a,b in fixtures]
browser_payload.append(dict(train='0, 0\n2, 1\n4, 2',holdout='5, 0\n3, -1/2'))
browser=json.loads(subprocess.check_output(['node',str(root/'tests/counterexample-node.js'),str(root/'web/index.html')],input=json.dumps(browser_payload).encode()))
for i,(a,b) in enumerate(fixtures):
    args={'train':a,'holdout':b,'max_degree':2}
    req={'id':1,'method':'tools/call','params':{'name':'closed_form_fit','arguments':args}}
    res=m.rpc(req,root/'closed_forms')
    assert not res['result']['isError'],res
    out=json.loads(res['result']['content'][0]['text'])
    assert out['proof'] is False
    Path('x.tsv').write_text(tsv(a))
    Path('y.tsv').write_text(tsv(b))
    native=subprocess.run([str(root/'closed_forms'),'fit-json','x.tsv','y.tsv','2'],capture_output=True,check=False); raw=json.loads(native.stdout)
    assert out.pop('smallest_counterexample')==browser[i],(out,browser[i])
    assert out==raw
    assert [x['x'] for x in raw['cases']]==[str(x) for x,y in b]
assert browser[-1]=={'index':'3','observed':'-1/2','predicted':'3/2','residual':'-2','scope':'supplied_holdouts_only'}
assert len({json.dumps(i,sort_keys=True) for i in browser[:24]})==1
print(json.dumps({'shared_native_mcp_browser':len(fixtures),'browser_exact_rational':1,'unchanged_native_cases_and_proof_flags':True,'note':'Selection applies only to supplied holdouts.'}))
