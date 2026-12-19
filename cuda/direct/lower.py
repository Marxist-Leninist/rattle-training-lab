"""Direct PTX for a restricted fixed-shape, lane-independent Rattle stencil."""
import sys,re,json
from pathlib import Path
class Bad(ValueError): pass
def req(cond, why):
    if not cond: raise Bad(why)
TOK=re.compile(r'//[^\n]*|[A-Za-z_][A-Za-z_0-9]*|[0-9]+\.[0-9]+|[0-9]+|\.\.|\+=|[&+*/%;.:(){}\[\],=]')
class Parse:
 def __init__(self,s):
    prefix='#![dialect(Rust)]';req(s.startswith(prefix),'Rattle dialect declaration required')
    self.a=[];self.i=0;s=s[len(prefix):];p=0
    while p<len(s):
      if s[p].isspace():p+=1;continue
      m=TOK.match(s,p);req(m is not None,f'unsupported syntax at {s[p:p+25]!r}')
      if not m[0].startswith('//'):self.a.append(m[0])
      p=m.end()
    self.a.append('EOF')
 def peek(self):return self.a[self.i]
 def get(self):v=self.peek();self.i+=1;return v
 def accept(self,v):
    if self.peek()==v:self.i+=1;return True
    return False
 def expect(self,*vs):
    for v in vs: req(self.get()==v,'expected '+v)
 def name(self):
    s=self.get();req(re.fullmatch('[A-Za-z][A-Za-z_0-9]*',s) and s not in ['pub','fn','for','in','EOF','f64','mut','let'],'identifier expected');return s
 def integer(self):
    s=self.get();req(s.isdigit(),'decimal length/range expected');return int(s)
 def expr(self,m=0):
    if self.accept('('):a=self.expr();self.expect(')')
    elif self.peek()[0].isdigit():a=('num',self.get())
    else:
      n=self.name()
      if self.accept('['):a=('read',n,self.expr());self.expect(']')
      else:a=('var',n)
    prec={'+':1,'*':2,'/':2,'%':2}
    while self.peek() in prec and prec[self.peek()]>=m:
      op=self.get();a=(op,a,self.expr(prec[op]+1))
    return a
 def fun(self):
    self.expect('pub','fn');name=self.name();self.expect('(')
    lens={}
    for i in range(3):
      if i:self.expect(',')
      k=self.name();req(k not in lens,'parameter shadowing')
      self.expect(':','&')
      if i==2:self.expect('mut')
      self.expect('[','f64',';');n=self.integer();req(1<=n<=65536,'array length');lens[k]=n;self.expect(']')
    a,b,o=lens
    self.expect(')','{','for');lane=self.name();self.expect('in','0','..');n=self.integer();req(n==lens[o],'outer loop must cover each output element exactly once')
    self.expect('{','let','mut');acc=self.name();self.expect(':','f64','=','0.0',';','for')
    j=self.name();self.expect('in','0','..');loops=self.integer();req(1<=loops<=4096,'inner range required')
    req(len({a,b,o,lane,j,acc})==6,'shadowing prohibited')
    self.expect('{',acc,'+=' );expr=self.expr();self.expect(';','}',o,'[',lane,']','=',acc,';','}','}')
    return name,lens,lane,j,loops,expr

