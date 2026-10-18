'use strict';
const $=id=>document.getElementById(id),params=new URLSearchParams(location.search),editionId=params.get('id'),displayToken=params.get('display');
const channelId=displayToken||Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,'0')).join(''),channel=new BroadcastChannel('santtos-tp-'+channelId);
const screen=$('screen'),paper=$('paper');let tpControl=false,tpServerRevision=-1,tpServerOnAir=null,tpAirBusy=false,tpAirRetry=0,tpFinishedId=null,tpFinishRequested=null,tpAuthBlocked=false;
let items=[],incoming=[],revision=-1,approval=null,pending=false,playing=false,last=0,frame=0,connected=false,fetching=false,scrollAccumulator=0,lastScroll=0,repoll=false;
function current(){const nodes=[...paper.children],line=screen.scrollTop+screen.clientHeight*.22;let active=nodes[0];for(const node of nodes){if(node.offsetTop<=line)active=node;else break;}return active?{id:active.dataset.id,offset:line-active.offsetTop,fraction:Math.max(0,(line-active.offsetTop)/Math.max(1,active.offsetHeight))}:null;}
function render(list,anchor){paper.replaceChildren();for(const item of list){const section=document.createElement('section');section.className='segment';section.dataset.id=item.id;const h=document.createElement('h2');h.textContent=item.title;const p=document.createElement('p');p.textContent=item.tp||'[ SEM TEXTO DE TP — AVANÇAR PARA A PRÓXIMA PAUTA ]';if(!item.tp)p.className='emptyTp';section.append(h,p);paper.append(section);}if(!list.length){const p=document.createElement('p');p.textContent='Nenhuma pauta disponível nesta edição.';p.className='emptyTp';paper.append(p);}if(anchor){const node=[...paper.children].find(n=>n.dataset.id===anchor.id);if(node)screen.scrollTop=node.offsetTop+anchor.offset-screen.clientHeight*.22;}if(!displayToken){$('jump').replaceChildren();for(const item of list){const o=document.createElement('option');o.value=item.id;o.textContent=item.title;$('jump').append(o);}}}
function sync(force=false){if(displayToken)return;markCurrentOnAir();const anchor=current();channel.postMessage({kind:'state',revision,approval,items:force?items:undefined,anchor,font:Number($('font').value),mirrorX:$('mirrorX').checked,mirrorY:$('mirrorY').checked});}
// Only the operator writes status. The presenter follows without sending duplicates.
async function markCurrentOnAir(){
 if(displayToken||!tpControl||tpAuthBlocked||!connected||tpAirBusy||Date.now()<tpAirRetry)return;
 const id=current()?.id;
 if(!id||!incoming.some(s=>s.id===id))return;
 if(tpFinishedId===id)return;
 const finishing=tpFinishRequested===id&&tpServerOnAir===id;
 if(!finishing&&tpServerOnAir===id)return;
 tpAirBusy=true;const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),8000);
 try{
  const res=await fetch('/api/edition',{method:'POST',headers:{'Content-Type':'application/json','X-Santtos-Request':'1'},signal:controller.signal,body:JSON.stringify({id:editionId,revision:tpServerRevision,action:finishing?'tp_finish':'tp_onair',story_id:id})});
  const result=await res.json();
  if(!res.ok){if(res.status===401||res.status===403)tpAuthBlocked=true;throw Error(result.error||'Não foi possível atualizar a situação da pauta.');}
  tpServerRevision=result.revision;tpServerOnAir=finishing?null:id;
  if(finishing){tpFinishedId=id;tpFinishRequested=null;}
 }catch(error){tpAirRetry=Date.now()+1000;setStatus('Situação não sincronizada: '+error.message,true);}
 finally{clearTimeout(timeout);tpAirBusy=false;}
}
function finishCurrent(){
 if(displayToken||pending)return;
 const id=current()?.id;
 if(id&&id===incoming.at(-1)?.id&&id!==tpFinishedId){tpFinishRequested=id;markCurrentOnAir();}
}
screen.addEventListener?.('scroll',()=>{if(screen.scrollTop>2&&screen.scrollTop+screen.clientHeight>=screen.scrollHeight-2)finishCurrent();});
function setStatus(text,warning=false){$('tpStatus').textContent=text;$('tpStatus').style.color=warning?'#ffd085':'#b9c8d6';}
function play(value){if(value){tpFinishedId=null;tpFinishRequested=null;}playing=value;$('play').textContent=playing?'❚❚ Pausar':'▶ Iniciar';}
function updatePending(){ $('apply').hidden=!pending;if(pending)setStatus('A pauta em leitura foi alterada ou retirada. O trecho atual foi preservado. Pause e aplique quando for conveniente.',true);}
async function poll(){if(!editionId)return;if(fetching){repoll=true;return;}fetching=true;const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),8000);try{const res=await fetch('/api/edition?id='+encodeURIComponent(editionId),{cache:'no-store',signal:controller.signal});if(!res.ok)throw Error(res.status===401?'Sessão encerrada. Entre novamente no espelho.':'Servidor indisponível.');const next=await res.json();connected=true;tpControl=next.tp_control===true;if(next.revision>=tpServerRevision){tpServerRevision=next.revision;tpServerOnAir=next.payload.onair||null;}if(next.revision<revision)return;if(next.revision===revision&&next.approval===approval){markCurrentOnAir();if(!pending)setStatus('Conectado · revisão '+revision+' · situação sincronizada com o TP');else updatePending();return;}incoming=next.payload.stories.filter(s=>!['derrubada','proximo_dia'].includes(s.status)&&(!next.approval||s.approved));const anchor=(playing||screen.scrollTop>2)?current():null,oldIndex=items.findIndex(i=>i.id===anchor?.id),old=items.find(i=>i.id===anchor?.id),fresh=incoming.find(i=>i.id===anchor?.id);items=incoming.map(i=>({...i}));pending=!!old&&(!fresh||fresh.tp!==old.tp||fresh.title!==old.title);if(pending){const index=items.findIndex(i=>i.id===old.id);if(index>=0)items[index]=old;else items.splice(Math.min(Math.max(oldIndex,0),items.length),0,old);}render(items,anchor);if(!anchor)screen.scrollTop=0;scrollAccumulator=screen.scrollTop;lastScroll=screen.scrollTop;revision=next.revision;approval=next.approval;if(!pending)setStatus('Conectado · revisão '+revision+' · ordem sincronizada');updatePending();sync(true);}catch(err){connected=false;setStatus(err.message+' O texto carregado continua disponível; novas alterações não estão chegando.',true);}finally{clearTimeout(timeout);fetching=false;if(repoll){repoll=false;setTimeout(poll,0);}}}
function jump(id){tpFinishedId=null;tpFinishRequested=null;const n=[...paper.children].find(n=>n.dataset.id===id);if(n){screen.scrollTop=Math.max(0,n.offsetTop-screen.clientHeight*.22);$('jump').value=id;sync(true);}}
function move(step){const id=current()?.id,index=items.findIndex(i=>i.id===id);const target=items[index+step];if(target){if(pending){items=incoming.map(i=>({...i}));pending=false;render(items);updatePending();}jump(target.id);}else if(step>0)finishCurrent();}
function tick(t){const dt=last?Math.min(t-last,80)/1000:0;last=t;if(playing&&!displayToken){if(Math.abs(screen.scrollTop-lastScroll)>1)scrollAccumulator=screen.scrollTop;scrollAccumulator+=Number($('speed').value)*dt;screen.scrollTop=scrollAccumulator;lastScroll=screen.scrollTop;if(screen.scrollTop+screen.clientHeight>=screen.scrollHeight-2){finishCurrent();play(false);}}else{scrollAccumulator=screen.scrollTop;lastScroll=screen.scrollTop;}if(!displayToken&&++frame%5===0){sync();const id=current()?.id;if(id)$('jump').value=id;}requestAnimationFrame(tick);}
if(displayToken){document.title='Santtos TP '+channelId;document.body.classList.add('display');channel.onmessage=e=>{const s=e.data;if(s.kind!=='state'||(Number.isInteger(s.revision)&&s.revision<revision))return;paper.style.fontSize=s.font+'px';screen.classList.toggle('mirrorX',s.mirrorX);screen.classList.toggle('mirrorY',s.mirrorY);if(s.items){items=s.items;render(items);revision=s.revision??revision;approval=s.approval??approval;}if(s.anchor){const n=[...paper.children].find(n=>n.dataset.id===s.anchor.id);if(n)screen.scrollTop=n.offsetTop+s.anchor.fraction*n.offsetHeight-screen.clientHeight*.22;}};channel.postMessage({kind:'ready'});paper.textContent='Aguardando o operador…';document.ondblclick=()=>document.documentElement.requestFullscreen?.();}else{
channel.onmessage=e=>{if(e.data.kind==='ready')sync(true);};
$('play').onclick=()=>play(!playing);$('previous').onclick=()=>move(-1);$('next').onclick=()=>move(1);$('jump').onchange=()=>jump($('jump').value);$('speed').oninput=()=>{$('speedValue').textContent=$('speed').value;};$('font').oninput=$('font').onchange=()=>{const anchor=current();$('font').value=Math.max(24,Math.min(100,Number($('font').value)||48));paper.style.fontSize=$('font').value+'px';$('fontValue').textContent=$('font').value+' px';if(anchor){const node=[...paper.children].find(n=>n.dataset.id===anchor.id);if(node)screen.scrollTop=Math.max(0,node.offsetTop+anchor.fraction*node.offsetHeight-screen.clientHeight*.22);}sync(true);};
for(const id of ['mirrorX','mirrorY'])$(id).onchange=()=>sync(true);
$('detectScreens').onclick=detectMonitors;
$('display').onclick=projectTP;
$('full').onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen();};
$('apply').onclick=()=>{play(false);const anchor=current();items=incoming.map(i=>({...i}));render(items,anchor);pending=false;updatePending();setStatus('Alteração aplicada · rolagem pausada. Confira a posição antes de iniciar.');sync(true);};
document.onkeydown=e=>{if(['INPUT','SELECT','TEXTAREA','BUTTON'].includes(document.activeElement.tagName))return;if(e.code==='Space'){e.preventDefault();play(!playing);}if(['ArrowUp','ArrowDown'].includes(e.code)){e.preventDefault();$('speed').value=Math.max(5,Math.min(180,Number($('speed').value)+(e.code==='ArrowUp'?5:-5)));$('speed').oninput();}};
window.addEventListener('beforeunload',e=>{if(playing){e.preventDefault();e.returnValue='';}});
requestAnimationFrame(tick);
}

