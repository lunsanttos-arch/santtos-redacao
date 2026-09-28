// Logic-only TP regression tests. This DOM stub does NOT validate browser layout.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
class Element{
 constructor(id=''){this.id=id;this.children=[];this.dataset={};this.style={};this.value='';this.checked=false;this.hidden=false;this.scrollTop=0;this.clientHeight=1000;this.selectedIndex=0;this.classList={toggle(){},add(){}};}
 append(...nodes){for(const n of nodes){n.parent=this;this.children.push(n);}}
 replaceChildren(...nodes){this.children=[];this.append(...nodes);}
 set textContent(v){this.text=String(v);this.children=[];}
 get textContent(){return this.text||'';}
 get offsetTop(){return this.parent?200+this.parent.children.indexOf(this)*300:0;}
 get offsetHeight(){return 300;}
 get scrollHeight(){return 10000;}
}
const elements=Object.fromEntries(['screen','paper','play','jump','apply','font','fontValue','monitor','detectScreens','speed','speedValue','mirrorX','mirrorY','previous','next','display','full','tpStatus'].map(id=>[id,new Element(id)]));elements.font.value='48';elements.speed.value='35';elements.screen.append(elements.paper);
let edition={revision:1,approval:0,payload:{stories:[{id:'a',title:'A',type:'VT',tp:'Texto A'},{id:'b',title:'B',type:'VV',tp:'Texto B'},{id:'c',title:'C',type:'VT',tp:'Texto C'}]}},offline=false;
const messages=[],events=[];const context=vm.createContext({console,AbortController,setTimeout,clearTimeout,EventSource:class{constructor(){events.push(this)}addEventListener(name,handler){this[name]=handler}},URLSearchParams,Uint8Array,crypto:require('node:crypto').webcrypto,location:{search:'?id=test'},document:{addEventListener(){},getElementById:id=>elements[id],createElement:()=>new Element(),body:{classList:{add(){}}},activeElement:{tagName:'BODY'}},window:{addEventListener(){},open(){return {}}},BroadcastChannel:class{postMessage(x){messages.push(x)}},fetch:async()=>{if(offline)throw Error('Sem rede');return {ok:true,json:async()=>structuredClone(edition)}} ,setInterval(){},requestAnimationFrame(){}});
vm.runInContext(fs.readFileSync(path.join(__dirname,'../static/tp.js'),'utf8'),context);
const run=s=>vm.runInContext(s,context);
(async()=>{
 await new Promise(r=>setImmediate(r));
 assert.deepEqual(JSON.parse(run('JSON.stringify(items.map(s=>s.id))')),['a','b','c']);
 run("jump('b')");const offset=run('current().offset');assert.equal(run('current().id'),'b');
 edition.payload.stories.reverse();edition.revision++;await events[0].edition();assert.equal(run('current().id'),'b');assert.equal(run('current().offset'),offset);assert.deepEqual(JSON.parse(run('JSON.stringify(items.map(s=>s.id))')),['c','b','a']);
 console.log('PASS: reorder preserves active story and reading offset');
 edition.payload.stories[1].tp='Texto B corrigido';edition.revision++;await run('poll()');assert.equal(run('pending'),true);assert.equal(run("items.find(s=>s.id==='b').tp"),'Texto B');
 elements.apply.onclick();assert.equal(run('pending'),false);assert.equal(run("items.find(s=>s.id==='b').tp"),'Texto B corrigido');assert.equal(run('playing'),false);
 console.log('PASS: current text remains frozen until explicitly applied, then pauses');
 edition.payload.stories=edition.payload.stories.filter(s=>s.id!=='b');edition.revision++;await run('poll()');assert.equal(run('current().id'),'b');assert.equal(run('pending'),true);run('move(1)');assert.equal(run('current().id'),'a');assert.equal(run('pending'),false);
 console.log('PASS: removed active story is retained until operator advances');
 offline=true;await run('poll()');assert.equal(run('items.length'),2);assert.match(elements.tpStatus.textContent,/Sem rede/);
 console.log('PASS: cached text remains during network failure');
 offline=false;edition.approval=1;edition.payload.stories[0].approved=true;edition.payload.stories[1].approved=false;await run('poll()');assert.equal(run("incoming.some(s=>s.id==='a')"),false);
 console.log('PASS: approval change is recognized without edition revision change');
 run("channel.onmessage({data:{kind:'ready'}})");assert.ok(messages.some(m=>m.items));
 console.log('PASS: presenter receives document and position after handshake');
 edition.approval=0;edition.revision++;edition.payload.stories=[{id:'x',title:'X',tp:'X'},{id:'y',title:'Y',tp:'Y'}];elements.screen.scrollTop=0;await events[0].edition();
 edition.payload.stories.reverse();edition.revision++;await events[0].edition();assert.equal(run('current().id'),'y');assert.equal(elements.screen.scrollTop,0);
 console.log('PASS: before reading starts, moving a story to first shows it immediately');
 const base=run('revision');edition.revision++;const original=elements.paper.replaceChildren;let fail=true;elements.paper.replaceChildren=function(...args){if(fail){fail=false;throw Error('Synthetic rendering failure')}return original.apply(this,args)};
 await events[0].edition();assert.equal(run('revision'),base);await events[0].edition();assert.equal(run('revision'),edition.revision);
 console.log('PASS: transient rendering failure does not permanently skip a revision');
 elements.font.value='72';elements.font.oninput();assert.equal(elements.paper.style.fontSize,'72px');assert.equal(elements.fontValue.textContent,'72 px');assert.equal(messages.at(-1).font,72);
 console.log('PASS: font slider input immediately updates operator and presenter state');
 elements.screen.scrollTop=0;edition.payload.stories[1].status='derrubada';edition.revision++;await run('poll()');assert.equal(run('items.length'),1);
 console.log('PASS: dropped future story is excluded from TP');
 context.window.getScreenDetails=async()=>({screens:[{label:'Main',left:0,top:0,width:1920,height:1080},{label:'TP',left:-1920,top:0,width:1920,height:1080}]});
 await elements.detectScreens.onclick();elements.monitor.value='1';let opened;
 context.window.open=(url,name,features)=>{opened={url,name,features};return {}};
 await elements.display.onclick();assert.match(opened.features,/left=-1920/);assert.match(opened.url,/display=/);
 console.log('PASS: monitor selection passes negative coordinates to presenter popup');
 context.window.open=()=>null;await elements.display.onclick();assert.match(elements.tpStatus.textContent,/Permita/);
 console.log('PASS: blocked popup reports an actionable message');
})().catch(e=>{console.error(e);process.exitCode=1;});
