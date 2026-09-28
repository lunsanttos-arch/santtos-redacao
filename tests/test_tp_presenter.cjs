// Exercises the actual presenter script without an operator or browser timers.
// Simplified DOM: layout, browser throttling and visual output are not tested.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element{
 constructor(){this.children=[];this.dataset={};this.style={};this.scrollTop=0;this.clientHeight=1000;this.classList={add(){},toggle(){}};}
 replaceChildren(){this.children=[];}
 append(...nodes){for(const n of nodes){n.parent=this;this.children.push(n);}}
 set textContent(t){this.text=t;this.children=[];}
 get offsetTop(){return this.parent?200+300*this.parent.children.indexOf(this):0;}
 get offsetHeight(){return 300;}
}
const els={};for(const id of ['paper','screen','apply','tpStatus'])els[id]=new Element();
const events=[],channels=[];
let edition={revision:1,approval:0,payload:{stories:[{id:'a',title:'A',tp:'A'},{id:'b',title:'B',tp:'B'}]}};
const context=vm.createContext({URLSearchParams,Uint8Array,crypto:require('node:crypto').webcrypto,AbortController,setTimeout,clearTimeout,
 location:{search:'?id=test&display=channel'},document:{getElementById:id=>els[id],createElement:()=>new Element(),body:{classList:{add(){}}},addEventListener(){}},window:{addEventListener(){}},
 BroadcastChannel:class{constructor(){channels.push(this)}postMessage(){}},EventSource:class{constructor(){events.push(this)}addEventListener(name,cb){this[name]=cb}},
 fetch:async()=>({ok:true,json:async()=>structuredClone(edition)}),setInterval(){},requestAnimationFrame(){}});
vm.runInContext(fs.readFileSync(require('node:path').join(__dirname,'../static/tp.js'),'utf8'),context);
const run=s=>vm.runInContext(s,context);
(async()=>{
 await new Promise(r=>setImmediate(r));assert.equal(run('revision'),1);
 edition.payload.stories.reverse();edition.revision=2;
 await events[0].edition();assert.equal(els.paper.children[0].dataset.id,'b');assert.equal(run('revision'),2);
 console.log('PASS: presenter updates order from server event without an operator');
 channels[0].onmessage({data:{kind:'state',revision:1,items:[{id:'a',title:'Old',tp:'Old'}],font:48}});
 assert.equal(els.paper.children[0].dataset.id,'b');
 console.log('PASS: stale operator message cannot restore the previous order');
})().catch(e=>{console.error(e);process.exitCode=1;});
