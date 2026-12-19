"""Syntax-directed Rattle-subset to CUDA C++ translation, independent of model layout."""
import argparse,re
from pathlib import Path

TYPES={'usize':'size_t','f64':'double','u8':'uint8_t','u32':'uint32_t','i32':'int32_t'}
LEX=re.compile(r'//[^\n]*|[A-Za-z_][A-Za-z_0-9]*|(?:[0-9]+\.[0-9]+(?:[eE][+-]?[0-9]+)?|[0-9]+)|->|\.\.|<<|>>|&&|\|\||==|!=|<=|>=|\+=|\*=|\-=|/=|[&|^+*\-;.:(){}\[\],=<>/%!]')
P={"||":1,"&&":2,"|":3,"^":4,"&":5,"==":6,"!=":6,"<":7,">":7,"<=":7,">=":7,"<<":8,">>":8,"+":9,"-":9,"*":10,"/":10,"%":10,"as":11}
class Invalid(ValueError):pass

class Compiler:
    def __init__(self,s):
        prefix='#![dialect(Rust)]'
        if not s.startswith(prefix):raise Invalid('expected Rattle dialect declaration')
        s=s[len(prefix):]; p=0;self.ts=[]
        while p<len(s):
            if s[p].isspace():p+=1;continue
            m=LEX.match(s,p)
            if not m:raise Invalid(f"unsupported code near {s[p:p+30]!r}")
            if not m[0].startswith('//'):self.ts.append(m[0])
            p=m.end()
        self.ts+=['EOF'];self.i=0;self.functions={};self.constants=set()
    def peek(self):return self.ts[self.i]
    def get(self):t=self.peek();self.i+=1;return t
    def need(self,t):
        s=self.get()
        if s!=t:raise Invalid(f"expected {t}, got {s}, near token {self.i}")
    def accept(self,t):
        if self.peek()==t:self.i+=1;return True
        return False
    def name(self):
        n=self.get()
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',n) or n in {'EOF','if','else','while','let','pub','mut','as','in','const','for','fn','return',*TYPES}:raise Invalid(f'invalid identifier {n}')
        return '_rt_'+n
    def type(self):
        t=self.get()
        if t not in TYPES:raise Invalid(f'unsupported type {t}')
        return TYPES[t]
    def expr(self,m=0):
        if self.accept('('):a=self.expr();self.need(')')
        elif self.peek() in {'-','!'}:a=f"({self.get()}{self.expr(12)})"
        elif self.peek()[0].isdigit():a=self.get()
        else:a=self.name()
        while self.peek() in {'[','('}:
            if self.accept('['):a+=f"[{self.expr()}]";self.need(']')
            else:
                self.need('(');args=[]
                while self.peek()!=')':
                    args.append(self.expr())
                    if not self.accept(','):break
                self.need(')');a+='('+', '.join(args)+')'
        while self.peek() in P and P[self.peek()]>=m:
            op=self.get()
            if op=='as':a=f'static_cast<{self.type()}>({a})'
            else:a=f'({a} {op} {self.expr(P[op]+1)})'
        return a
    def block(self):
        self.need('{');out=['{']
        while not self.accept('}'):out.append(self.stmt())
        return '\n'.join(out+['}'])
    def stmt(self):
        if self.accept('let'):
            self.accept('mut');n=self.name();self.need(':')
            if self.accept('['):
                t=self.type();self.need(';');count=self.expr();self.need(']');self.need('=');self.need('[')
                zero=self.get()
                if zero not in {'0','0.0'}:raise Invalid('arrays can currently only be zero initialized')
                self.need(';');repeat=self.expr();self.need(']');self.need(';')
                if repeat!=count:raise Invalid('array size and zero-initializer repeat must match')
                return f'{t} {n}[{count}] = {{}};'
            t=self.type();self.need('=');e=self.expr();self.need(';');return f'{t} {n} = {e};'
        if self.accept('for'):
            n=self.name();self.need('in');lo=self.expr();self.need('..');hi=self.expr();b=self.block()
            return f'for(size_t {n}={lo}, _rt_end{self.i}={hi}; {n}<_rt_end{self.i}; ++{n}) {b}'
        if self.accept('if'):
            r='if ('+self.expr()+') '+self.block()
            if self.accept('else'):r+=' else '+(self.stmt() if self.peek()=='if' else self.block())
            return r
        if self.accept('while'):return 'while ('+self.expr()+') '+self.block()
        if self.accept('return'):
            e=self.expr();self.need(';');return 'return '+e+';'
        a=self.expr();op=self.get()
        if op not in {"=","+=","-=","*=","/="}:raise Invalid(f'invalid assignment near {op}')
        b=self.expr();self.need(';');return f'{a} {op} {b};'
    def lower(self):
        out=['#include <stddef.h>','#include <stdint.h>']
        while self.peek()!='EOF':
            if self.accept('const'):
                n=self.name();self.need(':');t=self.type();self.need('=');e=self.expr();self.need(';')
                out.append(f'constexpr {t} {n} = {e};');self.constants.add(n); continue
            is_public=self.accept('pub');self.need('fn');name=self.name();self.need('(');args=[];sig=[]
            while not self.accept(')'):
                n=self.name();self.need(':')
                if self.accept('&'):
                    mut=self.accept('mut');self.need('[');t=self.type();self.need(']')
                    args.append(('' if mut else 'const ')+f'{t} *{n}');sig.append(('slice',t,mut))
                else:t=self.type();args.append(f'{t} {n}');sig.append(('value',t,False))
                if not self.accept(','):self.need(')');break
            ret=self.type() if self.accept('->') else 'void'
            self.functions[name]=(is_public,sig,ret)
            out.append(f'__device__ __forceinline__ {ret} {name}('+', '.join(args)+') '+self.block())
        sig=(True,[('slice','double',False),('slice','double',False),('slice','uint8_t',False),
                   ('slice','double',True),('slice','double',True),('slice','double',True)],'void')
        if self.functions.get('_rt_output_head')!=sig or not {'_rt_CT','_rt_D','_rt_V'}<=self.constants:
            raise Invalid('missing expected output-head ABI')
        return '\n'.join(out)+'\n'
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    try:
        args.out.write_text(Compiler(args.source.read_text()).lower())
    except Invalid as e:
        parser.error(str(e))
