#!/usr/bin/env python3
"""Small read-only MCP adapter. It never executes caller-supplied code."""
import argparse
import ipaddress
import json
import os
import re
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_BODY = 24_576
MAX_ROWS = 128
INTPAT = re.compile(r"^[+-]?[0-9]{1,30}$")
INT = {"oneOf": [{"type":"integer"}, {"type":"string","pattern":INTPAT.pattern}]}
ROWS = {"type":"array","maxItems":MAX_ROWS,"items":{"type":"array","minItems":2,"maxItems":2,"items":INT}}
ANN = {"readOnlyHint":True,"destructiveHint":False,"idempotentHint":True,"openWorldHint":False}
TOOLS = [
    {"name":"closed_form_quadratic","description":"Check the closed form from declared constant second difference y[n+1]=y[n]+d[n], d[n+1]=d[n]+c. Report scope of the checked bounded arithmetic lemmas separately from finite evidence.","inputSchema":{"type":"object","required":["y0","d0","c","steps"],"additionalProperties":False,"properties":{"y0":INT,"d0":INT,"c":INT,"steps":{"type":"integer","minimum":0,"maximum":10000}}},"annotations":ANN},
    {"name":"closed_form_check_quadratic_rule","description":"Check observations against an explicitly declared constant second difference. Matching observations are not proof that the sequence follows the rule.","inputSchema":{"type":"object","required":["y0","d0","c","observations"],"additionalProperties":False,"properties":{"y0":INT,"d0":INT,"c":INT,"observations":ROWS}},"annotations":ANN},
    {"name":"closed_form_ambiguity","description":"Construct a distinct polynomial agreeing on every supplied observation but disagreeing at an unobserved index. This is a finite-data ambiguity witness, not a proof that either describes an unknown sequence.","inputSchema":{"type":"object","required":["y0","d0","c","observations"],"additionalProperties":False,"properties":{"y0":INT,"d0":INT,"c":INT,"observations":ROWS}},"annotations":ANN},
    {"name":"closed_form_fit","description":"Fit a Newton polynomial to equally spaced integer training points and check separate holdouts. Decimal strings preserve exact values. Passing a holdout is not proof.","inputSchema":{"type":"object","required":["train","holdout"],"additionalProperties":False,"properties":{"train":ROWS,"holdout":ROWS,"max_degree":{"type":"integer","minimum":0,"maximum":8}}},"annotations":ANN},
    {"name":"closed_form_affine","description":"Check the exact formula for y[k+1]=a*y[k]+b. For a bounded nonnegative arithmetic progression, report the separate checked base/step certificate and its scope. Other checks are finite only.","inputSchema":{"type":"object","required":["a","b","y0","steps"],"additionalProperties":False,"properties":{"a":INT,"b":INT,"y0":INT,"steps":{"type":"integer","minimum":0,"maximum":10000}}},"annotations":ANN},
]
def num(x):
    if type(x) not in (int,str) or not INTPAT.fullmatch(str(x)):
        raise ValueError("Expected signed decimal integers of up to 30 digits.")
    return str(int(x))
def small(x, lower, upper):
    if type(x) is not int or not lower <= x <= upper:
        raise ValueError(f"Expected an integer in {lower}..{upper}.")
    return str(x)
def keys(args, need, optional=frozenset()):
    if not isinstance(args,dict) or not need <= set(args) <= need|optional:
        raise ValueError("Unexpected or missing argument fields.")
def rows(x, minimum):
    if not isinstance(x,list) or not minimum<=len(x)<=MAX_ROWS:
        raise ValueError(f"Expected {minimum}..{MAX_ROWS} rows.")
    if any(not isinstance(r,list) or len(r)!=2 for r in x):
        raise ValueError("A row is [x, y].")
    return "".join(f"{num(a)}\t{num(b)}\n" for a,b in x)
def smallest_holdout_mismatch(cases):
    """Summarize native disagreements without changing or discarding their order."""
    best = min((case for case in cases if case.get("matches") is False),
               key=lambda case: int(case["x"]), default=None)
    if best is None:
        return None
    return {"index": best["x"], "observed": best["expected"],
            "predicted": best["prediction"],
            "residual": str(int(best["expected"]) - int(best["prediction"])),
            "scope": "supplied_holdouts_only"}


