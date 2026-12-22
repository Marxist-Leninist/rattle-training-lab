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
get('rule-result').hidden=/<div id="rule-result" hidden/.test(html);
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
// The fit remains independent of proof inputs, and proof status never trusts fit evidence.
const proofIds=['rule-y0','rule-d0','rule-c','rule-N'];
function prove(...values){
 for(let i=0;i<proofIds.length;i++)get(proofIds[i]).value=values[i];
 get('rule-lab').emit('submit');
}
assert.equal(get('rule-result').hidden,true);
assert.notEqual(get('rule-formula').textContent,'f(n) =');
load('quadratic');
prove('0','0','1','12');
assert.equal(get('rule-result').hidden,false);
assert.match(get('rule-formula').textContent,/y\(n\) = 0 \+ n·\(0\) \+ \(1\)·n\(n−1\)\/2/);
assert.match(get('rule-domain').textContent,/0 ≤ n ≤ 12/);
assert.equal(get('rule-endpoint').textContent,'At n = 12: y(n) = 66; d(n) = 12.');
assert.match(get('rule-profile').textContent,/within the separately checked bounded profile/);
assert.match(get('verdict').textContent,/3\/3 holdouts matched. Not a proof/);
prove('2','-3','-4','3');
assert.equal(get('rule-endpoint').textContent,'At n = 3: y(n) = -19; d(n) = -15.');
assert.match(get('rule-profile').textContent,/Outside the separately checked nonnegative profile/);
prove('170141183460469231731687303715884105727','-170141183460469231731687303715884105728','1','0');
assert.match(get('rule-domain').textContent,/Only the base case applies/);
assert.match(get('rule-endpoint').textContent,/170141183460469231731687303715884105727/);
prove('0','1','1','10000');
assert.match(get('rule-endpoint').textContent,/50005000; d\(n\) = 10001/);
prove('0','1','1','10001');
assert.match(get('rule-error').textContent,/between 0 and 10,000/);
assert.equal(get('rule-result').hidden,true);
prove('0','0','0','-1');
assert.match(get('rule-error').textContent,/between 0 and 10,000/);
prove('170141183460469231731687303715884105728','0','0','1');
assert.match(get('rule-error').textContent,/signed 128-bit/);
prove('1/2','0','0','1');
assert.match(get('rule-error').textContent,/must be an integer/);
prove('1','2','3','4');
get('rule-c').emit('input');
assert.equal(get('rule-result').hidden,true);
assert.equal(get('rule-endpoint').textContent,'');
assert.match(html,/not a machine-checked receipt for your inputs/);
assert.match(html,/46dabfd855df265f4f3e85d52dbf7171a5d782a154f4cfa0c78842c093c34d9d/);
assert.match(html,/id="rule-result" hidden/);
console.log('Independent proof UI, signed exact arithmetic, n=0, certified-domain bound, range rejection, stale-input invalidation, unchanged fit, and absence of runtime attestation passed.');
