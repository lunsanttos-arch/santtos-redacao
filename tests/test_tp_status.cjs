// Runs the actual TP script against a stateful HTTP stub; layout is simplified.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
class Element{
 constructor(){this.children=[];this.dataset={};this.style={};this.value='';this.checked=false;this.scrollTop=0;this.clientHeight=1000;this.classList={add(){},toggle(){}};}
 append(...nodes){for(const node of nodes){node.parent=this;this.children.push(node);}}
 replaceChildren(){this.children=[];}
 set textContent(value){this.text=value;this.children=[];}
 get offsetTop(){return this.parent?200+this.parent.children.indexOf(this)*300:0;}
 get offsetHeight(){return 300;}
 get scrollHeight(){return 10000;}
}
function harness({presenter=false,control=true,conflict=false}={}){
 const elements=Object.fromEntries(['screen','paper','play','jump','apply','font','fontValue','monitor','detectScreens','speed','speedValue','mirrorX','mirrorY','previous','next','display','full','tpStatus'].map(id=>[id,new Element()]));
 elements.font.value='48';elements.screen.append(elements.paper);
 const edition={revision:1,approval:0,tp_control:control,payload:{onair:null,stories:[{id:'a',title:'A',tp:'A',status:'em_producao'},{id:'b',title:'B',tp:'B',status:'em_producao'},{id:'later',title:'Amanhã',tp:'Não exibir',status:'proximo_dia'}]}};
 const posts=[];let failOnce=conflict;
 const context=vm.createContext({console,AbortController,URLSearchParams,Uint8Array,crypto:require('node:crypto').webcrypto,setTimeout,clearTimeout,setInterval(){},requestAnimationFrame(){},location:{search:'?id=edition'+(presenter?'&display=presenter':'')},document:{getElementById:id=>elements[id],createElement:()=>new Element(),addEventListener(){},activeElement:{tagName:'BODY'},body:{classList:{add(){}}}},window:{addEventListener(){}},BroadcastChannel:class{postMessage(){}},EventSource:class{addEventListener(){}},fetch:async(url,options={})=>{
  if(options.method!=='POST')return {ok:true,json:async()=>structuredClone(edition)};
  const body=JSON.parse(options.body);posts.push(body);assert.equal(options.headers['X-Santtos-Request'],'1');
  if(failOnce){failOnce=false;edition.revision++;return {ok:false,status:409,json:async()=>({error:'Revisão mudou'})};}
  assert.equal(body.revision,edition.revision);
  for(const s of edition.payload.stories)if(s.id===edition.payload.onair)s.status='exibida';
  const active=edition.payload.stories.find(s=>s.id===body.story_id);
  if(body.action==='tp_onair'){active.status='no_ar';edition.payload.onair=active.id;}
  else{assert.equal(body.action,'tp_finish');edition.payload.onair=null;}
  edition.revision++;return {ok:true,json:async()=>({revision:edition.revision})};
 }});
 vm.runInContext(fs.readFileSync(path.join(__dirname,'../static/tp.js'),'utf8'),context);
 return {run:source=>vm.runInContext(source,context),edition,posts};
}
const settle=async()=>{await new Promise(resolve=>setImmediate(resolve));await new Promise(resolve=>setImmediate(resolve));};
(async()=>{
 const operator=harness();await settle();
 assert.equal(operator.edition.payload.onair,'a');assert.deepEqual(JSON.parse(operator.run('JSON.stringify(items.map(s=>s.id))')),['a','b']);
 operator.run("jump('b')");await settle();assert.deepEqual(operator.edition.payload.stories.slice(0,2).map(s=>s.status),['exibida','no_ar']);
 operator.run('move(1)');await settle();assert.equal(operator.edition.payload.onair,null);assert.equal(operator.edition.payload.stories[1].status,'exibida');
 const count=operator.posts.length;await operator.run('poll()');operator.run('sync(true)');await settle();assert.equal(operator.posts.length,count);
 console.log('PASS: operator marks visible story No ar, previous and last Exibida, excludes Próximo dia and avoids duplicate status writes');
 const retry=harness({conflict:true});await settle();assert.equal(retry.edition.payload.onair,null);
 retry.run('tpAirRetry=0');await retry.run('poll()');await settle();assert.equal(retry.edition.payload.onair,'a');assert.equal(retry.posts.length,2);
 console.log('PASS: a revision conflict preserves content and retries with the refreshed revision');
 for(const settings of [{presenter:true},{control:false}]){const reader=harness(settings);await settle();reader.run('sync(true)');await settle();assert.equal(reader.posts.length,0);}
 console.log('PASS: presenter and read-only accounts never send status writes');
})().catch(error=>{console.error(error);process.exitCode=1;});