def ambiguity_witness(result, y0, d0, c):
    """Construct distinct polynomial agreeing on every supplied matching point."""
    if result.get("status") != "observations_match":
        return {"status":"rule_conflicts_with_observations","proof":False,"witness":None}
    factors=sorted(int(x["n"]) for x in result["cases"])
    if not factors or len(factors)>MAX_ROWS or len(set(factors))!=len(factors):
        raise ValueError("Invalid observation set.")
    seen=set(factors)
    n=next(i for i in range(len(factors)+1) if i not in seen)
    q=int(y0)+n*int(d0)+int(c)*n*(n-1)//2
    p=1
    for i in factors:p*=n-i
    if p==0:raise ValueError("Invalid witness.")
    return {"status":"finite_observations_underdetermine_rule","proof":False,"witness":{
      "index":str(n),"declared_prediction":str(q),"alternative_prediction":str(q+p),
      "difference":str(p),"zero_factors":[str(i) for i in factors],
      "alternative_formula":"declared(n)+product(n-i for i in zero_factors)",
      "scope":"polynomial_alternative_agrees_on_supplied_observations_only"}}

def call_core(binary, name, args):
    if name=="closed_form_fit":
        keys(args,{"train","holdout"},{"max_degree"})
        learn=rows(args["train"],3); unseen=rows(args["holdout"],1)
        degree=small(args.get("max_degree",2),0,8)
        with tempfile.TemporaryDirectory(prefix="closed-form-") as td:
            tr,va=Path(td)/"train.tsv",Path(td)/"holdout.tsv"
            tr.write_text(learn,encoding="ascii")
            va.write_text(unseen,encoding="ascii")
            result=run(binary,["fit-json",str(tr),str(va),degree])
        if result.get("status") in ("heldout_pass", "heldout_fail") and isinstance(result.get("cases"), list):
            result["smallest_counterexample"] = smallest_holdout_mismatch(result["cases"])
        return result
    if name=="closed_form_affine":
        keys(args,{"a","b","y0","steps"})
        return run(binary,["affine-json",num(args["a"]),num(args["b"]),num(args["y0"]),small(args["steps"],0,10000)])
    if name=="closed_form_quadratic":
        keys(args,{"y0","d0","c","steps"})
        return run(binary,["quadratic-json",num(args["y0"]),num(args["d0"]),num(args["c"]),small(args["steps"],0,10000)])
    if name=="closed_form_ambiguity":
        keys(args,{"y0","d0","c","observations"})
        r=call_core(binary,"closed_form_check_quadratic_rule",args)
        if r.get("status") not in ("observations_match","recurrence_counterexample"):
            return r
        a=ambiguity_witness(r,args["y0"],args["d0"],args["c"])
        if a["witness"] is not None:
            n=int(a["witness"]["index"])
            probe=call_core(binary,"closed_form_check_quadratic_rule",{**args,"observations":[[n,0]]})
            if len(probe.get("cases",[]))!=1 or probe["cases"][0]["predicted"]!=a["witness"]["declared_prediction"]:
                raise ValueError("Native witness prediction differs.")
        return a
    if name=="closed_form_check_quadratic_rule":
        keys(args,{"y0","d0","c","observations"})
        ob=rows(args["observations"],1)
        with tempfile.TemporaryDirectory(prefix="closed-form-rule-") as td:
            q=Path(td)/"observations.tsv"
            q.write_text(ob,encoding="ascii")
            result=run(binary,["quadratic-check-json",num(args["y0"]),num(args["d0"]),num(args["c"]),str(q)])
        if result.get("status") in ("observations_match","recurrence_counterexample") and isinstance(result.get("cases"),list):
            best=min((x for x in result["cases"] if x.get("matches") is False),key=lambda x:int(x["n"]),default=None)
            result["smallest_counterexample"]=None if best is None else {
                "index":best["n"],"observed":best["observed"],"predicted":best["predicted"],
                "residual":str(int(best["observed"])-int(best["predicted"])),"scope":"supplied_observations_only"}
        return result
    raise KeyError(name)
