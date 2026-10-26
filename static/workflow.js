'use strict';
const editingLabels={aguardando:'Aguardando material',editando:'Editando',pronto:'Vídeo pronto'};
const canArrangeBlocks=()=>['admin','diretor'].includes(state?.user.role);
const canTimeLive=()=>['admin','diretor','produtor'].includes(state?.user.role);
function storyChanged(story){return ('editing_started_at' in story||story.editing_state!=='aguardando')&&story.content_revision>story.editor_seen_revision;}
function workflowClock(value){return duration(Math.max(0,Math.floor(value)));}
function storyWorkflow(editionData,id){return editionData.workflow?.stories.find(s=>s.id===id);}

// Extend the existing views so every refresh uses the same edition revision.
const originalRenderEdition=renderEdition;
renderEdition=function(){originalRenderEdition();renderWorkflow();};
const originalRenderBoard=renderBoard;
renderBoard=function(){
 originalRenderBoard();
 for(const card of $('boardColumns').querySelectorAll('[data-board-story]')){
  const data=boardEditions.find(e=>e.id===card.dataset.boardEdition),story=data?.payload.stories.find(s=>s.id===card.dataset.boardStory);
  if(!story)continue;
  const info=storyWorkflow(data,story.id),meta=document.createElement('div');meta.className='workflowCardMeta';
  meta.innerHTML=`<span class="badge editing-${esc(story.editing_state)}">${esc(editingLabels[story.editing_state]||editingLabels.aguardando)}</span>${info?.warnings.length?`<span class="warning">${info.warnings.length} pendência(s)</span>`:''}${info?.editing_changed?'<strong class="warning">Roteiro/pauta alterada — revisar</strong>':''}`;
  card.append(meta);
 }
};

function renderWorkflow(){
 if(!edition||state.user.role==='dtv'){return;}
 const report=edition.workflow;if(!report)return;
 const live=report.live,states={idle:'Não iniciado',running:'Ao vivo',paused:'Pausado',finished:'Encerrado'};
 const actions=live.state==='idle'?[['start','Iniciar programa']]:live.state==='running'?[['pause','Pausar cronômetro'],['finish','Encerrar medição']]:live.state==='paused'?[['resume','Retomar'],['finish','Encerrar medição'],['reset','Reiniciar medição']]:[['reset','Reiniciar medição']];
 $('workflowPanel').innerHTML=`<div class="liveHeading"><h2>Tempo ao vivo <span class="badge">${states[live.state]}</span></h2><div class="actions">${canTimeLive()?actions.map(([operation,label])=>`<button data-live-operation="${operation}" ${operation==='start'?'class="primary"':''}>${label}</button>`).join(''):''}${canArrangeBlocks()?'<button id="addBlock">+ Adicionar bloco</button>':''}</div></div><div class="liveMetrics"><div><span>REALIZADO</span><strong id="liveElapsed"></strong></div><div><span>TEMPO RESTANTE DO PROGRAMA</span><strong id="liveRemaining"></strong></div><div><span>PREVISÃO DE FECHAMENTO</span><strong id="liveForecast"></strong></div><div><span id="liveStoryTitle"></span><strong id="liveStoryTime"></strong></div></div><p class="subtle">Inicie o cronômetro quando o programa entrar no ar. Abrir o TP não inicia a medição. Pausar suspende a contagem de tempo.</p>`;
 const pending=report.stories.filter(s=>s.warnings.length),visible=state.user.role==='reporter'?pending.filter(s=>edition.payload.stories.find(item=>item.id===s.id)?.owner===state.user.id):pending;
 $('workflowWarnings').innerHTML=`<details class="workflowWarnings" ${visible.length?'':'hidden'}><summary>${visible.length} pauta(s) com pendências — conferir antes do programa</summary>${visible.map(info=>{const story=edition.payload.stories.find(s=>s.id===info.id);return `<p><button class="storyTitle" data-warning-story="${esc(info.id)}">${esc(story.title)}</button> · ${info.warnings.map(esc).join(' · ')}</p>`;}).join('')}</details>`;
 const rows=new Map([...$('rundown').querySelectorAll('tr[data-id]')].map(row=>[row.dataset.id,row]));
 for(const [index,block] of edition.payload.blocks.entries()){
  const memberStories=edition.payload.stories.filter(s=>s.block_id===block.id),heading=document.createElement('tr');heading.className='blockHeading';
  heading.innerHTML=`<td colspan="9"><div class="blockTitle"><strong>${esc(block.name)}</strong><span>Previsto ${workflowClock(report.blocks.find(b=>b.id===block.id).planned)} · Realizado <span data-block-clock="${esc(block.id)}"></span></span>${canArrangeBlocks()?`<div class="actions"><button class="tiny" data-block-operation="rename" data-block-id="${esc(block.id)}">Renomear</button><button class="tiny" data-block-operation="up" data-block-id="${esc(block.id)}" ${index===0?'disabled':''} aria-label="Subir ${esc(block.name)}">↑</button><button class="tiny" data-block-operation="down" data-block-id="${esc(block.id)}" ${index===edition.payload.blocks.length-1?'disabled':''} aria-label="Descer ${esc(block.name)}">↓</button><button class="tiny" data-block-operation="remove" data-block-id="${esc(block.id)}">Remover bloco</button></div>`:''}</div></td>`;
  $('rundown').append(heading);
  for(const story of memberStories){
   const row=rows.get(story.id);if(!row)continue;
   if(canArrangeBlocks()){
    const select=document.createElement('select');select.className='blockSelect';select.dataset.storyBlock=story.id;select.setAttribute('aria-label','Bloco de '+story.title);
    select.innerHTML=edition.payload.blocks.map(b=>`<option value="${esc(b.id)}" ${b.id===block.id?'selected':''}>${esc(b.name)}</option>`).join('');row.children[2].append(select);
   }
   const info=storyWorkflow(edition,story.id),meta=document.createElement('small');meta.className='workflowRowMeta';
   meta.innerHTML=`${esc(editingLabels[story.editing_state]||editingLabels.aguardando)}${story.editing_by?' · '+esc(story.editing_by):''}${info?.warnings.length?` · <span class="warning">${info.warnings.map(esc).join(' · ')}</span>`:''}`;row.children[2].append(meta);$('rundown').append(row);
  }
 }
 refreshLiveClocks();
}

