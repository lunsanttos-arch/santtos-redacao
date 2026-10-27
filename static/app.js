'use strict';
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const editionBus=new BroadcastChannel('santtos-edition-changes');
let state, programId, editionId, edition, setup=false, editRevision, dragged, timer, pollBusy=false;
const lead=()=>['admin','diretor','editor','produtor'].includes(state.user.role);
const videoEditor=()=>['admin','diretor','editor'].includes(state.user.role);
const reorderAllowed=()=>['admin','diretor','editor'].includes(state.user.role);
async function api(path,body){const r=await fetch('/api/'+path,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json','X-Santtos-Request':'1'}:{},body:body?JSON.stringify(body):undefined});const data=await r.json();if(!r.ok){if(r.status===401&&path!=='login'){clearInterval(timer);$('auth').hidden=false;$('app').hidden=true;}throw Error(data.error||'Falha na conexão.');}if(body&&path==='edition')editionBus.postMessage({id:body.id});return data;}
function toast(text){$('toast').textContent=text;$('toast').hidden=false;clearTimeout(toast.t);toast.t=setTimeout(()=>$('toast').hidden=true,6500);}
function duration(n){return `${Math.floor(n/60).toString().padStart(2,'0')}:${(n%60).toString().padStart(2,'0')}`;}
function seconds(s){if(!/^\d+:[0-5]\d$/.test(s))throw Error('Use duração no formato mm:ss.');const [m,n]=s.split(':').map(Number);return m*60+n;}
function localDay(){const d=new Date();return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;}
async function start(){const status=await api('status');setup=status.setup;$('authTitle').textContent=setup?'Configurar administrador':'Entrar na redação';$('nameLabel').hidden=!setup;if(!setup){try{await load();}catch{}}}
$('loginForm').onsubmit=async e=>{e.preventDefault();$('authError').textContent='';try{const body={name:$('authName').value,login:$('authLogin').value,password:$('authPass').value};if(setup){await api('setup',body);setup=false;$('nameLabel').hidden=true;$('authTitle').textContent='Entrar na redação';}await api('login',body);$('authPass').value='';await load();}catch(err){$('authError').textContent=err.message;}};
async function load(){state=await api('state');$('auth').hidden=true;$('app').hidden=false;$('app').classList.toggle('roleDtv',state.user.role==='dtv');$('userLabel').textContent=`${state.user.name} · ${state.user.role}`;$('usersBtn').hidden=state.user.role!=='admin';$('addStory').hidden=state.user.role==='dtv';$('newProgram').hidden=!lead();$('boardView').hidden=!lead();if(!lead())setView(false);for(const id of ['models','requestStory'])$(id).hidden=!lead();$('utcConfig').hidden=!['admin','diretor','produtor'].includes(state.user.role);$('newEdition').hidden=!lead();$('programSettings').hidden=!lead();programId=state.programs.some(p=>p.id===programId)?programId:state.programs[0]?.id;renderNav();renderEdition();$('rundownView').hidden=state.user.role==='editor';if(state.user.role==='editor'){setView(true);await refreshBoard();}clearInterval(timer);timer=setInterval(poll,1500);}
function renderNav(){$('programs').innerHTML=state.programs.map(p=>`<button data-program="${p.id}" class="${p.id===programId?'active':''}">${esc(p.name)}</button>`).join('');$('programLabel').textContent=state.programs.find(p=>p.id===programId)?.name||'';const list=state.editions.filter(e=>e.program_id===programId);$('editions').innerHTML=list.map(e=>`<button data-edition="${e.id}" class="${e.id===editionId?'active':''}">${esc(e.day.split('-').reverse().join('/'))}<small>${esc(e.label)}</small></button>`).join('');}
$('programs').onclick=e=>{const b=e.target.closest('[data-program]');if(!b)return;programId=b.dataset.program;editionId=null;edition=null;renderNav();renderEdition();};
$('editions').onclick=async e=>{const b=e.target.closest('[data-edition]');if(b)try{await selectEdition(b.dataset.edition);}catch(err){toast(err.message);}};
async function selectEdition(id){const data=await api('edition?id='+id);editionId=id;edition=data;renderNav();renderEdition();}
function renderEdition(){if(state.user.role==='dtv'){renderDtv();return;}const yes=!!edition;$('utcConfig').disabled=!programId;$('empty').hidden=yes;$('editionContent').hidden=!yes;for(const id of ['export','openTp','history','models','requestStory'])$(id).disabled=!yes;$('editionLabel').textContent=yes?`${edition.day.split('-').reverse().join('/')} · ${edition.label}`:'Escolha uma edição';if(!yes)return;const p=edition.payload, stories=p.stories,total=stories.filter(s=>!['derrubada','proximo_dia'].includes(s.status)).reduce((n,s)=>n+s.duration,0),balance=p.target-total;$('count').textContent=stories.length;$('total').textContent=duration(total);$('balance').textContent=`${balance<0?'-':'+'}${duration(Math.abs(balance))}`;$('balance').className=balance<0?'warning':'';$('syncNote').textContent=`Salvo no servidor · revisão ${edition.revision}`;$('timing').hidden=!lead();$('offair').hidden=!lead();let start=p.start.split(':').reduce((h,m)=>h*60+Number(m),0)*60;$('rundown').innerHTML=stories.map((s,i)=>{const stamp=new Date(start*1000).toISOString().slice(11,19);if(!['derrubada','proximo_dia'].includes(s.status))start+=s.duration;if($('myStories').checked&&s.owner!==state.user.id)return '';return `<tr data-id="${s.id}" class="${p.onair===s.id?'live':''}"><td><span class="handle" draggable="${reorderAllowed()}" title="Arrastar pauta">⠿</span></td><td>${String(i+1).padStart(2,'0')}<div>${reorderAllowed()?`<button class="tiny" data-move="-1" aria-label="Subir pauta" ${i===0?'disabled':''}>↑</button><button class="tiny" data-move="1" aria-label="Descer pauta" ${i===stories.length-1?'disabled':''}>↓</button>`:''}</div></td><td><button class="storyTitle" data-edit>${esc(s.title)}${s.fixed?' · FIXA':''}</button><small>${esc(s.reporter)}${p.onair===s.id?' · NO AR':''}</small></td><td>${s.media.length?s.media.map((v,vi)=>`<div class="videoSummary"><span class="badge">${esc(v.type)}</span> <button class="videoLink" data-reveal="${vi}" title="Mostrar vídeo no Explorador">${esc(v.title)}</button></div>`).join(''):'<small>Sem vídeo</small>'}</td><td>${stamp}</td><td>${duration(s.duration)}</td><td>${statusControl(s)}</td><td><small>${s.tp?'TP ✓':'TP —'} · ${s.gc_main||s.gc_secondary?'GC ✓':'GC —'} · ${s.media.length} mídia(s)</small><small>${edition.approval?(s.approved?'Aprovada':'Revisão pendente'):'Sem aprovação obrigatória'}</small></td><td>${lead()?'<button class="tiny" data-live>No ar</button>':''}</td></tr>`;}).join('');}
async function poll(){if(pollBusy)return;pollBusy=true;try{const nextState=await api('state');state=nextState;const polledId=editionId;if(polledId){const latest=await api('edition?id='+polledId);if($('deliveryDialog').open&&deliveryContext?.id===polledId)updateDeliveryWorkflow(latest);if(polledId===editionId&&(latest.revision!==edition.revision||latest.approval!==edition.approval)){if($('storyDialog').open){$('storyError').textContent='A edição mudou enquanto você escreve. Seu texto permanece aqui; copie-o antes de fechar e recarregar para comparar as alterações.';}else{edition=latest;renderEdition();}}}renderNav();if(boardVisible&&!$('storyDialog').open&&!$('deliveryDialog').open)await refreshBoard();$('connection').textContent='● Conectado';$('connection').className='';}catch{$('connection').textContent='● Sem conexão · dados exibidos podem estar desatualizados';$('connection').className='warning';}finally{pollBusy=false;}}
async function change(action,extra={}){if(!edition)throw Error('Escolha uma edição.');await api('edition',{id:editionId,revision:edition.revision,action,...extra});await selectEdition(editionId);}
$('rundown').onclick=async e=>{const tr=e.target.closest('tr');if(!tr)return;try{const reveal=e.target.closest('[data-reveal]');if(reveal){await desktop('reveal',{edition_id:editionId,story_id:tr.dataset.id,media_index:Number(reveal.dataset.reveal)});return;}if(e.target.closest('[data-edit]'))openStory(tr.dataset.id);if(e.target.closest('[data-live]'))await change('onair',{story_id:tr.dataset.id});const m=e.target.closest('[data-move]');if(m){const order=edition.payload.stories.map(s=>s.id),i=order.indexOf(tr.dataset.id),j=i+Number(m.dataset.move);if(j>=0&&j<order.length){[order[i],order[j]]=[order[j],order[i]];await change('reorder',{order});}}}catch(err){toast(err.message);}};
$('rundown').ondragstart=e=>{if(!reorderAllowed())return e.preventDefault();dragged=e.target.closest('tr')?.dataset.id;e.dataTransfer.setData('text/plain',dragged);};
$('rundown').ondragover=e=>{if(reorderAllowed())e.preventDefault();};
$('rundown').ondrop=async e=>{e.preventDefault();const target=e.target.closest('tr')?.dataset.id;if(!target||!dragged||target===dragged)return;const order=edition.payload.stories.map(s=>s.id);order.splice(order.indexOf(dragged),1);order.splice(order.indexOf(target),0,dragged);try{await change('reorder',{order});}catch(err){toast(err.message);}dragged=null;};
let storyOpenToken=0;
function openStory(id){if(state.user.role==='editor'){openDelivery(id);return;}storyOpenToken++;const s=edition.payload.stories.find(s=>s.id===id)||{title:'',reporter:state.user.name,duration:0,media:[],approved:false};editRevision=edition.revision;$('storyId').value=id||'';for(const k of ['title','reporter','tp','gc_title','gc_secondary','gc_main','notes','material_folder','script'])$(k).value=s[k]||'';$('duration').value=duration(s.duration);$('fixed').checked=!!s.fixed;$('requires_video').checked=s.requires_video!==false;$('requires_tp').checked=s.requires_tp!==false;$('requestInfo').textContent=s.requested_by?`Solicitada por ${s.requested_by}${s.deadline?' · Prazo: '+s.deadline:''}`:'';$('approved').checked=s.approved;$('approved').disabled=!lead();$('storyError').textContent='';$('storyRevision').textContent=`Revisão ${editRevision} · salvar confirma as alterações`;$('storyHeading').textContent=id?'Editar pauta':'Nova pauta';const can=state.user.role!=='dtv'&&(lead()||!id||s.owner===state.user.id);$('storyHeading').textContent=can?(id?'Editar pauta':'Nova pauta'):'Consultar pauta';$('finalVideos').hidden=!id;$('videoPanel').replaceChildren();s.media.forEach((video,index)=>addVideoRow(video,can&&videoEditor(),index));$('addVideo').hidden=!can||!videoEditor();$('manualVideo').hidden=!can||!videoEditor();$('saveStory').disabled=!can;$('pickMaterialFolder').hidden=!can;$('pickMaterialFolder').disabled=!can;$('deleteStory').hidden=!id||!lead();$('storyForm').querySelectorAll('input:not([type=hidden]),textarea,select').forEach(el=>el.disabled=!can);$('videoPanel').querySelectorAll('input,select').forEach(el=>el.disabled=!can||!videoEditor());$('approved').disabled=!lead();$('fixed').disabled=!lead();gcPreview();$('storyDialog').showModal();}
function gcPreview(){$('gcPreviewSecondary').textContent=$('gc_secondary').value||'Texto secundário';$('gcPreviewMain').textContent=$('gc_main').value||'Texto principal';}
$('gc_secondary').oninput=gcPreview;$('gc_main').oninput=gcPreview;
$('addStory').onclick=()=>openStory();
$('storyForm').onsubmit=async e=>{e.preventDefault();if(videoSaving)return;const story={};for(const k of ['title','reporter','tp','gc_title','gc_secondary','gc_main','notes','material_folder','script'])story[k]=$(k).value;try{story.duration=seconds($('duration').value);story.media=[...$('videoPanel').querySelectorAll('.videoRow')].map(row=>({title:row.querySelector('[data-video-title]').value,path:row.querySelector('[data-video-path]').value,type:row.querySelector('[data-video-type]').value}));story.approved=$('approved').checked;story.fixed=$('fixed').checked;story.requires_video=$('requires_video').checked;story.requires_tp=$('requires_tp').checked;$('saveStory').disabled=true;await api('edition',{id:editionId,revision:editRevision,action:$('storyId').value?'edit':'add',story_id:$('storyId').value,story});$('storyDialog').close();await selectEdition(editionId);if(boardVisible)await refreshBoard();toast('Pauta salva.');}catch(err){$('storyError').textContent=err.message;}finally{$('saveStory').disabled=false;}};
$('deleteStory').onclick=async()=>{if(!confirm('Remover esta pauta? Ela ficará no histórico da edição.'))return;try{await api('edition',{id:editionId,revision:editRevision,action:'remove',story_id:$('storyId').value});$('storyDialog').close();await selectEdition(editionId);}catch(err){$('storyError').textContent=err.message;}};
for(const b of document.querySelectorAll('[data-close]'))b.onclick=()=>$(b.dataset.close).close();
function small(title,html){$('smallTitle').textContent=title;$('smallBody').innerHTML=html;$('smallDialog').showModal();}
function smallForm(title,html,submit){small(title,`<form id="smallForm">${html}<p id="smallError" class="warning"></p><button class="primary">Salvar</button></form>`);$('smallForm').onsubmit=async e=>{e.preventDefault();try{await submit(new FormData(e.target));$('smallDialog').close();await load();}catch(err){$('smallError').textContent=err.message;}};}
function programForm(p){smallForm(p?'Configurar programa':'Novo programa',`<label>Nome<input name="name" required value="${esc(p?.name||'')}"></label><label class="check"><input type="checkbox" name="approval" ${p?.approval?'checked':''}> Exigir aprovação para TP, GC e marcação no ar</label><p class="subtle">Padrão: aprovação desligada. O espelho mantém todas as pautas visíveis.</p>`,async f=>{const r=await api('programs',{id:p?.id,name:f.get('name'),approval:f.has('approval')});programId=r.id;});}
$('newProgram').onclick=()=>programForm();$('programSettings').onclick=()=>programForm(state.programs.find(p=>p.id===programId));
$('newEdition').onclick=()=>smallForm('Nova edição',`<label>Data<input name="day" type="date" required value="${localDay()}"></label><label>Nome da edição<input name="label" required value="Principal"></label><label>Modelo<select name="template_id"><option value="">Sem modelo</option>${state.templates.filter(t=>t.program_id===programId).map(t=>`<option value="${t.id}" ${t.is_default?'selected':''}>${esc(t.name)}${t.is_default?' (padrão)':''}</option>`).join('')}</select></label>`,async f=>{const r=await api('editions',{program_id:programId,day:f.get('day'),label:f.get('label'),template_id:f.get('template_id')});await selectEdition(r.id);});
$('timing').onclick=()=>smallForm('Horário do programa',`<label>Início<input type="time" name="start" value="${edition.payload.start}" required></label><label>Duração total (mm:ss)<input name="target" value="${duration(edition.payload.target)}" required></label>`,async f=>change('timing',{start:f.get('start'),target:seconds(f.get('target'))}));
$('offair').onclick=async()=>{try{await change('onair',{story_id:null});}catch(err){toast(err.message);}};
$('refresh').onclick=async()=>{try{await selectEdition(editionId);}catch(err){toast(err.message);}};
$('openTp').onclick=()=>window.open('/tp?id='+editionId,'_blank','noopener');
$('logout').onclick=async()=>{await api('logout',{});clearInterval(timer);location.reload();};
$('usersBtn').onclick=()=>{small('Equipe',state.users.map(u=>`<div class="userRow"><strong>${esc(u.name)}</strong> · ${esc(u.role)}<small> · login: ${esc(u.login)}</small> <button class="tiny" data-password="${u.id}">Redefinir senha</button></div>`).join('')+`<form id="newUser"><h2>Novo usuário</h2><div class="grid"><label>Nome<input name="name" required></label><label>Login<input name="login" required></label></div><label>Senha inicial<input name="password" type="password" minlength="8" required></label><label>Perfil<select name="role">${['reporter','produtor','editor','diretor','dtv','admin'].map(r=>`<option value="${r}">${r==='dtv'?'DTV · vídeos prontos e texto do TP':r}</option>`).join('')}</select></label><p class="warning" id="userError"></p><button class="primary">Cadastrar</button></form>`);$('newUser').onsubmit=async e=>{e.preventDefault();try{await api('users',Object.fromEntries(new FormData(e.target)));$('smallDialog').close();await load();toast('Usuário cadastrado.');}catch(err){$('userError').textContent=err.message;}};for(const b of $('smallBody').querySelectorAll('[data-password]'))b.onclick=()=>{const password=prompt('Nova senha (pelo menos 8 caracteres). As sessões deste usuário serão encerradas.');if(password)api('users',{action:'password',id:b.dataset.password,password}).then(()=>toast('Senha redefinida.')).catch(err=>toast(err.message));};};
$('history').onclick=async()=>{try{const list=await api('history?id='+editionId);small('Histórico da edição',`<p>Restaurar retorna ao estado anterior à ação indicada. O histórico permanece preservado.</p>`+list.map(h=>`<div class="userRow"><strong>Revisão ${h.revision}</strong> · ${esc(h.user_name)} · ${esc(h.action)}<small> · ${new Date(h.stamp*1000).toLocaleString('pt-BR')}</small> ${reorderAllowed()?`<button class="tiny" data-restore="${h.id}">Restaurar</button>`:''}</div>`).join(''));for(const b of $('smallBody').querySelectorAll('[data-restore]'))b.onclick=async()=>{if(confirm('Restaurar esta versão da edição?'))try{await change('restore',{history_id:Number(b.dataset.restore)});$('smallDialog').close();}catch(err){toast(err.message);}};}catch(err){toast(err.message);}};
$('export').onclick=async()=>{try{const {rows}=await api('gcs?id='+editionId);const csv='\ufeff'+rows.map(row=>row.map(v=>'"'+v.replace(/"/g,'""')+'"').join(',')).join('\r\n');const a=document.createElement('a'),url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.href=url;a.download=`GCs-${edition.day}-${edition.label.replace(/[^a-zA-Z0-9_-]/g,'_')}.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);toast(`${rows.length-1} GC(s) exportados.`);}catch(err){toast(err.message);}};
start().catch(err=>{$('authError').textContent=err.message;});

function addVideoRow(video={title:'',path:'',type:'VT'},can=true,index=null){
 const row=document.createElement('div');row.className='videoRow';if(index!==null)row.dataset.index=index;
 row.innerHTML=`<div class="grid"><label>Título do vídeo<input data-video-title required maxlength="200" value="${esc(video.title)}"></label><label>Sinalização deste vídeo<select data-video-type>${state.types.map(t=>`<option ${t===video.type?'selected':''}>${t}</option>`).join('')}</select></label></div><label>Caminho do arquivo<input data-video-path required maxlength="2000" value="${esc(video.path)}" placeholder="Caminho completo ou compartilhado"></label><div class="videoActions"><button type="button" class="primary" data-save-video ${can?'':'hidden'}>Salvar vídeo</button><span data-video-status class="subtle">${index===null?'Não salvo':'Salvo'}</span><button type="button" data-copy>Copiar caminho</button><button type="button" data-remove class="danger" ${can?'':'hidden'}>Remover vídeo</button></div>`;
 row.querySelectorAll('input,select').forEach(el=>el.disabled=!can);
 row.querySelector('[data-remove]').onclick=()=>removeVideo(row);
 row.querySelector('[data-save-video]').onclick=()=>saveVideo(row);
 row.querySelectorAll('input,select').forEach(el=>el.addEventListener('input',()=>row.querySelector('[data-video-status]').textContent='Alterações não salvas'));
 row.querySelector('[data-copy]').onclick=async()=>{const path=row.querySelector('[data-video-path]').value;if(!path)return;try{if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(path);}else{const field=document.createElement('textarea');row.append(field);field.value=path;field.select();const copied=document.execCommand('copy');field.remove();if(!copied)throw Error();}toast('Caminho copiado. Cole no Explorador de Arquivos ou no vMix.');}catch{prompt('Copie o caminho do vídeo:',path);}};
 $('videoPanel').append(row);
}
$('manualVideo').onclick=()=>addVideoRow();
$('addVideo').onclick=async()=>{const owner=$('storyId').value,openedRevision=editRevision;try{const result=await desktop('pick');if(result.status==='ok'&&$('storyDialog').open&&$('storyId').value===owner&&editRevision===openedRevision){addVideoRow({title:result.title,path:result.path,type:'VT'});}else if(result.status==='ok'){toast('A pauta mudou durante a seleção. Selecione o vídeo novamente na pauta desejada.');}}catch(error){toast(error.message);}};

async function desktop(mode,extra={}){
 const {ticket}=await api('desktop/start',{mode,...extra});
 location.href='santtos-redacao://desktop?server='+encodeURIComponent(location.origin)+'&ticket='+ticket;
 toast('Abrindo o Windows. No primeiro uso, instale a integração e permita abrir Santtos Redação no navegador.');
 const until=Date.now()+300000;
 while(Date.now()<until){await new Promise(resolve=>setTimeout(resolve,900));const result=await api('desktop/result?ticket='+ticket);if(result.status==='waiting')continue;if(result.status==='error')throw Error(result.message);return result;}
 throw Error('O Windows não respondeu. Confira a instalação da integração neste computador e tente novamente.');
}
function draftStory(){const story={};for(const k of ['title','reporter','tp','gc_title','gc_secondary','gc_main','notes','material_folder','script'])story[k]=$(k).value;story.duration=seconds($('duration').value);story.approved=$('approved').checked;story.fixed=$('fixed').checked;story.requires_video=$('requires_video').checked;story.requires_tp=$('requires_tp').checked;return story;}
let videoSaving=false;
async function saveVideo(row){
 if(videoSaving)return;const fields=[...row.querySelectorAll('input,select')];if(!fields.every(el=>el.reportValidity())||!$('title').reportValidity())return;
 videoSaving=true;const button=row.querySelector('[data-save-video]');button.disabled=true;
 try{
  if(!$('storyId').value){const added=await api('edition',{id:editionId,revision:editRevision,action:'add',story:{...draftStory(),media:[]}});$('storyId').value=added.story_id;editRevision=added.revision;}
  const video={title:row.querySelector('[data-video-title]').value,path:row.querySelector('[data-video-path]').value,type:row.querySelector('[data-video-type]').value};
  const result=await api('edition',{id:editionId,revision:editRevision,action:'video_save',story_id:$('storyId').value,media_index:row.dataset.index===undefined?null:Number(row.dataset.index),video});
  editRevision=result.revision;row.dataset.index=result.media_index;row.querySelector('[data-video-status]').textContent='Salvo no servidor';$('storyError').textContent='';$('storyRevision').textContent='Revisão '+editRevision+' · vídeo salvo; demais alterações da pauta usam Salvar pauta';
  await selectEdition(editionId);toast('Vídeo salvo.');
 }catch(error){$('storyError').textContent=error.message;}finally{videoSaving=false;button.disabled=false;}
}
async function removeVideo(row){
 if(videoSaving)return;if(row.dataset.index===undefined){row.remove();return;}if(!confirm('Remover este vídeo do cadastro da pauta? O arquivo original não será apagado.'))return;
 videoSaving=true;
 try{const index=Number(row.dataset.index);const result=await api('edition',{id:editionId,revision:editRevision,action:'video_remove',story_id:$('storyId').value,media_index:index});editRevision=result.revision;row.remove();for(const el of $('videoPanel').children){if(el.dataset.index!==undefined&&Number(el.dataset.index)>index)el.dataset.index=Number(el.dataset.index)-1;}await selectEdition(editionId);toast('Vídeo removido do cadastro.');}catch(error){$('storyError').textContent=error.message;}finally{videoSaving=false;}
}


function statusControl(story){
 const allowed=lead()?Object.keys(state.statuses):((state.user.role!=='dtv'&&story.owner===state.user.id&&['em_producao','falta_video','pronta','proximo_dia'].includes(story.status))?['em_producao','falta_video','pronta','proximo_dia']:[]);
 return allowed.length?`<select class="statusSelect" aria-label="Situação de ${esc(story.title)}" data-status>${allowed.map(value=>`<option value="${value}" ${value===story.status?'selected':''}>${esc(state.statuses[value])}</option>`).join('')}</select>`:`<span class="badge">${esc(state.statuses[story.status]||'Em produção')}</span>`;
}
$('rundown').onchange=async e=>{if(!e.target.matches('[data-status]'))return;const id=e.target.closest('tr').dataset.id;try{await change('status',{story_id:id,status:e.target.value});}catch(error){toast(error.message);renderEdition();}};
$('myStories').onchange=renderEdition;
$('requestStory').onclick=()=>smallForm('Solicitar pauta',`<label>Retranca<input name="title" required maxlength="200"></label><label>Responsável<select name="assignee">${state.users.filter(u=>u.role!=='dtv').map(u=>`<option value="${u.id}">${esc(u.name)} · ${esc(u.role)}</option>`).join('')}</select></label><label>Prazo<input name="deadline" type="datetime-local"></label><label>Orientações<textarea name="notes" rows="4"></textarea></label>`,async f=>change('request',{story:{title:f.get('title'),notes:f.get('notes')},assignee:f.get('assignee'),deadline:f.get('deadline')}));
$('models').onclick=()=>{
 smallForm('Modelos e pautas fixas',`<p>Salve a estrutura desta edição para reutilizar nos próximos dias. Cada nova edição recebe cópias independentes.</p><label>Nome do modelo (mesmo nome substitui o modelo)<input name="name" required maxlength="100"></label><label class="check"><input type="checkbox" name="fixed_only" checked> Incluir apenas pautas marcadas como fixas</label><label class="check"><input type="checkbox" name="include_media"> Copiar também os caminhos dos vídeos</label><label class="check"><input type="checkbox" name="is_default" checked> Usar como modelo padrão do programa</label><p class="subtle">Existentes: ${state.templates.filter(t=>t.program_id===programId).map(t=>esc(t.name)).join(', ')||'nenhum'}</p>`,async f=>{await api('templates',{edition_id:editionId,name:f.get('name'),fixed_only:f.has('fixed_only'),include_media:f.has('include_media'),is_default:f.has('is_default')});toast('Modelo salvo. Use-o ao criar uma nova edição.');});
};


// The board uses the same editions, permissions and revision checks as the rundown.
let boardVisible=false, boardGeneration=0, boardEditions=[];
$('boardDay').value=localDay();
function setView(board){
 if(state?.user.role==='editor')board=true;
 boardVisible=board;
 $('editorBoard').hidden=!board;$('rundownMain').hidden=board;$('programs').hidden=board;
 for(const [id,active] of [['boardView',board],['rundownView',!board]]){$(id).classList.toggle('active',active);$(id).setAttribute('aria-pressed',String(active));}
 if(!board)boardGeneration++;
}
$('rundownView').onclick=()=>setView(false);
$('boardView').onclick=async()=>{setView(true);await refreshBoard();};
async function refreshBoard(){
 if(!boardVisible||!lead())return;
 const generation=++boardGeneration,day=$('boardDay').value;
 if(!day){$('boardStatus').textContent='Escolha uma data para ver as pautas.';$('boardColumns').replaceChildren();return;}
 $('boardStatus').textContent='Atualizando pautas…';
 try{
  const listed=state.editions.filter(e=>e.day===day);
  const results=await Promise.all(listed.map(e=>api('edition?id='+encodeURIComponent(e.id))));
  if(generation!==boardGeneration||!boardVisible)return;
  boardEditions=results;renderBoard();
  $('boardStatus').textContent=`${results.reduce((n,e)=>n+e.payload.stories.length,0)} pauta(s) · ${listed.length} edição(ões) · atualizado agora`;
 }catch(error){if(generation===boardGeneration)$('boardStatus').textContent='Não foi possível atualizar o quadro. Os cartões podem estar desatualizados. '+error.message;}
}
function renderBoard(){
 const query=$('boardSearch').value.trim().toLocaleLowerCase('pt-BR');
 $('boardColumns').innerHTML=state.programs.map(program=>{
  const editions=boardEditions.filter(e=>e.program_id===program.id);
  const cards=editions.flatMap(e=>e.payload.stories.map(story=>({story,edition:e}))).filter(({story})=>`${story.title} ${story.reporter||''}`.toLocaleLowerCase('pt-BR').includes(query));
  return `<section class="boardColumn" aria-label="${esc(program.name)}"><div class="boardColumnHead"><h2>${esc(program.name)}</h2><span class="badge">${cards.length}</span></div><div class="boardCards">${cards.map(({story:s,edition:e})=>`<button class="boardCard ${s.status==='no_ar'?'boardLive':''}" data-board-edition="${esc(e.id)}" data-board-story="${esc(s.id)}"><span class="boardEdition">${esc(e.label)}${s.fixed?' · FIXA':''}</span><strong>${esc(s.title)}</strong><span class="badge">${esc(state.statuses[s.status]||'Em produção')}</span><span>${esc(s.reporter||'Sem responsável')}</span>${s.material_folder?`<span class="boardFolder">Pasta: ${esc(s.material_folder)}</span>`:'<span class="subtle">Pasta do material não informada</span>'}<span class="boardCardMeta">${duration(s.duration)} · ${s.media.length} vídeo(s) · TP ${s.tp?'✓':'—'} · GC ${s.gc_main||s.gc_secondary?'✓':'—'}</span>${s.deadline?`<span class="boardDeadline">Prazo: ${esc(s.deadline.replace('T',' '))}</span>`:''}</button>`).join('')||`<p class="boardEmpty">${query?'Nenhuma pauta encontrada.':editions.length?'Nenhuma pauta nesta data.':'Nenhuma edição nesta data.'}</p>`}</div>${state.user.role!=='editor'?`<button class="boardOpenProgram" data-board-program="${esc(program.id)}">Abrir programa no espelho →</button>`:''}</section>`;
 }).join('');
}
$('boardDay').onchange=()=>{boardEditions=[];$('boardColumns').replaceChildren();refreshBoard();};
$('boardSearch').oninput=renderBoard;
$('boardRefresh').onclick=async()=>{try{state=await api('state');await refreshBoard();}catch(error){$('boardStatus').textContent=error.message;}};
$('boardColumns').onclick=async event=>{
 const card=event.target.closest('[data-board-story]'),program=event.target.closest('[data-board-program]');
 try{
  if(card){const selected=await api('edition?id='+encodeURIComponent(card.dataset.boardEdition));if(!$('storyDialog').open){programId=selected.program_id;editionId=selected.id;edition=selected;renderNav();renderEdition();if(!selected.payload.stories.some(s=>s.id===card.dataset.boardStory))throw Error('Esta pauta foi removida. Recarregue o quadro.');openStory(card.dataset.boardStory);}}
  else if(program){programId=program.dataset.boardProgram;editionId=null;edition=null;renderNav();renderEdition();setView(false);}
 }catch(error){toast(error.message);}
};
$('storyDialog').addEventListener('close',()=>{if(boardVisible)refreshBoard();});

$('pickMaterialFolder').onclick=async()=>{
 const token=storyOpenToken,button=$('pickMaterialFolder');button.disabled=true;
 try{
  const result=await desktop('pick_folder');
  if(result.status==='ok'&&$('storyDialog').open&&storyOpenToken===token){
   $('material_folder').value=result.path;
   toast('Pasta selecionada. Clique em Salvar pauta para gravar.');
  }
 }catch(error){toast(error.message);}
 finally{if(storyOpenToken===token)button.disabled=false;}
};

let deliveryContext=null,deliveryToken=0,deliveryBusy=false;
function openDelivery(id){
 const story=edition.payload.stories.find(s=>s.id===id);if(!story)return;
 deliveryToken++;deliveryContext={id:edition.id,revision:edition.revision,story};
 $('deliveryHeading').textContent=story.title;$('deliveryScript').value=story.script||'';
 $('deliveryFolder').value=story.material_folder||'';$('copyDeliveryFolder').disabled=!story.material_folder;
 renderDeliverySent();
 $('deliveryType').innerHTML=state.types.map(t=>`<option>${esc(t)}</option>`).join('');
 $('deliveryError').textContent='';$('deliveryStatus').textContent='';resetDeliveryVideo();renderDeliveryWorkflow(story);$('deliveryDialog').showModal();
}
function resetDeliveryVideo(){const video={title:deliveryContext.story.title,path:'',type:'VT'};$('deliveryTitle').value=video.title;$('deliveryPath').value=video.path;$('deliveryType').value=video.type;}
function renderDeliverySent(){$('deliverySent').innerHTML=deliveryContext.story.media.length?'<h3>Vídeos enviados</h3>'+deliveryContext.story.media.map(v=>`<p class="dtvPath"><strong>${esc(v.title)}</strong><br>${esc(v.path)}</p>`).join(''):'';}
$('copyDeliveryFolder').onclick=async()=>{try{await navigator.clipboard.writeText($('deliveryFolder').value);toast('Caminho da pasta copiado.');}catch{$('deliveryFolder').focus();$('deliveryFolder').select();toast('Pressione Ctrl+C para copiar o caminho selecionado.');}};
function deliveryControls(busy){deliveryBusy=busy;for(const id of ['deliveryTitle','deliveryType','deliveryPath','pickDeliveryVideo','sendDeliveryVideo'])$(id).disabled=busy;}
$('pickDeliveryVideo').onclick=async()=>{
 const token=deliveryToken;deliveryControls(true);
 try{const result=await desktop('pick',{edition_id:deliveryContext.id,story_id:deliveryContext.story.id});if(token===deliveryToken&&$('deliveryDialog').open&&result.status==='ok'){$('deliveryPath').value=result.path;$('deliveryTitle').value=result.title||deliveryContext.story.title;$('deliveryStatus').textContent='Vídeo selecionado. Clique em Enviar caminho do vídeo pronto.';}}
 catch(error){if(token===deliveryToken)$('deliveryError').textContent=error.message;}
 finally{if(token===deliveryToken)deliveryControls(false);}
};
$('deliveryForm').onsubmit=async event=>{
 event.preventDefault();if(deliveryBusy)return;const context=deliveryContext,token=deliveryToken;
 const video={title:$('deliveryTitle').value,path:$('deliveryPath').value,type:$('deliveryType').value};deliveryControls(true);$('deliveryError').textContent='';
 try{const result=await api('edition',{id:context.id,revision:context.revision,story_id:context.story.id,action:'video_save',media_index:null,video});
  if(token!==deliveryToken)return;context.revision=result.revision;context.story.media[result.media_index]=video;
  renderDeliverySent();resetDeliveryVideo();updateDeliveryWorkflow(await api('edition?id='+context.id));$('deliveryStatus').textContent='Caminho do vídeo pronto enviado. Você pode adicionar outro vídeo.';await refreshBoard();
 }catch(error){if(token===deliveryToken)$('deliveryError').textContent=error.message;}
 finally{if(token===deliveryToken)deliveryControls(false);}
};
$('deliveryDialog').addEventListener('close',()=>{deliveryToken++;deliveryControls(false);if(boardVisible)refreshBoard();});

function renderDtv(){
 $('dtvContent').hidden=false;
 if(!edition){$('dtvContent').innerHTML='<h1>Vídeos prontos e TP</h1><p class="subtle">Escolha um programa e uma edição.</p>';return;}
 $('dtvContent').innerHTML=`<div class="pageTitle"><h1>${esc(edition.label)} · ${esc(edition.day.split('-').reverse().join('/'))}</h1><button id="dtvOpenTp" class="primary">Abrir TP ↗</button></div>`+edition.payload.stories.filter(s=>!['derrubada','proximo_dia'].includes(s.status)).map(s=>`<article class="panel dtvStory"><h2>${esc(s.title)}</h2><h3>Vídeos prontos</h3>${s.media.map((v,i)=>`<div class="videoRow"><strong>${esc(v.title)} · ${esc(v.type)}</strong><p class="dtvPath">${esc(v.path)}</p><button data-dtv-reveal="${i}" data-dtv-story="${esc(s.id)}">Mostrar vídeo no Windows</button></div>`).join('')||'<p class="subtle">Vídeo pronto ainda não enviado pelo editor.</p>'}<h3>Texto do TP</h3><pre class="dtvText">${esc(s.tp||'Texto do TP ainda não informado.')}</pre></article>`).join('');
 $('dtvOpenTp').onclick=()=>window.open('/tp?id='+encodeURIComponent(editionId),'_blank','noopener');
}
$('dtvContent').onclick=async event=>{const button=event.target.closest('[data-dtv-reveal]');if(button)try{await desktop('reveal',{edition_id:editionId,story_id:button.dataset.dtvStory,media_index:Number(button.dataset.dtvReveal)});}catch(error){toast(error.message);}};

$('utcConfig').onclick=async()=>{
 const pid=programId;
 if(!pid)return;
 try{
  const render=config=>{
   const url=config.path?new URL(config.path,location.origin).href:'';
   const twoUrl=config.two_field_path?new URL(config.two_field_path,location.origin).href:'';
   const info=config.edition,label=info?info.day.split('-').reverse().join('/')+' · '+info.label:'Nenhuma edição enviada';
   const selected=info?.id||(edition?.program_id===pid?editionId:'');
   small('UTC vMix · JSON Data',`<p>Programa: <strong>${esc(config.program.name)}</strong><br>Edição na fonte: <strong>${esc(label)}</strong><br>Estado: <strong>${config.enabled?'Ativa':'Desativada'}</strong></p>
    <p id="utcCount"><strong>${config.row_count} GC(s) na fonte do programa</strong></p>
    <p>Esta URL é fixa para o programa. Configure no UTC uma única vez. A cada edição, escolha abaixo e clique em Usar esta edição no UTC. Abrir uma edição para consultar não troca os GCs da fonte.</p>
    <label>Edição para alimentar o UTC<select id="utcEditionSelect"><option value="">Escolha uma edição</option>${config.editions.map(e=>`<option value="${esc(e.id)}" ${e.id===selected?'selected':''}>${esc(e.day.split('-').reverse().join('/')+' · '+e.label)}</option>`).join('')}</select></label><button id="utcPublish" class="primary" ${selected?'':'disabled'}>Usar esta edição no UTC</button>
    <p>JSONPath <code>$.rows[*]</code> · Group By <strong>1</strong> · Table marcado.</p>
    <p>Formato padrão: <code>título|secundário|principal</code>. São três colunas e três destinos em Title Mapping, nesta ordem.</p>
    <details><summary>Conferir GCs enviados (${config.row_count})</summary><div class="tableWrap"><table><thead><tr><th>Título</th><th>Secundário</th><th>Principal</th></tr></thead><tbody>${config.preview.map(gc=>`<tr><td>${esc(gc.titulo)}</td><td>${esc(gc.texto_secundario)}</td><td>${esc(gc.texto_principal)}</td></tr>`).join('')}</tbody></table></div></details>
    ${config.excluded.length?`<details><summary>Pautas fora da fonte (${config.excluded.length})</summary>${config.excluded.map(item=>`<p>${esc(item.story)}: ${esc(item.reason)}</p>`).join('')}</details>`:''}
    ${url?`<label>URL padrão · 3 campos<input id="utcUrl" readonly value="${esc(url)}"></label><button id="utcCopy">Copiar URL · 3 campos</button>
     <details><summary>Meu título do vMix só tem Headline e Description</summary><p>Esta opção mantém o título como identificação na lista do UTC e envia os dois textos ao vMix. Mapeie primeiro <strong>Description.Text</strong> (secundário) e depois <strong>Headline.Text</strong> (principal).</p><label>URL · 2 campos com título na lista<input id="utcTwoUrl" readonly value="${esc(twoUrl)}"></label><button id="utcCopyTwo">Copiar URL · 2 campos</button><p>Use também JSONPath <code>$.rows[*]</code>, Group By <strong>1</strong> e Table marcado.</p></details>
     <p>Se a URL contém localhost, abra o Santtos pelo IP do servidor e copie novamente para usar em outro PC.</p><p>A URL contém uma chave de leitura dos GCs. Compartilhe somente com a operação.</p>${config.enabled?'<button id="utcDisable" class="danger">Desativar fonte</button>':'<button id="utcEnable">Reativar fonte</button>'} <button id="utcRotate">Renovar chave</button>`:'<p>A fonte ainda não foi configurada. Escolha a edição acima e clique em Usar esta edição no UTC para gerar a URL fixa.</p>'}
    <button id="utcRefresh">Conferir novamente</button><p id="utcError" class="warning" role="alert"></p><p>O UTC usa | como separador; esse caractere nos textos vira ¦ apenas na saída. Quebras de linha viram espaços. No widget JSON Data do UTC, deixe Title Mapping vazio. Somente a lista de GCs deve mapear Description e Headline. Configure a atualização periódica no UTC e ensaie antes de colocar no ar.</p>`);
   for(const [button,operation] of [['utcEnable','enable'],['utcRotate','rotate'],['utcDisable','disable']]){
    if(!$(button))continue;
    $(button).onclick=async()=>{
     if(operation!=='enable'&&!confirm(operation==='rotate'?'Invalidar a URL atual? Será necessário atualizar a fonte no UTC.':'Desativar a fonte deste programa no UTC?'))return;
     const control=$(button);control.disabled=true;
     try{render(await api('utc/config',{program_id:pid,operation}));}catch(err){$('utcError').textContent=err.message;control.disabled=false;}
    };
   }
   for(const [button,field,value] of [['utcCopy','utcUrl',url],['utcCopyTwo','utcTwoUrl',twoUrl]]){
    if($(button))$(button).onclick=async()=>{
     try{await navigator.clipboard.writeText(value);toast('URL da fonte UTC copiada.');}
     catch{$(field).focus();$(field).select();$('utcError').textContent='Copie a URL selecionada com Ctrl+C.';}
    };
   }
   $('utcEditionSelect').onchange=()=>{$('utcPublish').disabled=!$('utcEditionSelect').value;};
   $('utcPublish').onclick=async()=>{
    const chosen=$('utcEditionSelect').value;if(!chosen)return;
    $('utcPublish').disabled=true;
    try{render(await api('utc/config',{program_id:pid,edition_id:chosen,operation:'publish'}));toast('Edição enviada ao UTC. A URL do programa permanece a mesma.');}
    catch(err){$('utcError').textContent=err.message;$('utcPublish').disabled=false;}
   };
   $('utcRefresh').onclick=async()=>{try{render(await api('utc/config?program_id='+encodeURIComponent(pid)));}catch(err){$('utcError').textContent=err.message;}};
  };
  render(await api('utc/config?program_id='+encodeURIComponent(pid)));
 }catch(err){toast(err.message);}
};