def run(binary,arguments):
    p=subprocess.run([str(binary),*arguments],capture_output=True,text=True,timeout=4,
                     env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C"})
    o=json.loads(p.stdout)
    if not isinstance(o,dict) or o.get("schema")!="rattle.closed_form.v1":
        raise ValueError("Native output failed schema check.")
    if o.get("status")=="certified_step_with_induction":
        o["scope_note"]="AnTT checked the bounded arithmetic lemmas for the declared rule. The induction and parser are not re-proved by this request. A finite fit is never a proof that an unknown sequence follows the rule."
        o["statement_kind"]="conditional_on_declared_recurrence"
        o["checked_components"]=["arithmetic base","step identity"]
        o["theorem_checker_ran_for_this_request"]=False
    return o
def rpc(req,binary):
    method=req.get("method"); ident=req.get("id")
    params=req.get("params",{})
    base={"jsonrpc":"2.0","id":ident}
    if method=="initialize":
        v=params.get("protocolVersion","2025-03-26") if isinstance(params,dict) else "2025-03-26"
        if v not in ("2024-11-05","2025-03-26","2025-06-18","2025-11-25"): v="2025-03-26"
        return {**base,"result":{"protocolVersion":v,"capabilities":{"tools":{}},"serverInfo":{"name":"closed-form-lab","version":"0.2.3"}}}
    if method=="ping":return {**base,"result":{}}
    if method=="tools/list":return {**base,"result":{"tools":TOOLS}}
    if method=="tools/call":
        iserr=False
        try:
            if not isinstance(params,dict): raise ValueError("Params must be an object.")
            data=call_core(binary,params.get("name"),params.get("arguments",{}))
        except KeyError:
            return {**base,"error":{"code":-32601,"message":"Unknown tool."}}
        except (OSError,subprocess.SubprocessError,json.JSONDecodeError):
            data={"status":"tool_unavailable","proof":False};iserr=True
        except (ValueError,TypeError,OverflowError) as exc:
            data={"status":"invalid_input","proof":False,"message":str(exc)};iserr=True
        return {**base,"result":{"isError":iserr,"content":[{"type":"text","text":json.dumps(data,ensure_ascii=False)}]}}
    return {**base,"error":{"code":-32601,"message":"Unknown method."}}
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_): pass
    def setup(self):
        super().setup()
        self.connection.settimeout(3)
    def respond(self,code,data=None):
        b=b"" if data is None else json.dumps(data,separators=(",",":")).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(b)))
        self.end_headers()
        if b:self.wfile.write(b)
    def do_GET(self):
        if self.client_address[0] not in self.server.allowed:
            self.respond(403,{"error":"Not available."});return
        if self.path != "/":
            self.respond(405,{"error":"MCP accepts POST at /mcp."});return
        body=self.server.gui
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        if self.path!="/mcp" or self.client_address[0] not in self.server.allowed:
            self.respond(403,{"error":"Not available."});return
        try:n=int(self.headers.get("Content-Length","0"))
        except ValueError:n=0
        if not 1<=n<=MAX_BODY:
            self.respond(413,{"error":"Request is too large or empty."});return
        try:
            req=json.loads(self.rfile.read(n))
            if not isinstance(req,dict) or req.get("jsonrpc")!="2.0":raise ValueError()
            if "id" not in req:self.respond(202);return
            self.respond(200,rpc(req,self.server.binary))
        except (ValueError,TypeError,OSError):
            try:self.respond(400,{"error":"Invalid request."})
            except OSError:pass
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--bind",default="127.0.0.1")
    ap.add_argument("--port",type=int,default=18981)
    ap.add_argument("--allow-ip",action="append",default=[])
    ap.add_argument("--binary",type=Path,default=HERE/"closed_forms")
    a=ap.parse_args()
    if ipaddress.ip_address(a.bind).version!=4:ap.error("Use IPv4.")
    if not ipaddress.ip_address(a.bind).is_loopback and not a.allow_ip:ap.error("Non-loopback bind requires at least one explicit --allow-ip.")
    allowed={"127.0.0.1",*[str(ipaddress.ip_address(x)) for x in a.allow_ip]}
    b=a.binary.resolve(strict=True)
    if not b.is_file() or not os.access(b,os.X_OK):ap.error("The trusted native binary is not executable.")
    with HTTPServer((a.bind,a.port),Handler) as server:
        server.binary=b
        server.gui=(HERE/"web/index.html").read_bytes()
        server.allowed=allowed
        server.serve_forever()
if __name__=="__main__":main()