function refreshLiveClocks(){
 const report=edition?.workflow;if(!report||!$('liveElapsed')||state?.user.role==='dtv')return;
 const live=report.live;
 // Anchor interpolation to the receipt of this server snapshot, not the PC clock.
 if(report!==refreshLiveClocks.report){refreshLiveClocks.report=report;refreshLiveClocks.received=performance.now();}
 const delta=live.state==='running'?Math.max(0,(performance.now()-refreshLiveClocks.received)/1000):0,elapsed=live.elapsed+delta;
 const remaining=live.state==='running'&&live.active_story_id?live.remaining-Math.min(delta,Math.max(0,live.active_planned-live.active_actual)):live.remaining;
 const forecast=elapsed+remaining-live.target;
 $('liveElapsed').textContent=workflowClock(elapsed);
 $('liveRemaining').textContent=(live.target<elapsed?'-':'')+workflowClock(Math.abs(live.target-elapsed));
 $('liveForecast').textContent=forecast>0?`${workflowClock(forecast)} acima do previsto`:forecast<0?`${workflowClock(-forecast)} abaixo do previsto`:'Dentro do previsto';
 $('liveForecast').className=forecast>0?'warning':'';
 $('liveStoryTitle').textContent=live.active_title?'PAUTA: '+live.active_title:'SEM PAUTA NO AR';
 $('liveStoryTime').textContent=live.active_title?`${workflowClock(live.active_actual+delta)} / ${workflowClock(live.active_planned)}`:'—';
 const activeBlock=edition.payload.stories.find(s=>s.id===live.active_story_id)?.block_id;
 for(const node of $('rundown').querySelectorAll('[data-block-clock]')){const block=report.blocks.find(b=>b.id===node.dataset.blockClock);node.textContent=workflowClock(block.actual+(activeBlock===block.id?delta:0));}
}
setInterval(refreshLiveClocks,500);

