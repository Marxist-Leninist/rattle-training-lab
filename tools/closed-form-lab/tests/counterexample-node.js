const fs=require('fs'),vm=require('vm'),assert=require('assert');
const script=fs.readFileSync(process.argv[2],'utf8').split('<script>')[1].split('</script>')[0];
const nodes=new Map();
const get=id=>{if(!nodes.has(id))nodes.set(id,{value:'',dataset:{},hidden:false,textContent:'',addEventListener(){},append(){},replaceChildren(){}});return nodes.get(id);};
const ctx={document:{getElementById:get,createElement:()=>get(Symbol())}};
vm.createContext(ctx);vm.runInContext(script,ctx);
const inputs=JSON.parse(fs.readFileSync(0,'utf8'));
const out=inputs.map(({train,holdout})=>{
 get('training').value=train;get('holdout').value=holdout;vm.runInContext('run()',ctx);
 assert.strictEqual(get('error').textContent,'');
 ctx.train=train;ctx.holdout=holdout;
 const result=vm.runInContext('smallestHoldoutMismatch(compute(train,holdout).holdout)',ctx);
 if(result)assert(get('verdict').textContent.includes('n = '+result.index+'.'));
 return result;
});
console.log(JSON.stringify(out));
