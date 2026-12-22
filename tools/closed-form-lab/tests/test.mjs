import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {createHash} from 'node:crypto';
const html=readFileSync(new URL('../web/index.html',import.meta.url),'utf8');
const block=tag=>html.match(new RegExp('<'+tag+'>([\\s\\S]+?)</'+tag+'>'))[1];
for(const k of ['script','style']){
 const sha=createHash('sha256').update(block(k)).digest('base64');
 assert(html.includes("'sha256-"+sha+"'"));
}
assert(!/https?:\/\//.test(html));
assert(!/\beval\b|\bfetch\b|\bXMLHttpRequest\b|\bWebSocket\b/.test(block('script')));
class Node{
 constructor(){this.value='';this.textContent='';this.children=[];this.hidden=false;this.dataset={};this.events={};}
 append(n){this.children.push(n);}
 replaceChildren(){this.children=[];}
 addEventListener(event,action){this.events[event]=action;}
 emit(event){this.events[event]({preventDefault(){}});}
}
const nodes=new Map();
function get(id){if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id);}
get('demo').value='quadratic';
const document={getElementById:get,createElement:()=>new Node()};
const context=vm.createContext({document});
new vm.Script(block('script'),{filename:'index.inline.js'}).runInContext(context);
assert.equal(get('formula').textContent,'f(n) = (1/2)n² − (1/2)n');
assert.match(get('verdict').textContent,/3\/3 holdouts matched. Not a proof/);
assert.equal(get('rows').children.length,7);
const load=name=>{get('demo').value=name;get('demo').emit('change');};
load('counter');
assert.equal(get('formula').textContent,'f(n) = n² + 1');
assert.match(get('verdict').textContent,/Smallest supplied counterexample: n = 4. Observed 18, candidate 17; difference 1/);
assert.equal(get('rows').children.filter(x=>x.dataset.miss==='true').length,1);
load('sparse');
assert.equal(get('formula').textContent,'f(n) = (3/2)n + 1/2');
assert.match(get('verdict').textContent,/2\/2 holdouts matched/);
get('training').emit('input');
assert.equal(get('checks').hidden,true);
assert.match(get('verdict').textContent,/Inputs changed/);
const manual=(tr,ho)=>{
 get('training').value=tr;get('holdout').value=ho;get('lab').emit('submit');
};
manual('0, 0\n1, 1\n2, 8\n3, 27','4, 64');
assert.equal(get('formula').textContent,'No degree ≤ 2 fit');
assert.match(get('verdict').textContent,/Holdouts were not tested/);
manual('1000000000000000000000000000000000000000, 1/3\n1000000000000000000000000000000000000001, 2/3','1000000000000000000000000000000000000002, 1');
assert.match(get('verdict').textContent,/1\/1 holdouts matched/);
manual('5, 4\n8, 4','42, 4');
assert.equal(get('formula').textContent,'f(n) = 4');
manual('0, 1\n-0, 2','');
assert.match(get('error').textContent,/repeats n = 0/);
manual('4, 1','4, 1');
assert.match(get('error').textContent,/appears in training/);
manual('1, 1/0','2, 1');
assert.match(get('error').textContent,/denominator/);
manual('<img src=x onerror=alert(1)>','');
assert.match(get('error').textContent,/enter n, value/);
manual('3, 9','');
assert.match(get('verdict').textContent,/Fit only/);
load('blank');
assert.equal(get('formula').textContent,'No candidate yet');
console.log('JS syntax, exact fitting, fit/holdout separation, smallest supplied counterexample, input-change invalidation, no fit, rational and huge integers, duplicate/overlap handling, CSP hashes and zero network APIs passed.');
