"""Native CLI, actual MCP adapter, and exact offline JS declared-rule parity."""
import json, pathlib, subprocess, tempfile, random, sys, importlib.util
P=pathlib.Path; root=P(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("cfl",root/"closed_form_mcp.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
binary=root/"closed_forms"
page=(root/"web/index.html").read_text()
script=page.split("<script>")[1].split("</script>")[0]
js=script[script.index("function checkRuleObservations"):script.index("function showRuleObservations")]
def browser(values,rows):
    p=subprocess.run(["node","-e",js+"\nconst i=JSON.parse(require('fs').readFileSync(0,'utf8'));try{console.log(JSON.stringify(checkRuleObservations(i.values,i.raw)))}catch(e){console.log(JSON.stringify({rejected:true}))}"],input=json.dumps({"values":list(map(str,values)),"raw":"\n".join(", ".join(map(str,r)) for r in rows)}),text=True,capture_output=True,check=True)
    return json.loads(p.stdout)
def native(values,rows):
    with tempfile.TemporaryDirectory() as temp:
        f=P(temp)/"rows.tsv";f.write_text("".join("\t".join(map(str,r))+"\n" for r in rows))
        p=subprocess.run([str(binary),"quadratic-check-json",*map(str,values),str(f)],text=True,capture_output=True,timeout=4)
        return json.loads(p.stdout)
def oracle(values,rows):
    y,d,c=values;a=[];q=y;delta=d
    for n in range(max(int(r[0]) for r in rows)+1):
        a.append(q);q+=delta;delta+=c
    cases=[dict(n=str(n),observed=str(obs),predicted=str(a[n]),matches=obs==a[n]) for n,obs in rows]
    best=min((x for x in cases if not x["matches"]),key=lambda x:int(x["n"]),default=None)
    witness=None if best is None else dict(index=best["n"],observed=best["observed"],predicted=best["predicted"],residual=str(int(best["observed"])-int(best["predicted"])),scope="supplied_observations_only")
    k=sum(x["matches"] for x in cases)
    return dict(schema="rattle.closed_form.v1",status="observations_match" if k==len(cases) else "recurrence_counterexample",proof=False,checked=len(cases),matches=k,cases=cases,smallest_counterexample=witness)
def adapter(v,r):return m.call_core(binary,"closed_form_check_quadratic_rule",dict(y0=str(v[0]),d0=str(v[1]),c=str(v[2]),observations=[[str(x),str(y)] for x,y in r]))
cases=[((0,1,2),[(10,101),(2,5),(0,0)]),((0,1,2),[(10,100),(2,4),(0,0)]),((-7,-5,-3),[(10000,0),(0,-7),(1,-12)]),((10**29,-10**29,10**29),[(10000,0),(0,10**29),(2,-3)]),((0,0,0),[(n,0) for n in range(128)])]
rng=random.Random(61223)
for _ in range(30):
    v=tuple(rng.randint(-10000000,10000000) for j in range(3));ns=rng.sample(range(10001),rng.randint(1,12));a=[]
    for n in ns:
        y=v[0]+n*v[1]+v[2]*n*(n-1)//2
        a.append((n,y+(rng.choice([-3,0,0,4]))))
    cases.append((v,a))
total=0
for v,r in cases:
    expected=oracle(v,r);x=adapter(v,r);b=browser(v,r);n=native(v,r)
    assert expected==x==b,(v,r,x,b,expected)
    assert n=={k:w for k,w in expected.items() if k!="smallest_counterexample"}
    total+=len(r)
bad=[((0,1,2),[(2,4),(2,5)]),((0,1,2),[(-1,0)]),((0,1,2),[(10001,0)]),((0,1,2),[]),((0,1,2),[(n,0) for n in range(129)]),((10**30,0,0),[(0,0)]),((0,0,0),[(0,"1/2")])]
for v,r in bad:
    try:x=adapter(v,r);assert x.get("status") not in ("observations_match","recurrence_counterexample") and x.get("proof")==False
    except ValueError:pass
    assert browser(v,r)=={"rejected":True}
wire=m.rpc({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}},binary)
assert wire["result"]["serverInfo"]["version"]=="0.2.2"
wire=m.rpc({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"closed_form_check_quadratic_rule","arguments":{"y0":0,"d0":1,"c":2,"observations":[[10,101],[2,5],[0,0]]}}},binary)
assert json.loads(wire["result"]["content"][0]["text"])==oracle(cases[0][0],cases[0][1])
print(json.dumps(dict(valid_cases=len(cases),observation_rows=total,negative_cases=len(bad),wire=True,proof=False,parity="native, MCP, offline JS and iterative oracle")))
