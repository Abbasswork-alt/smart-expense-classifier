const assert = require('node:assert/strict');
const vm = require('node:vm');
const elements = {};
function element() {
  return {value:'', maxLength:1000, children:[],scrollIntoView(){},options:[], dataset:{}, style:{},
    classList:{toggle(){}}, append(){}, replaceChildren(){}, focus(){},
    setAttribute(){}, removeAttribute(){}, addEventListener(name,fn){this[name]=fn}};
}
const get = id => elements[id] ??= element();
let active;
class Speech {
  start(){active=this;this.onstart()}
  stop(){this.stopped=true}
  abort(){this.aborted=true}
}
const requests=[];
const context = {
  requestAnimationFrame(){},document:{getElementById:get,createElement:element,querySelectorAll:s=>s==='[data-new-chat]'?[get('new')]:[]},
  window:{isSecureContext:true,webkitSpeechRecognition:Speech,addEventListener(){}},
  navigator:{language:'en-US'},fetch:(url,opts)=>{requests.push([url,opts]);return new Promise(()=>{})}
};
vm.runInNewContext(require('fs').readFileSync('app/violet_v3_web/workspace.js','utf8'),context);
const field=get('description'), mic=get('mic');
field.value='Paid';
field.input();
get('voice-language').value='mixed';
mic.click();
assert.equal(active,undefined);
assert.match(get('voice-status').textContent,/local recorder/);
get('voice-language').value='ar-LB';
mic.click();
assert.equal(active.lang,'ar-LB');
assert.ok(get('send').disabled);
mic.click();
assert.ok(active.stopped);
active.onresult({results:[[{transcript:'10 dollars'}]]});
active.onend();
assert.equal(field.value,'Paid 10 dollars');
assert.equal(get('send').disabled,false);
assert.equal(requests.length,1);
mic.click();
active.onerror({error:'not-allowed'});
assert.match(get('voice-status').textContent,/Allow/);
assert.equal(field.value,'Paid 10 dollars');
mic.click();
get('new').click();
assert.ok(active.aborted);
active.onresult({results:[[{transcript:'late'}]]});
assert.equal(field.value,'');
mic.click();
active.onresult({results:[[{transcript:'Coffee'}]]});
active.onend();
field.value+=' $4';
field.input();
get('composer').submit({preventDefault(){}});
assert.equal(JSON.parse(requests.at(-1)[1].body).description,'Coffee $4');
console.log('Voice tests passed');
