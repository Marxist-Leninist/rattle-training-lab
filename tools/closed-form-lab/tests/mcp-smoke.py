from pathlib import Path
import json,os,subprocess,sys,time,urllib.request
root=Path(__file__).resolve().parents[1]
port=39981
args=[sys.executable,str(root/'closed_form_mcp.py'),'--port',str(port)]
p=subprocess.Popen(args)
base=f'http://127.0.0.1:{port}'
def post(method,params):
    b=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode()
    with urllib.request.urlopen(urllib.request.Request(base+'/mcp',data=b,headers={'Content-Type':'application/json'}),timeout=5) as r:
        return json.load(r)['result']
try:
    for t in range(25):
        try:
            with urllib.request.urlopen(base+'/',timeout=1) as r: html=r.read()
            break
        except OSError:
            if t==24:raise
            time.sleep(.06)
    assert html==(root/'web/index.html').read_bytes()
    assert {t['name'] for t in post('tools/list',{})['tools']}=={'closed_form_fit','closed_form_affine','closed_form_quadratic','closed_form_check_quadratic_rule','closed_form_ambiguity'}
    learn=[[x,x*x] for x in range(1,9)]
    for y,status in [(100,'heldout_pass'),(101,'heldout_fail')]:
        out=post('tools/call',{'name':'closed_form_fit','arguments':{'train':learn,'holdout':[[10,y]]}})
        x=json.loads(out['content'][0]['text'])
        assert x['status']==status and x['proof'] is False and x['cases'][0]['prediction']=='100',x
    out=post('tools/call',{'name':'closed_form_affine','arguments':{'a':1,'b':3,'y0':2,'steps':10000}})
    assert json.loads(out['content'][0]['text'])['status']=='certified_step_with_induction'
    print("Byte-identical human page, MCP tool list, square pass, heldout counterexample, scoped recurrence certificate: PASS")
finally:
    p.terminate();p.wait(timeout=5)
