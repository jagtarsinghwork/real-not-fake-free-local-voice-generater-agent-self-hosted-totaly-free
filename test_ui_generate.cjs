const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const nodes=new Map();
function el(id){if(!nodes.has(id))nodes.set(id,{value:'',textContent:'',hidden:false,style:{},setAttribute(){}});return nodes.get(id);}
const ctx=vm.createContext({document:{getElementById:el},Date});
const source=fs.readFileSync('app/static/ui.js','utf8').split('function preset()')[0];
vm.runInContext(source,ctx);
function state(code){vm.runInContext(code+'; update();',ctx);}
el('speed').value='1';el('pitch').value='0';el('expression').value='.4';
state("ready=true;options={};text.value='नमस्ते';$('voice').value='komal';$('reference').value='recommended-01'");
assert.equal(el('generate').disabled,false);
state("text.value='अ'.repeat(701)");assert.equal(el('generate').disabled,true);assert.match(el('generate-help').textContent,/701.*1 characters/);
state("$('voice').value='inaya'");assert.equal(el('generate').disabled,false);
state("$('voice').value='komal';text.value='नमस्ते';$('reference').value=''");assert.match(el('generate-help').textContent,/Reference recording/);
state("$('reference').value='recommended-01';serverBusy=true");assert.equal(el('generate').disabled,true);
state('serverBusy=false');assert.equal(el('generate').disabled,false);
state("text.value=''");assert.match(el('generate-help').textContent,/Pehle text/);
state('ready=false');assert.match(el('generate-help').textContent,/connection/);
console.log('Passed: valid Komal, limit, voice switch, missing reference, busy recovery, empty text, offline.');