$('workflowPanel').onclick=async event=>{
 const operation=event.target.closest('[data-live-operation]')?.dataset.liveOperation;
 if(operation){if(['finish','reset'].includes(operation)&&!confirm(operation==='reset'?'Apagar somente os tempos medidos desta edição?':'Encerrar a medição de tempo deste programa?'))return;try{await change('live_control',{operation});}catch(error){toast(error.message);}return;}
 if(event.target.closest('#addBlock'))smallForm('Adicionar bloco','<label>Nome do bloco<input name="name" required maxlength="100" placeholder="Bloco 2 / Intervalo"></label>',async form=>change('block',{operation:'add',name:form.get('name')}));
};
$('workflowWarnings').onclick=event=>{const id=event.target.closest('[data-warning-story]')?.dataset.warningStory;if(id)openStory(id);};
$('rundown').addEventListener('change',async event=>{const select=event.target.closest('[data-story-block]');if(select)try{await change('block',{operation:'move_story',story_id:select.dataset.storyBlock,block_id:select.value});}catch(error){toast(error.message);renderEdition();}});
$('rundown').addEventListener('click',async event=>{
 const button=event.target.closest('[data-block-operation]');if(!button)return;
 const id=button.dataset.blockId,operation=button.dataset.blockOperation,blocks=edition.payload.blocks;
 if(operation==='rename'){const block=blocks.find(b=>b.id===id);smallForm('Renomear bloco',`<label>Nome<input name="name" required maxlength="100" value="${esc(block.name)}"></label>`,async form=>change('block',{operation:'rename',block_id:id,name:form.get('name')}));return;}
 try{
  if(operation==='remove'){if(confirm('Remover este bloco vazio?'))await change('block',{operation:'remove',block_id:id});}
  else{const order=blocks.map(b=>b.id),i=order.indexOf(id),j=i+(operation==='up'?-1:1);if(j<0||j>=order.length)return;[order[i],order[j]]=[order[j],order[i]];await change('block',{operation:'reorder',order});}
 }catch(error){toast(error.message);}
});

function renderDeliveryWorkflow(story){
 $('deliveryWorkflow').innerHTML=`<h2>Acompanhamento da edição</h2><label>Etapa do vídeo<select id="editingStage">${Object.entries(editingLabels).map(([value,label])=>`<option value="${value}" ${story.editing_state===value?'selected':''}>${label}</option>`).join('')}</select></label><button type="button" id="saveEditingStage">Salvar etapa</button>${storyChanged(story)?`<div class="editingChange" role="alert"><strong>A pauta foi alterada após o início da edição.</strong><p>Alterada por ${esc(story.content_updated_by||'outro usuário')}. Confira o roteiro e a pasta acima antes de concluir o vídeo.</p><button type="button" id="ackEditingChange">Conferi a alteração do roteiro/material</button></div>`:''}`;
}
function updateDeliveryWorkflow(latest){
 if(!deliveryContext||latest.id!==deliveryContext.id)return;
 const story=latest.payload.stories.find(s=>s.id===deliveryContext.story.id);
 if(!story){$('deliveryError').textContent='Esta pauta foi removida. Feche esta tela e recarregue o quadro.';return;}
 const previous=deliveryContext.story;
 deliveryContext.revision=latest.revision;deliveryContext.story=story;
 if(previous.content_revision!==story.content_revision){$('deliveryScript').value=story.script||'';$('deliveryFolder').value=story.material_folder||'';$('copyDeliveryFolder').disabled=!story.material_folder;}
 if(previous.editing_state!==story.editing_state||previous.content_revision!==story.content_revision||previous.editor_seen_revision!==story.editor_seen_revision)renderDeliveryWorkflow(story);
 renderDeliverySent();
}
$('deliveryWorkflow').onclick=async event=>{
 const save=event.target.closest('#saveEditingStage'),ack=event.target.closest('#ackEditingChange');if(!save&&!ack)return;
 const context=deliveryContext,token=deliveryToken,selected=$('editingStage').value,seenRevision=deliveryContext.story.content_revision;
 try{
  const latest=await api('edition?id='+context.id);if(token!==deliveryToken)return;
  const fetchedStory=latest.payload.stories.find(s=>s.id===context.story.id);
  updateDeliveryWorkflow(latest);
  if(ack){
   // Acknowledgement refers to the revision the editor actually read, not a newer unseen script.
   if(!fetchedStory||fetchedStory.content_revision!==seenRevision)throw Error('O roteiro mudou novamente. Leia a versão atual.');
  }
  await api('edition',{id:context.id,revision:latest.revision,story_id:context.story.id,action:ack?'editing_ack':'editing_state',state:selected});
  if(token!==deliveryToken)return;updateDeliveryWorkflow(await api('edition?id='+context.id));$('deliveryStatus').textContent=ack?'Alteração conferida.':'Etapa da edição salva.';await refreshBoard();
 }catch(error){if(token===deliveryToken)$('deliveryError').textContent=error.message;}
};