class Code:
 def __init__(self, f):
    self.name,self.lens,lane,j,self.loops,self.expr=f
    self.a,self.b,self.o=self.lens
    self.ints={lane:('%r0',0,self.lens[self.o]-1),j:('%r1',0,self.loops-1)}
    self.nr=6;self.na=4;self.nf=1;self.src=[]
 def op(self,s):self.src.append('    '+s+';')
 def reg(self,t):
    if t=='u':self.nr+=1;return f'%r{self.nr}'
    if t=='a':self.na+=1;return f'%rd{self.na}'
    if t=='f':self.nf+=1;return f'%f{self.nf}'
 def idx(self,e):
    op,*a=e
    if op=='var':req(a[0] in self.ints,'unbound index');return self.ints[a[0]]
    if op=='num':req(a[0].isdigit(),'integer index required');x=int(a[0]);req(x<2**32,'index overflow');return str(x),x,x
    req(op in ['+','*','/','%'],'invalid index expression')
    x,lo,hi=self.idx(a[0]);y,ll,hh=self.idx(a[1])
    if op=='+':l,h,st=lo+ll,hi+hh,'add.u32'
    elif op=='*':l,h,st=lo*ll,hi*hh,'mul.lo.u32'
    else:
      req(ll==hh and ll>0,'index division requires positive constant')
      if op=='/': l,h,st=lo//ll,hi//ll,'div.u32'
      else:l,h,st=0,min(hi,ll-1),'rem.u32'
    req(0<=l<=h<2**32,'unsigned index overflow cannot be excluded')
    if l==h:return str(l),l,h
    dst=self.reg('u');self.op(f'{st} {dst}, {x}, {y}');return dst,l,h
 def ex(self,e):
    op,*a=e
    if op=='read':
      name=a[0];req(name in [self.a,self.b],'only immutable inputs may be read')
      idx,lo,hi=self.idx(a[1]);req(0<=lo<=hi<self.lens[name],f'index interval [{lo},{hi}] not within {name}[{self.lens[name]}]')
      off=self.reg('a');adr=self.reg('a');out=self.reg('f');base='%rd1' if name==self.a else '%rd2'
      self.op(f'mul.wide.u32 {off}, {idx}, 8');self.op(f'add.u64 {adr}, {base}, {off}');self.op(f'ld.global.f64 {out}, [{adr}]');return out
    req(op in ['+','*'],'only FP64 add and multiply allowed on RHS')
    x=self.ex(a[0]);y=self.ex(a[1]);dst=self.reg('f')
    self.op(f'{"add" if op=="+" else "mul"}.rn.f64 {dst}, {x}, {y}')
    return dst
 def code(self):
    x=self.ex(self.expr)
    return '\n'.join([
      f'.visible .entry {self.name}(.param .u64 a,.param .u64 b,.param .u64 o) {{',
      ' .reg .pred %p;',
      f' .reg .u32 %r<{self.nr+1}>;',
      f' .reg .u64 %rd<{self.na+1}>;',
      f' .reg .f64 %f<{self.nf+1}>;',
      ' ld.param.u64 %rd1,[a]; ld.param.u64 %rd2,[b]; ld.param.u64 %rd3,[o];',
      ' mov.u32 %r2,%ctaid.x; mov.u32 %r3,%ntid.x; mov.u32 %r4,%tid.x;',
      ' mad.lo.u32 %r0,%r2,%r3,%r4;',
      f' setp.ge.u32 %p,%r0,{self.lens[self.o]}; @%p bra done;',
      ' mov.f64 %f1,0d0000000000000000; mov.u32 %r1,0;',
      ' loop:',
      *self.src,
      f' add.rn.f64 %f1,%f1,{x};',
      ' add.u32 %r1,%r1,1;',
      f' setp.lt.u32 %p,%r1,{self.loops}; @%p bra loop;',
      ' mul.wide.u32 %rd4,%r0,8; add.u64 %rd4,%rd4,%rd3; st.global.f64 [%rd4],%f1;',
      ' done: ret;','}'])
def lower(s):
 p=Parse(s);out=['.version 6.4','.target sm_75','.address_size 64']; abi={}
 while p.peek()!='EOF':
    f=p.fun();name=f[0];req(name not in abi,'duplicate kernel');abi[name]=list(f[1].values());out.append(Code(f).code())
 req(abi,'no kernels')
 return '\n\n'.join(out)+'\n',abi
if __name__=='__main__':
 try:
    ptx,abi=lower(Path(sys.argv[1]).read_text())
    Path(sys.argv[2]).write_text(ptx);print(json.dumps(abi,sort_keys=True))
 except Bad as e:sys.exit(str(e))