// Both operator and presenter subscribe, so an inactive operator tab cannot
// prevent the presenter from receiving rundown changes.
if(editionId){
 const editionBus=new BroadcastChannel('santtos-edition-changes');
 editionBus.onmessage=e=>{if(e.data.id===editionId)poll();};
 const events=new EventSource('/api/events?id='+encodeURIComponent(editionId));
 events.addEventListener('edition',()=>poll());
 events.onopen=()=>poll();
 events.onerror=()=>poll();
 window.addEventListener('focus',()=>poll());
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)poll();});
 poll();setInterval(poll,1000);
}

// A separate popup follows the operator through BroadcastChannel. LAN HTTP
// uses the installed Windows helper because getScreenDetails requires a secure context.
let monitorList=[],screenDetails=null,monitorMode='';
async function desktopJob(mode,extra={}){
 const res=await fetch('/api/desktop/start',{method:'POST',headers:{'Content-Type':'application/json','X-Santtos-Request':'1'},body:JSON.stringify({mode,...extra})});const job=await res.json();if(!res.ok)throw Error(job.error||'Falha na integração local.');
 window.location.href='santtos-redacao://desktop?server='+encodeURIComponent(location.origin)+'&ticket='+encodeURIComponent(job.ticket);
 const until=Date.now()+60000;
 while(Date.now()<until){await new Promise(resolve=>setTimeout(resolve,700));const r=await fetch('/api/desktop/result?ticket='+encodeURIComponent(job.ticket),{cache:'no-store'});const result=await r.json();if(!r.ok)throw Error(result.error||'Falha na integração local.');if(result.status==='ok')return result;if(result.status==='error')throw Error(result.message);if(result.status==='cancelled')throw Error('Operação cancelada.');}
 throw Error('A integração não respondeu. Execute INSTALAR-INTEGRACAO-WINDOWS.bat neste computador e tente novamente.');
}
async function detectMonitors(){
 $('detectScreens').disabled=true;
 try{
  if(window.getScreenDetails){screenDetails=await window.getScreenDetails();monitorList=Array.from(screenDetails.screens);monitorMode='browser';}
  else{const result=await desktopJob('screens');monitorList=result.screens;monitorMode='native';}
  const select=$('monitor');select.replaceChildren();monitorList.forEach((m,i)=>{const option=document.createElement('option');option.value=String(i);option.textContent=(m.label||'Monitor '+(i+1))+' · '+m.width+'×'+m.height;select.append(option);});
  if(monitorMode==='browser'){const other=monitorList.findIndex(m=>m!==screenDetails.currentScreen);select.value=String(other>=0?other:0);}else select.value=String(monitorList.length>1?1:0);
  setStatus('Monitores detectados. Escolha o destino e clique em Projetar TP.');
 }catch(error){setStatus(error.message+' Se o navegador solicitar, permita o acesso aos monitores.',true);}
 finally{$('detectScreens').disabled=false;}
}
async function projectTP(){
 const selected=$('monitor').value,m=selected===''?null:monitorList[Number(selected)];
 if(!m){setStatus('Clique em Detectar monitores e escolha o monitor de projeção.',true);return;}
 const left=m.availLeft??m.left,top=m.availTop??m.top,width=m.availWidth??m.width,height=m.availHeight??m.height;
 const w=window.open('/tp?id='+encodeURIComponent(editionId)+'&display='+encodeURIComponent(channelId),'santtos-display-'+channelId,`popup=yes,left=${left},top=${top},width=${width},height=${height}`);
 if(!w){setStatus('Permita a abertura de janelas para projetar o TP.',true);return;}
 try{if(monitorMode==='native')await desktopJob('project',{monitor:m.id,channel:channelId});else{w.moveTo?.(left,top);w.resizeTo?.(width,height);}setStatus('TP projetado. Dê dois cliques na tela do apresentador para entrar em tela cheia.');sync(true);}
 catch(error){setStatus(error.message,true);}
}
if(!displayToken&&typeof ResizeObserver!=='undefined')new ResizeObserver(()=>{const height=$('controls').getBoundingClientRect().height+$('tpStatus').getBoundingClientRect().height;document.documentElement.style.setProperty('--tp-top',height+'px');}).observe($('controls'));
