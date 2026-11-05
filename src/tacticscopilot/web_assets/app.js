'use strict';
const $=id=>document.getElementById(id);
const L=window.FootballLanguage;
const state={token:'',busy:false,loading:false,ready:false,shotSceneEnabled:false,matches:[],sequenceMatchIds:new Set(),sequenceCatalogVerified:false,candidates:new Map(),generation:0,lastCase:null,lastResult:null,moment:0,presentation:[],imageJob:null,playTimer:null,spatialTimer:null,modalTimer:null,modalMode:null,modalJob:null,modalMoment:0,modalActiveLayer:'main',modalImageRequest:0,snapshotImageRequest:0,clocks:{},incidents:[],candidateShot3D:{},incidentId:null};
const names={verified_facts_ready:'Verified numbers are ready · AI is still working',find_match:'Confirming match',find_transition_events:'Loading the selected passage of play',get_360_frame:'Checking a camera snapshot',compute_tactical_metrics:'Computing verified measurements',validate_evidence:'Validating evidence',search_tactical_literature:'Retrieving research context',render_tactical_storyboard:'Rendering the three snapshots',route_question:'Understanding your question',draft_explanation:'Writing the local AI explanation',prepare_readable_snapshots:'Preparing the snapshot viewer',load_local_model:'Loading local AI · first use can take a few minutes'};
function element(tag,text,className){const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(className)e.className=className;return e;}
function notify(message,error=false){$('activity').hidden=false;$('status').textContent=message;$('status').className=error?'error':'';$('activity').classList.toggle('failed',error);}
function setEvidenceLoader(id,visible,message){const loader=$(id);if(!loader)return;if(message){const label=loader.querySelector('[data-loader-message]');if(label)label.textContent=message;}loader.hidden=!visible;}
function ready(){const selected=state.candidates.get($('candidates').value);const complete=Boolean(selected?.all_selected_frames_available);$('matches').disabled=state.busy||!state.ready;$('candidates').disabled=state.busy||state.loading||!state.candidates.size;$('analyze').disabled=state.busy||!complete||!$('question').value.trim();$('preview').disabled=state.busy||!complete;$('condition').disabled=state.busy;$('sample-case').disabled=state.busy||state.loading||!state.ready;$('search').disabled=state.busy;$('search-button').disabled=state.busy;$('ready-hint').textContent=state.busy?'Working locally. Progress is shown alongside.':!selected?'Choose a match and a passage of play to begin.':!complete?'This sequence is missing a required snapshot. Select another sequence.':!$('question').value.trim()?'Enter a question or choose a suggestion.':'Ready. Analyze for an answer or preview the snapshots first.';}
async function request(path,body,retry=true){const response=await fetch(path,{method:body===undefined?'GET':'POST',credentials:'same-origin',headers:body===undefined?{}:{'Content-Type':'application/json','X-TacticsCopilot-Token':state.token},body:body===undefined?undefined:JSON.stringify(body)});let data;try{data=await response.json();}catch{throw new Error('The local server returned an unreadable response.');}if(response.status===403&&body!==undefined&&retry){const current=await request('/api/status');state.token=current.csrf;return request(path,body,false);}if(!response.ok)throw new Error(data.error==='ONE_LOCAL_JOB_AT_A_TIME'?'Another local analysis is running. Wait for it to finish, then retry.':data.error==='RESEARCH_MODEL_NOT_ENABLED'?'The local AI is not enabled. Use Verified facts or restart with the documented model setup.':data.error==='LOCAL_SOURCE_UNAVAILABLE'?'The official source could not be reached. Try again when connected.':data.error==='UNKNOWN_JOB'?'This result expired after the server restarted. Run the analysis again.':'The local request could not complete. Please retry.');return data;}
function normal(text){return text.toLowerCase().replace(/\b(?:usa|u\.s\.a\.?|us)\b/g,'united states').replace(/\b(?:vs|versus|v)\b/g,' ').replace(/[^a-z0-9]+/g,' ').trim();}
function filterMatches(){
 const previous=$('matches').value;
 const catalogue=state.sequenceCatalogVerified?state.matches.filter(m=>state.sequenceMatchIds.has(m.match_id)):state.matches;
 const terms=normal($('search').value).split(' ').filter(Boolean);
 const rows=catalogue.filter(m=>terms.every(t=>(terms.length===1&&terms[0]==='final'?m.stage.name==='Final':normal(m.home_team.name+' '+m.away_team.name+' '+m.stage.name+' '+(m.competition?.competition_name||'')+' '+(m.season?.season_name||'')).includes(t))));
 $('matches').replaceChildren(element('option',rows.length?'Choose a match…':'No matches meet this view'));$('matches').firstChild.value='';
 for(const m of rows){const competition=m.competition?.competition_name||'Competition';const season=m.season?.season_name||'Season';const o=element('option',`${competition} · ${season} — ${m.home_team.name} – ${m.away_team.name} · ${m.stage.name}`);o.value=m.match_id;$('matches').append(o);}
 if(rows.some(m=>String(m.match_id)===previous))$('matches').value=previous;else if(previous)resetSelection();
 $('match-count').textContent=state.sequenceCatalogVerified?`${rows.length} of ${catalogue.length} audited matches. Every listed match has at least one complete three-snapshot sequence and at least one recorded goal, card or penalty.`:`${rows.length} source matches. Every passage is checked for three real snapshots; match moments are available where recorded.`;
 ready();
}
function resetResult(){stopSlideshow();stopSpatialPlayback();closeSnapshotModal();setEvidenceLoader('snapshot-loader',false);setEvidenceLoader('shot3d-loader',false);state.moment=0;state.presentation=[];state.imageJob=null;window.TacticsVisualizations?.clearSelection();window.TacticsVisualizations?.setLasso(false);window.TacticsVisualizations?.resetAngle();$('snapshot-image').removeAttribute('src');$('moment-facts').replaceChildren();state.lastCase=null;state.lastResult=null;$('empty-state').hidden=false;$('result').hidden=true;$('image-section').hidden=true;$('sequence-chart').hidden=true;$('storyboard').removeAttribute('src');$('draft-section').hidden=true;$('draft-source-links').replaceChildren();$('verified-answer').hidden=true;$('verified-answer-text').textContent='';$('verified-answer-links').replaceChildren();$('metrics').replaceChildren();$('metric-note').hidden=true;$('answer-note').hidden=true;$('result-badge').textContent='READY WHEN YOU ARE';for(const id of ['trace','literature','limits'])$(id).replaceChildren(element('p',id==='trace'?'Actual operations will appear as the analysis runs.':'No sequence analyzed yet.','placeholder'));}
function resetSelection(){state.generation++;state.loading=false;state.candidates.clear();state.clocks={};state.incidents=[];state.candidateShot3D={};renderIncidents();$('incident-detail').hidden=true;$('candidates').replaceChildren(element('option','Choose a match first'));$('candidates').firstChild.value='';$('selection-meta').textContent='Three saved moments: Start, Middle and End.';resetResult();ready();}
function timed(ref){return {...ref,clock:state.clocks[ref.event_uuid]||ref.clock};}
function panelTime(ref){return L.timeLabel(timed(ref));}
function clockTime(timestamp){return timestamp?.replace(/^00:/,'').replace(/\.\d+$/,'')||'time unavailable';}
async function loadCandidates(){
 resetSelection();const match=$('matches').value;if(!match)return;const generation=state.generation;state.loading=true;ready();$('selection-meta').textContent='Checking this match for real sequences and complete snapshots…';
 try{
  let offset=0;const rows=[];
  for(let page=0;page<50;page++){const data=await request('/api/discover',{match_id:Number(match),query:'',offset});if(generation!==state.generation)return;if(!data.ok)throw new Error('Could not retrieve candidate sequences.');rows.push(...data.result.candidates);offset=data.result.next_offset;if(offset===null)break;}
  if(generation!==state.generation)return;await loadIncidents(Number(match),generation);if(generation!==state.generation)return;
  const complete=rows.filter(c=>c.all_selected_frames_available===true),omitted=rows.length-complete.length;
  $('candidates').replaceChildren(element('option',complete.length?'Choose a complete sequence…':'No complete sequence in this match'));$('candidates').firstChild.value='';
  for(const [index,c] of complete.entries()){state.candidates.set(c.candidate_id,c);const o=element('option',L.sequence({...c,panels:Object.fromEntries(Object.entries(c.panels).map(([k,v])=>[k,timed(v)]))},index));o.value=c.candidate_id;$('candidates').append(o);}
  if(complete.length)$('selection-meta').textContent=`${complete.length} sequence${complete.length===1?'':'s'} have all three real snapshots.${omitted?` ${omitted} incomplete sequence${omitted===1?' was':'s were'} hidden; no replacement frames are used.`:''}`;
  else if(rows.length)$('selection-meta').textContent=`${rows.length} sequence${rows.length===1?'':'s'} matched the discovery rules, but each is missing at least one saved snapshot. No replacement image is used.`;
  else $('selection-meta').textContent='The current approved method found no defensive-transition sequence in this match. You can still browse its goals, cards and penalties under Match moments.';
 }catch(e){if(generation===state.generation){$('selection-meta').textContent='Could not load sequences. Choose the match again to retry.';notify(e.message,true);}}
 finally{if(generation===state.generation){state.loading=false;ready();}}
}
function selectCandidate(){resetResult();const c=state.candidates.get($('candidates').value);const duration=c?L.duration(c):null;$('selection-meta').textContent=c?(c.all_selected_frames_available?`Three real snapshots${duration===null?'':` spanning about ${Math.round(duration)} seconds`}. Preview to see the Start, Middle and End.`:'An image was not captured for one of these moments. Choose another sequence.'):'Choose a sequence to continue.';ready();}
function caseHeading(){const m=state.matches.find(m=>String(m.match_id)===$('matches').value);const c=state.candidates.get($('candidates').value);$('case-heading').replaceChildren(element('h3',m?`${m.home_team.name} – ${m.away_team.name}`:'Selected sequence','case-title'),element('p',c?`${m.stage.name} · ${panelTime(c.panels.T0)} to ${panelTime(c.panels.T2)}`:'','case-subtitle'));}
function formatValue(c){return c?.availability==='AVAILABLE'?new Intl.NumberFormat('en',{maximumFractionDigits:2}).format(c.value):'Unavailable';}
function showSupplemental(data,panel){
 const box=$('supplemental'),content=$('supplemental-content');content.replaceChildren();
 const rows=data.supplemental_geometry||[];box.hidden=!data.supplemental_geometry_status||data.supplemental_geometry_status==='NOT_COMPUTED';
 if(box.hidden)return;
 if(data.supplemental_geometry_status!=='AVAILABLE'){
  content.append(element('p','These extra measurements could not be verified from the selected source records. The three standard measurements above are unchanged.','micro'));return;
 }
 const row=rows.find(x=>x.source?.event_uuid===panel?.source?.event_uuid);
 if(!row){content.append(element('p','No extra measurement is available for this moment.'));return;}
 if(row.source_issue_codes?.length)content.append(element('p','This snapshot has a source-quality review flag. Read the measurements with caution.','micro'));
 if(row.status!=='AVAILABLE')content.append(element('p','Not enough reliable visible evidence for these extra measurements.'));
 const labels={observed_defending_y_span:'Side-to-side spread of defenders shown',observed_defending_x_span:'Lengthwise spread along the raw x-axis'};
 for(const m of row.measurements||[]){const value=m.status==='AVAILABLE'?`${formatNumber(m.value)} pitch-map units`:'Unavailable';content.append(element('p',`${labels[m.key]||m.key}: ${value}.`));}
 const pass=row.recorded_pass_segment||{};
 if(pass.status==='AVAILABLE'){
  const n=pass.interior_observed_defenders_within_2_units;
  content.append(element('p',`For this recorded pass only: ${n} visible defenders were within 2 pitch-map units of its path.`));
  if(pass.nearest_interior_observed_defender_distance!==null&&pass.nearest_interior_observed_defender_distance!==undefined)
   content.append(element('p',`Nearest visible defender to the inside of that pass path: ${formatNumber(pass.nearest_interior_observed_defender_distance)} pitch-map units.`));
 }else content.append(element('p','Pass-path measurement unavailable for this moment.'));
}
function formatNumber(value){return typeof value==='number'&&Number.isFinite(value)?new Intl.NumberFormat('en',{maximumFractionDigits:2}).format(value):'Unavailable';}
function renderAnswerLinks(containerId,references){
 const container=$(containerId);container.replaceChildren();
 if(state.presentation.length!==3||!state.imageJob||!Array.isArray(references))return;
 const ordered=state.presentation.map((panel,index)=>({panel,index}));
 for(const item of ordered){
  if(references.length&&!references.some(ref=>ref.event_uuid===item.panel.source?.event_uuid))continue;
  const button=element('button',`Open ${['Start','Middle','End'][item.index]} snapshot`,'answer-source-link');button.type='button';
  button.setAttribute('aria-label',`Open the genuine ${['Start','Middle','End'][item.index]} snapshot for event ${item.panel.source?.index??''}`);
  button.addEventListener('click',()=>{openSequencePlayback();showModalMoment(item.index,false);});container.append(button);
 }
}
function aiFailure(stage){const labels={route_question:'choosing a focus for your question',source_validation:'checking the selected source',local_evidence_tools:'checking evidence for the answer',draft_explanation:'finishing its explanation'};return `Your verified match facts are ready, but the local AI could not finish ${labels[stage]||'this request'} this time. No answer was invented. The measurements are still below; try a shorter question or choose “Verified facts only.”`;}
function showResult(data,job,pending=false){
 state.lastResult=data;state.lastCase=data.candidate_id;$('empty-state').hidden=true;$('result').hidden=false;caseHeading();
 $('case-heading').append(element('p','Your question: '+data.question,'micro'));
 $('result-badge').textContent=pending?'FACTS READY · AI WORKING':data.status==='AVAILABLE_WITH_LIMITATIONS'?'READY TO EXPLORE':data.numeric_claims?.length?'FACTS READY · AI UNAVAILABLE':'INCOMPLETE';
 const claims=data.numeric_claims||[];
 const direct=data.verified_direct_answer;$('verified-answer').hidden=!(direct&&direct.status!=='UNAVAILABLE');$('verified-answer-text').textContent=direct?.text||'';$('verified-answer-title').textContent=direct?.status==='NOT_SUPPORTED'?'What the data cannot tell us':'What the match records show';$('verified-answer-badge').textContent=direct?.status==='NOT_SUPPORTED'?'LIMIT OF THE DATA':direct?.status==='PARTIAL'?'PARTIAL SOURCE':'SOURCE-BASED';$('verified-answer-warning').hidden=!(direct?.source_warnings?.length);$('verified-answer-warning').textContent=direct?.source_warnings?.length?'Source flags still need review: '+direct.source_warnings.map(w=>`${L.panel(w.panel)} · ${(w.codes||[]).join(', ')}`).join('; '):'';$('verified-answer-note').textContent=direct?.status==='NOT_SUPPORTED'?'No objective score or source fact answers this question. The AI must not invent one.':'This short answer uses saved event records or measured camera-visible facts. It is separate from the AI explanation below.';$('draft-section').hidden=!data.draft;if(data.draft)$('draft').textContent=L.plainDraft(data.draft.draft);$('draft-mode-badge').textContent=data.draft_fallback?'MATCH-FACTS DRAFT':'DRAFT · CHECK AGAINST EVIDENCE';$('draft-mode-badge').classList.toggle('text-only',Boolean(data.draft_fallback));$('route-note').textContent=data.draft_fallback?'Verified match facts and measurements · text-based.':data.route?(data.route.selection?.startsWith('HOST_')?'A built-in evidence rule chose this response; no model judgment is involved.':'AI selected: '+L.intent(data.route.intent)+'. Check that this focus matches your question.') :'';
 $('metric-note').hidden=!claims.length;
 showSupplemental(data,data.panels?.[state.moment||0]);
 if(data.presentation?.length)configureSnapshots(data.presentation,job);else if(state.displayCase!==data.candidate_id||!state.presentation.length)configureSnapshots([],job);showMoment(0);
 renderAnswerLinks('verified-answer-links',direct?.source_references||[]);renderAnswerLinks('draft-source-links',(data.draft&&data.panels||[]).map(p=>p.source));
 $('answer-note').hidden=Boolean(data.draft_fallback);if(!data.draft_fallback){$('answer-note').hidden=false;$('answer-note').textContent=pending?'Verified numbers are ready. The local AI is still working; its explanation will appear here when complete.':data.unsupported_certainty_veto?'The data cannot support that level of certainty. You can still explore the recorded facts below.':data.error?(direct&&direct.status!=='UNAVAILABLE'?'The local AI explanation did not finish. The verified answer above is still available.':aiFailure(data.error_stage)):data.condition==='A'?'This mode shows recorded facts without AI. Select an AI mode for a written explanation.':'These views show part of the pitch. Players outside the camera view may still be present.';}
 showTrace(data.trace||[]);showSources(data);if(!pending)notify(data.error?'Your facts are ready, but the AI explanation did not complete.':'Ready. Explore the moments, read the answer and check the supporting facts.',Boolean(data.error));
}
const metricKeys=['observed_defending_outfield_count','nearest_observed_defender_distance','observed_defending_cohort_hull_area'];
function animateCount(node,value){
 const target=Number(value);if(!node||!Number.isFinite(target)||target<0)return;
 const startValue=Number(node.dataset.value||0),reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
 node.dataset.value=String(target);
 if(reduce||startValue===target){node.textContent=new Intl.NumberFormat('en').format(target);return;}
 const started=performance.now(),duration=680;
 function tick(now){const ratio=Math.min(1,(now-started)/duration),eased=1-Math.pow(1-ratio,3);node.textContent=new Intl.NumberFormat('en').format(Math.round(startValue+(target-startValue)*eased));if(ratio<1)requestAnimationFrame(tick);}
 requestAnimationFrame(tick);
}
function renderSequenceChart(){
 const chart=$('sequence-chart'),panels=state.lastResult?.panels||[];
 if(panels.length!==3){chart.hidden=true;return;}
 chart.hidden=false;
 if(window.TacticsVisualizations)window.TacticsVisualizations.render(state.lastResult,state.presentation,state.moment);
}
function configureSnapshots(panels,job){stopSlideshow();state.presentation=panels;state.imageJob=job;state.displayCase=panels.length?$('candidates').value:null;$('image-section').hidden=panels.length!==3;}
function showMoment(index,playing=false){
 if(!playing){stopSlideshow();stopSpatialPlayback();}state.moment=Math.max(0,Math.min(2,index));
 document.querySelectorAll('[data-moment]').forEach(button=>{const chosen=Number(button.dataset.moment)===state.moment;button.classList.toggle('selected',chosen);button.setAttribute('aria-pressed',String(chosen));});
 const meta=state.presentation[state.moment],p=state.lastResult?.panels?.[state.moment]||meta;
 const shotRef=meta?.source?.event_uuid,shotStatus=state.shotSceneEnabled&&shotRef?state.candidateShot3D[shotRef]:null;
 $('sequence-shot-3d').hidden=!shotStatus?.available;
 $('sequence-shot-3d-note').hidden=!(p?.action==='Shot'&&shotStatus&&!shotStatus.available);
 if(!$('sequence-shot-3d-note').hidden)$('sequence-shot-3d-note').textContent='A 3D view is unavailable for this shot because a verified endpoint or camera snapshot is missing.';
 if(shotStatus?.available)$('sequence-shot-3d').onclick=()=>openShot3D(Number($('matches').value),shotRef);
 const label=L.panel(p?.panel||meta?.label||['T0','T1','T2'][state.moment]);
 $('moment-time').textContent=p?.source?panelTime(p.source):'';
 $('moment-facts').replaceChildren();
 if(p){$('moment-facts').append(element('strong',L.action(p.action)),element('p',p.pressure?L.pressure(p.pressure):'Analyze this sequence for its pressure information.'));}
 const labels=['Defenders shown','Closest visible defender','Visible group’s area'];
 const units=['opposing outfield players','pitch-map units','squared pitch-map units'];
 const help=['Opposing outfield players inside the camera view. Goalkeepers are not counted.','Distance from the player making the action to the nearest opposing outfield player shown. This is not metres.','Area enclosed by the outermost visible opposing outfield players. This is not the whole team.'];
 $('metrics').hidden=!state.lastResult?.numeric_claims?.length;
 $('metrics').replaceChildren();
 metricKeys.forEach((key,i)=>{const claim=state.lastResult?.numeric_claims?.find(c=>c.metric_key===key&&c.source.event_uuid===p?.source?.event_uuid);const tile=element('div',undefined,'metric');tile.append(element('small',labels[i]),element('strong',formatValue(claim)),element('small',units[i]),element('p',help[i],'metric-help'));if(claim)tile.title=`Exact: ${claim.value} ${claim.unit}`;$('metrics').append(tile);});
 showSupplemental(state.lastResult||{},p);
 if(meta){const image=$('snapshot-image'),requestId=++state.snapshotImageRequest,src='/api/images/'+state.imageJob+'/'+state.moment;setEvidenceLoader('snapshot-loader',true,'Loading the '+label.toLowerCase()+' snapshot…');image.classList.remove('snapshot-enter');image.onload=()=>{if(requestId!==state.snapshotImageRequest)return;setEvidenceLoader('snapshot-loader',false);image.classList.add('snapshot-enter');};image.onerror=()=>{if(requestId!==state.snapshotImageRequest)return;setEvidenceLoader('snapshot-loader',false);$('snapshot-caption').textContent='This saved snapshot could not be loaded. No replacement image was used.';};image.src=src;image.alt=label+' snapshot · '+panelTime(meta.source);$('snapshot-caption').textContent=label+' · '+L.eventClock(timed(meta.source))+(meta.excluded_rows?' · Some recorded positions were left out because they are not reliably visible.':' · Only players inside the camera boundary are shown.');$('full-storyboard').href=image.src;if(image.complete&&image.naturalWidth)image.onload();}else setEvidenceLoader('snapshot-loader',false);
 $('image-section').classList.remove('phase-0','phase-1','phase-2');$('image-section').classList.add('phase-'+state.moment);
 $('previous-snapshot').disabled=state.moment===0;$('next-snapshot').disabled=state.moment===2;
 if(!state.modalTimer){$('play-snapshots').textContent='Play';$('play-snapshots').setAttribute('aria-pressed','false');}
 renderSequenceChart();
}
function stopSlideshow(){if(state.playTimer){clearInterval(state.playTimer);state.playTimer=null;}$('image-section').classList.remove('playing');}
function stopSpatialPlayback(){if(state.spatialTimer){clearInterval(state.spatialTimer);state.spatialTimer=null;}const button=$('spatial-play');if(button){button.textContent='Play';button.setAttribute('aria-pressed','false');}}
function toggleSpatialPlayback(){
 if(state.spatialTimer){stopSpatialPlayback();return;}
 if(state.moment===2)showMoment(0,false);
 $('spatial-play').textContent='Pause';$('spatial-play').setAttribute('aria-pressed','true');
 state.spatialTimer=setInterval(()=>{if(state.moment<2)showMoment(state.moment+1,true);else stopSpatialPlayback();},Number($('playback-speed').value));
}
function modalSource(index){return '/api/images/'+state.modalJob+'/'+index;}
function updateModalTabs(index){document.querySelectorAll('[data-modal-moment]').forEach(b=>{const selected=Number(b.dataset.modalMoment)===index;b.classList.toggle('selected',selected);b.setAttribute('aria-pressed',String(selected));});$('modal-previous').disabled=index===0;$('modal-next').disabled=index===2;}
function showModalMoment(index,animate=true){
 if(state.modalMode!=='sequence'||state.presentation.length!==3)return;
 state.modalMoment=Math.max(0,Math.min(2,index));showMoment(state.modalMoment);updateModalTabs(state.modalMoment);
 const meta=state.presentation[state.modalMoment],src=modalSource(state.modalMoment),img=$('modal-image'),next=$('modal-image-next');
 $('modal-title').textContent=`${L.panel(meta.label)} · ${L.action(meta.action)}`;
 $('modal-subtitle').textContent=L.timeLabel(meta.source);
 $('modal-caption').textContent=`Only players recorded inside this camera view are shown. ${meta.excluded_rows?'Some source rows were excluded from the drawing.':'This frame has no recorded exclusions.'}`;
 img.alt=`${L.panel(meta.label)} authentic camera-observed snapshot`;
 const requestId=++state.modalImageRequest,active=state.modalActiveLayer==='main'?img:next,incoming=active===img?next:img;
 setEvidenceLoader('modal-loader',true,`Loading the ${L.panel(meta.label).toLowerCase()} snapshot…`);
 const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches,hasActive=Boolean(active.getAttribute('src'));
 incoming.classList.remove('is-active','modal-fade-in','modal-fade-out');incoming.onload=()=>{
  if(requestId!==state.modalImageRequest)return;
  setEvidenceLoader('modal-loader',false);
  if(animate&&!reduced&&hasActive){requestAnimationFrame(()=>{if(requestId!==state.modalImageRequest)return;incoming.classList.add('is-active');active.classList.remove('is-active');});}
  else{active.classList.remove('is-active');incoming.classList.add('is-active');}
  state.modalActiveLayer=incoming===img?'main':'next';
 };
 incoming.onerror=()=>{if(requestId===state.modalImageRequest){setEvidenceLoader('modal-loader',false);$('modal-evidence-note').textContent='This saved view could not be loaded. No replacement image was used.';}};
 incoming.src=src;
 if(incoming.complete&&incoming.naturalWidth)incoming.onload();
}
function openSequencePlayback(){if(state.presentation.length!==3||!state.imageJob)return;stopModalPlayback();state.modalMode='sequence';state.modalJob=state.imageJob;$('modal-kicker').textContent='THREE GENUINE EVENT SNAPSHOTS';$('modal-sequence-controls').hidden=false;$('modal-evidence-note').textContent='The saved views crossfade for easier comparison. No player positions are drawn between captures.';if(!$('snapshot-modal').open)$('snapshot-modal').showModal();showModalMoment(state.moment,false);}
function stopModalPlayback(){if(state.modalTimer){clearInterval(state.modalTimer);state.modalTimer=null;}$('modal-play').textContent='Play';$('modal-play').setAttribute('aria-pressed','false');$('play-snapshots').textContent='Play';$('play-snapshots').setAttribute('aria-pressed','false');}
function toggleModalPlayback(){if(state.modalTimer){stopModalPlayback();return;}if(state.modalMoment===2)showModalMoment(0,false);$('modal-play').textContent='Pause';$('modal-play').setAttribute('aria-pressed','true');$('play-snapshots').textContent='Pause';$('play-snapshots').setAttribute('aria-pressed','true');state.modalTimer=setInterval(()=>{if(state.modalMoment<2)showModalMoment(state.modalMoment+1,true);else stopModalPlayback();},Number($('playback-speed').value));}
async function openIncidentSnapshot(moment){
 if(state.busy){notify('Wait for the current analysis to finish before opening another source image.',true);return;}
 const requestId=++state.modalImageRequest;const dialog=$('snapshot-modal');stopModalPlayback();state.modalMode='incident';state.modalJob=null;state.modalActiveLayer='main';setEvidenceLoader('modal-loader',true,'Checking this event and preparing its camera snapshot…');$('modal-kicker').textContent='ONE AUTHENTIC EVENT-ASSOCIATED SNAPSHOT';$('modal-title').textContent=moment.title;$('modal-subtitle').textContent=(moment.player?.name?moment.player.name+' · ':'')+moment.team.name+' · '+L.incidentLabel(moment);$('modal-caption').textContent='Loading the exact event-associated view…';$('modal-sequence-controls').hidden=true;$('modal-evidence-note').textContent='One camera snapshot, not a replay. No missing frames or player movement are filled in.';$('modal-image-next').removeAttribute('src');$('modal-image-next').classList.remove('is-active');$('modal-image').classList.add('is-active');$('modal-image').removeAttribute('src');if(!dialog.open)dialog.showModal();
 try{const started=await request('/api/moment-preview',{match_id:Number($('matches').value),event_uuid:moment.event_uuid});let done=null;for(let i=0;i<120;i++){await new Promise(resolve=>setTimeout(resolve,500));if(requestId!==state.modalImageRequest)return;const record=await request('/api/jobs/'+started.job_id);if(record.status==='ERROR')throw new Error('This event snapshot could not be prepared from its source.');if(record.status==='DONE'){done=record;break;}}if(!done)throw new Error('The source snapshot is taking too long. Try again.');state.modalJob=started.job_id;if(!done.result?.image_available){setEvidenceLoader('modal-loader',false);$('modal-caption').textContent='There is no 360 snapshot attached to this event. No substitute was selected.';return;}const image=$('modal-image');image.onload=()=>{if(requestId!==state.modalImageRequest)return;setEvidenceLoader('modal-loader',false);image.classList.add('modal-fade-in');};image.onerror=()=>{if(requestId===state.modalImageRequest){setEvidenceLoader('modal-loader',false);$('modal-caption').textContent='This camera snapshot could not be loaded. No replacement was used.';}};image.src='/api/images/'+state.modalJob+'/incident';$('modal-caption').textContent=`${moment.player?.name||moment.team.name} · ${moment.detail}`;$('modal-evidence-note').textContent=done.result.limitations.join(' ');if(image.complete&&image.naturalWidth)image.onload();
 }catch(e){if(requestId!==state.modalImageRequest)return;setEvidenceLoader('modal-loader',false);$('modal-caption').textContent=e.message;}
}
function toggleSlideshow(){openSequencePlayback();if(!state.modalTimer)toggleModalPlayback();}
function closeSnapshotModal(){stopModalPlayback();state.modalImageRequest++;setEvidenceLoader('modal-loader',false);if($('snapshot-modal').open)$('snapshot-modal').close();state.modalMode=null;}
const shotScene={data:null,yaw:-.43,elevation:.58,zoom:1,drag:null,generation:0};
function closeShot3D(){shotScene.generation++;shotScene.data=null;setEvidenceLoader('shot3d-loader',false);if($('shot3d-modal').open)$('shot3d-modal').close();}
async function openShot3D(matchId,eventUuid){
 if(state.busy){notify('Wait for the current analysis to finish before opening another source view.',true);return;}
 closeSnapshotModal();const generation=++shotScene.generation;shotScene.data=null;shotScene.yaw=-.43;shotScene.elevation=.58;shotScene.zoom=1;
 $('shot3d-title').textContent='Recorded shot moment';$('shot3d-subtitle').textContent='';$('shot3d-status').textContent='Checking the selected match event and its exact 360 snapshot…';$('shot3d-warning').textContent='';setEvidenceLoader('shot3d-loader',true,'Verifying this shot and building its 3D view…');
 if(!$('shot3d-modal').open)$('shot3d-modal').showModal();drawShotScene();
 try{
  const started=await request('/api/shot-3d',{match_id:Number(matchId),event_uuid:eventUuid});let record=null;
  for(let i=0;i<240;i++){await new Promise(resolve=>setTimeout(resolve,250));if(generation!==shotScene.generation)return;record=await request('/api/jobs/'+started.job_id);if(record.status!=='RUNNING')break;}
  if(!record||record.status==='RUNNING')throw new Error('This local source check is taking too long.');
  if(record.status==='ERROR'||!record.result)throw new Error('The selected moment could not be checked. No replacement was used.');
  if(record.result.status!=='AVAILABLE'){shotScene.data=null;setEvidenceLoader('shot3d-loader',false);$('shot3d-status').textContent='3D view is not available for this exact moment.';$('shot3d-warning').textContent='Reason: '+String(record.result.reason||'SOURCE_OR_SCENE_UNAVAILABLE')+'. Choose another goal or shot with a verified 3D endpoint and its own camera snapshot.';drawShotScene();return;}
  shotScene.data=record.result;const s=record.result.source,shot=record.result.shot;
  $('shot3d-title').textContent=(shot.outcome==='Goal'?'Goal':shot.type==='Penalty'?'Penalty attempt':'Shot')+' · '+(s.team||'source team');
  $('shot3d-subtitle').textContent=`${s.event_index===undefined?'':`Event ${s.event_index} · `}${L.period?.(s.period)||('Period '+s.period)} · ${s.minute!==null&&s.minute!==undefined?`${s.minute}:${String(s.second||0).padStart(2,'0')} source match clock`:'source timestamp '+s.timestamp}`;
  const v=record.result.visibility,issues=v.source_issue_codes||[];
  $('shot3d-status').textContent=`${v.observed_player_count} players are visible in this event camera snapshot · ${v.observed_defending_outfield_count} opposing outfield players shown`;
  $('shot3d-warning').textContent=issues.length?`Partial source view: ${issues.join(', ')}. Excluded player dots are not drawn; this does not mean those players were absent from the match.`:'One event-associated camera snapshot. No player positions are tracked between moments.';
  drawShotScene();setEvidenceLoader('shot3d-loader',false);
 }catch(error){if(generation!==shotScene.generation)return;setEvidenceLoader('shot3d-loader',false);$('shot3d-status').textContent='Could not load this exact shot view.';$('shot3d-warning').textContent=error instanceof Error?error.message:'No replacement moment was used.';}
}
function drawShotScene(){
 const canvas=$('shot3d-canvas'),ctx=canvas.getContext('2d');if(!ctx)return;
 const box=canvas.getBoundingClientRect(),ratio=Math.min(window.devicePixelRatio||1,2);if(box.width&&canvas.width!==Math.round(box.width*ratio)){canvas.width=Math.round(box.width*ratio);canvas.height=Math.round(box.height*ratio);}
 const w=canvas.width,h=canvas.height;ctx.fillStyle='#0b1c24';ctx.fillRect(0,0,w,h);ctx.font=`${12*ratio}px system-ui`;ctx.fillStyle='#d3e0dc';
 if(!shotScene.data){ctx.fillText('A source-verified shot scene will appear here when available.',22*ratio,36*ratio);return;}
 const d=shotScene.data,c=d.coordinates,players=c.observed_players,endpoint=c.shot_end_location_3d,event=c.event_location;
 const yaw=shotScene.yaw,elev=shotScene.elevation,cz=Math.cos(yaw),sz=Math.sin(yaw),ce=Math.cos(elev),se=Math.sin(elev),zDisplay=5;
 const rotate=(x,y,z=0)=>{const dx=x-60,dy=y-40;return {x:dx*cz-dy*sz,y:dx*sz+dy*cz,z};};
 const baseCorners=[[0,0],[120,0],[120,80],[0,80]].map(p=>rotate(p[0],p[1]));
 const heights=[0,endpoint[2]*zDisplay];const projected=baseCorners.flatMap(p=>heights.map(z=>({x:p.x,y:p.y*ce-z*se})));
 const minX=Math.min(...projected.map(p=>p.x)),maxX=Math.max(...projected.map(p=>p.x)),minY=Math.min(...projected.map(p=>p.y)),maxY=Math.max(...projected.map(p=>p.y));
 const scale=Math.max(.1,Math.min(w*.82/(maxX-minX),h*.7/(maxY-minY)))*shotScene.zoom,cx=w/2,cy=h*.56;
 const screen=(x,y,z=0)=>{const p=rotate(x,y,z*zDisplay);return {x:cx+p.x*scale,y:cy+(p.y*ce-p.z*se)*scale,depth:p.y*se+p.z*ce};};
 const line=(a,b,color='#c9d8cc',width=1)=>{const A=screen(a[0],a[1],a[2]||0),B=screen(b[0],b[1],b[2]||0);ctx.beginPath();ctx.moveTo(A.x,A.y);ctx.lineTo(B.x,B.y);ctx.strokeStyle=color;ctx.lineWidth=width*ratio;ctx.stroke();};
 const poly=(points,fill,stroke,dash=[])=>{ctx.beginPath();points.forEach((p,i)=>{const q=screen(p[0],p[1]);i?ctx.lineTo(q.x,q.y):ctx.moveTo(q.x,q.y);});ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1.5*ratio;ctx.setLineDash(dash.map(x=>x*ratio));ctx.stroke();ctx.setLineDash([]);}};
 // The camera polygon is painted on the pitch plane; players are not animated.
 poly([[0,0],[120,0],[120,80],[0,80]],'#174634','#6a9c77',[]);
 poly(c.camera_polygon,'rgba(73,185,128,.17)','#67d09a',[6,5]);
 line([60,0],[60,80],'#a8c3ad',1);line([0,0],[120,0]);line([120,0],[120,80]);line([120,80],[0,80]);line([0,80],[0,0]);
 // Standard pitch markings, in the unchanged StatsBomb pitch-map frame.
 const circle=[];for(let i=0;i<=48;i++){const a=2*Math.PI*i/48;circle.push([60+10*Math.cos(a),40+10*Math.sin(a)]);}poly(circle,null,'#87a890');
 for(const side of [0,120]){const inner=side===0?16.5:103.5,edge=side===0?16.5:103.5;line([edge,18],[edge,62],'#87a890');line([side,18],[edge,18],'#87a890');line([edge,62],[side,62],'#87a890');const small=side===0?5.5:114.5;line([small,30],[small,50],'#87a890');line([side,30],[small,30],'#87a890');line([small,50],[side,50],'#87a890');}
 // Both goals are shown; no attack direction or coordinate rotation is assumed.
 line([0,36],[0,44],'#f0eee2',2);line([120,36],[120,44],'#f0eee2',2);
 const dots=[];for(const p of players){const q=screen(p.x,p.y,0);dots.push({...p,screen:q});}dots.sort((a,b)=>a.screen.depth-b.screen.depth);
 for(const p of dots){const r=(p.actor?8:5.5)*ratio,colour=p.goalkeeper?'#efefdc':p.teammate?'#55b7ec':'#ef805a';ctx.beginPath();if(p.goalkeeper){ctx.rect(p.screen.x-r,p.screen.y-r,2*r,2*r);}else ctx.arc(p.screen.x,p.screen.y,r,0,Math.PI*2);ctx.fillStyle=colour;ctx.fill();ctx.strokeStyle=p.actor?'#ffd04d':'#10251d';ctx.lineWidth=(p.actor?3:1.3)*ratio;ctx.stroke();}
 const start=screen(event[0],event[1]);ctx.beginPath();ctx.moveTo(start.x,start.y-9*ratio);ctx.lineTo(start.x+9*ratio,start.y);ctx.lineTo(start.x,start.y+9*ratio);ctx.lineTo(start.x-9*ratio,start.y);ctx.closePath();ctx.fillStyle='#ffcf4d';ctx.fill();ctx.strokeStyle='#fff2c2';ctx.lineWidth=ratio;ctx.stroke();
 const end=screen(endpoint[0],endpoint[1],endpoint[2]);ctx.beginPath();ctx.arc(end.x,end.y,9*ratio,0,Math.PI*2);ctx.fillStyle='#fff1ad';ctx.fill();ctx.strokeStyle='#58451a';ctx.lineWidth=2*ratio;ctx.stroke();
 ctx.fillStyle='#eef5ef';ctx.font=`600 ${13*ratio}px system-ui`;ctx.fillText('Shot event location',18*ratio,25*ratio);ctx.fillStyle='#ffcf4d';ctx.fillText(`x ${event[0]} · y ${event[1]}`,18*ratio,45*ratio);
 ctx.fillStyle='#fff1ad';ctx.fillText(`Recorded endpoint · x ${endpoint[0]} · y ${endpoint[1]} · z ${endpoint[2]}`,18*ratio,67*ratio);
 ctx.fillStyle='#c7d5ce';ctx.font=`${11*ratio}px system-ui`;ctx.fillText('Ground pitch: source x/y · Endpoint height display enlarged 5× for visibility (raw z unchanged)',18*ratio,h-17*ratio);
}
function showTrace(rows){$('trace').replaceChildren();if(!rows.length){$('trace').append(element('p','No completed operations yet.','placeholder'));return;}for(const t of rows){const row=element('div',undefined,'trace-row');const body=element('div');body.append(element('strong',names[t.action]||t.action),element('small',`Completed in ${t.seconds.toFixed(2)} seconds`));const technical=element('details');technical.append(element('summary','Technical details'),element('p',`${t.action} · ${t.selection} · ${t.transport}`));body.append(technical);row.append(element('span',t.step,'number'),body);$('trace').append(row);}}
function showSources(data){$('literature').replaceChildren(element('p',data.literature?.status==='MATCH'?'Retrieved local research context. Citation authenticity does not prove relevance.':data.literature?.status==='NOT_REQUESTED'?'Research retrieval is used in AI modes. Verified-facts mode does not request it.':'No authenticated matching context is available.','placeholder'));for(const c of data.literature?.citations||[]){const row=element('div',undefined,'citation');let title=element('strong',c.title);try{const url=new URL(c.canonical_url);if(url.protocol==='https:'){title=element('a',c.title);title.href=url.href;title.target='_blank';title.rel='noopener noreferrer';}}catch{}row.append(title,element('small',c.doi||''));$('literature').append(row);}const list=element('ul');for(const warning of [...(data.limitations||[]),...(data.source_warnings||[]),...(data.literature?.warnings||[])])list.append(element('li',warning));$('limits').replaceChildren(element('p',`Source revision: ${data.source_revision}`,'source-ref'),element('p',`Strict research screen: ${data.screening?.strict_status||'unavailable'}. Benchmark: not assessed. This does not change whether an available arithmetic value is verified.`,'micro'));for(const p of data.panels||[]){const d=element('details');d.append(element('summary',`${L.panel(p.panel)} · ${L.action(p.action)} · technical reference`),element('p',`${p.source.event_uuid} · ${p.source.timestamp}`,'source-ref'));d.append(element('p',L.pressure(p.pressure)));const exact=(data.numeric_claims||[]).filter(c=>c.source.event_uuid===p.source.event_uuid);d.append(element('pre',exact.map(c=>`${c.metric_key}: ${c.value} ${c.unit} (${c.availability})`).join('\n')));$('limits').append(d);}$('limits').append(list);if(data.draft){const raw=element('details');raw.append(element('summary','Original AI wording · technical audit'),element('pre',data.draft.draft));$('limits').append(raw);}if(data.image?.available&&state.imageJob){const link=element('a','Original three-panel audit image · technical');link.href='/api/images/'+state.imageJob;link.target='_blank';link.rel='noopener noreferrer';$('limits').append(link);}}
function updateProgress(rows){const latest=new Map();for(const row of rows)latest.set((row.step||0)+':'+row.action,row);$('progress').replaceChildren();for(const row of latest.values())$('progress').append(element('li',names[row.action]||row.action,row.status==='RUNNING'?'pending':''));const last=rows.at(-1);if(last)$('activity-title').textContent=last.status==='RUNNING'?(names[last.action]||last.action):'Working through the evidence…';}
async function runJob(preview=false){if(state.busy)return;const c=state.candidates.get($('candidates').value);if(!c?.all_selected_frames_available)return;state.busy=true;ready();if(!preview){$('draft-section').hidden=true;$('answer-note').hidden=true;$('result-badge').textContent='WORKING';}$('activity').hidden=false;$('activity').classList.remove('finished','failed');$('progress').replaceChildren();$('activity-title').textContent=preview?'Preparing snapshots…':'Preparing your answer…';notify('Processing locally. You can follow each stage below.');$('activity').scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});const began=Date.now();const timer=setInterval(()=>$('elapsed').textContent=`${Math.floor((Date.now()-began)/1000)}s`,1000);let failed=false,partialShown=false;try{const req={match_id:Number($('matches').value),candidate_id:$('candidates').value};if(!preview)Object.assign(req,{question:$('question').value.trim(),condition:$('condition').value});const job=await request(preview?'/api/preview':'/api/analyze',req);let finished=false;for(let n=0;n<3600;n++){await new Promise(resolve=>setTimeout(resolve,500));const record=await request('/api/jobs/'+job.job_id);updateProgress(record.progress||[]);if(!preview&&record.status!=='DONE'&&record.partial_result&&!partialShown){showResult(record.partial_result,null,true);partialShown=true;}if(record.status==='ERROR')throw new Error(preview?'This storyboard could not be rendered from the selected evidence.':'The local workflow could not complete. Check the source connection or local model setup.');if(record.status==='DONE'){if(preview){caseHeading();if(state.lastResult?.question)$('case-heading').append(element('p','Answer shown for: '+state.lastResult.question,'micro'));$('empty-state').hidden=true;$('result').hidden=false;$('image-section').hidden=false;configureSnapshots(record.result.presentation||[],job.job_id);showMoment(0);renderAnswerLinks('verified-answer-links',state.lastResult?.verified_direct_answer?.source_references||[]);renderAnswerLinks('draft-source-links',state.lastResult?.draft?(state.lastResult.panels||[]).map(p=>p.source):[]);$('result-badge').textContent='MOMENTS READY';notify('Your three snapshots are ready. Use Start, Middle and End, or press Play snapshots.');}else showResult(record.result,job.job_id);finished=true;break;}}if(!finished)throw new Error('This job is still running. Check the server before starting another job.');}catch(e){failed=true;if(!preview){$('result-badge').textContent=partialShown?'FACTS READY · AI UNAVAILABLE':'REQUEST INCOMPLETE';if(partialShown)$('answer-note').textContent='Your verified facts are ready, but the local AI could not finish this time. The saved measurements and snapshots remain available below; no explanation was invented.';}notify(e.message,true);}finally{clearInterval(timer);state.busy=false;$('activity').classList.add(failed?'failed':'finished');$('activity-title').textContent=failed?'Could not finish · see the message below':'Local operation finished';ready();}}
async function sample(){if(state.busy)return;$('search').value='';filterMatches();const match=state.matches.find(m=>m.match_id===3869117);if(!match){notify('The example match is not available in this source.',true);return;}$('matches').value=String(match.match_id);await loadCandidates();const candidate=[...state.candidates.values()].find(c=>c.panels.T0.index===636&&c.panels.T1.index===640&&c.panels.T2.index===641);if(!candidate){notify('The exact example sequence is unavailable. No substitute was selected.',true);return;}$('candidates').value=candidate.candidate_id;selectCandidate();$('question').focus();}
$('analysis-form').addEventListener('submit',e=>{e.preventDefault();runJob();});$('preview').addEventListener('click',()=>runJob(true));$('sample-case').addEventListener('click',sample);$('search').addEventListener('input',filterMatches);$('search').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();if($('matches').options.length===2){$('matches').selectedIndex=1;loadCandidates();}else $('matches').focus();}});$('search-button').addEventListener('click',()=>{$('search').value='';filterMatches();$('search').focus();});$('matches').addEventListener('change',loadCandidates);$('candidates').addEventListener('change',selectCandidate);$('question').addEventListener('input',ready);document.querySelectorAll('[data-question]').forEach(button=>button.addEventListener('click',()=>{$('question').value=button.dataset.question;$('question').focus();ready();}));document.querySelectorAll('[data-tab]').forEach(tab=>tab.addEventListener('click',()=>{document.querySelectorAll('[data-tab]').forEach(x=>{x.classList.toggle('active',x===tab);x.setAttribute('aria-selected',String(x===tab));x.tabIndex=x===tab?0:-1;});document.querySelectorAll('.tab-panel').forEach(x=>x.hidden=x.id!==tab.dataset.tab);}));
(async()=>{try{const config=await request('/api/status');state.token=config.csrf;state.shotSceneEnabled=config.match_linked_3d_scene==='match-linked-shot-scene-v1';if(config.model_enabled){for(const [value,label] of [['B','AI explanation + supporting research'],['C','AI explanation + research + pitch views']]){const o=element('option',label);o.value=value;$('condition').append(o);}$('condition').value='B';$('model-state').textContent='The fine-tuned Qwen model runs on this laptop. It uses the selected source facts and local research library; it does not search the internet.';}else $('model-state').textContent='Verified facts and previews are ready. AI is not enabled in this server session; no inactive AI options are shown.';const data=await request('/api/matches');state.matches=data.matches;animateCount($('hero-match-count'),data.match_count??data.matches.length);state.sequenceCatalogVerified=Array.isArray(data.sequence_match_ids);state.sequenceMatchIds=new Set(data.sequence_match_ids||[]);state.ready=true;filterMatches();}catch(e){notify('Could not initialize the local workspace. Reload to retry. '+e.message,true);}finally{ready();}})();

document.querySelectorAll('[data-tab]').forEach((tab,index)=>tab.addEventListener('keydown',event=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;event.preventDefault();const tabs=[...document.querySelectorAll('[data-tab]')];const next=event.key==='Home'?0:event.key==='End'?tabs.length-1:(index+(event.key==='ArrowRight'?1:tabs.length-1))%tabs.length;tabs[next].click();tabs[next].focus();}));

document.querySelectorAll('[data-moment]').forEach(button=>button.addEventListener('click',()=>showMoment(Number(button.dataset.moment))));
$('previous-snapshot').addEventListener('click',()=>showMoment(state.moment-1));$('next-snapshot').addEventListener('click',()=>showMoment(state.moment+1));$('play-snapshots').addEventListener('click',toggleSlideshow);$('modal-close').addEventListener('click',closeSnapshotModal);$('modal-previous').addEventListener('click',()=>showModalMoment(state.modalMoment-1));$('modal-next').addEventListener('click',()=>showModalMoment(state.modalMoment+1));$('modal-play').addEventListener('click',toggleModalPlayback);document.querySelectorAll('[data-modal-moment]').forEach(b=>b.addEventListener('click',()=>showModalMoment(Number(b.dataset.modalMoment))));$('snapshot-modal').addEventListener('close',()=>{stopModalPlayback();state.modalImageRequest++;state.modalMode=null;});$('snapshot-modal').addEventListener('click',event=>{if(event.target===$('snapshot-modal'))closeSnapshotModal();});document.addEventListener('visibilitychange',()=>{if(document.hidden){stopSlideshow();stopModalPlayback();}});

window.TacticsVisualizations?.bind({onSelect:index=>showMoment(index)});
document.querySelectorAll('[data-spatial-panel]').forEach(button=>button.addEventListener('click',()=>showMoment(Number(button.dataset.spatialPanel))));
$('spatial-play').addEventListener('click',toggleSpatialPlayback);
$('spatial-select-mode').addEventListener('click',()=>window.TacticsVisualizations?.setLasso($('spatial-select-mode').getAttribute('aria-pressed')!=='true'));
$('spatial-clear-selection').addEventListener('click',()=>window.TacticsVisualizations?.clearSelection());
$('spatial-reset').addEventListener('click',()=>window.TacticsVisualizations?.resetAngle());
$('spatial-zoom-in').addEventListener('click',()=>window.TacticsVisualizations?.zoomBy(1.12));
$('spatial-zoom-out').addEventListener('click',()=>window.TacticsVisualizations?.zoomBy(.89));
$('metric-picker').addEventListener('change',()=>window.TacticsVisualizations?.selectMetric($('metric-picker').value));

async function loadIncidents(match,generation){
 const rows=[];let offset=0;let overview;
 try{for(let page=0;page<100;page++){overview=await request('/api/moments',{match_id:match,offset});if(generation!==state.generation)return;rows.push(...overview.moments);offset=overview.next_offset;if(offset===null)break;}
 if(generation!==state.generation)return;state.clocks=overview.candidate_clocks;state.candidateShot3D=overview.candidate_shot_3d||{};state.incidents=rows;renderIncidents();
 }catch(e){if(generation===state.generation){$('moments-summary').textContent='Match moments could not load. The transition list can still be used; reselect the match to retry.';}}
}
function renderIncidents(){
 const selected=$('moment-filter').value;const rows=state.incidents.filter(m=>selected==='all'||m.categories.includes(selected));
 $('moments-summary').textContent=state.incidents.length?`${rows.length} key moment${rows.length===1?'':'s'} shown. Penalty award and penalty kick may be separate records. Shootout scores are separate from match goals.`:'No key moments in the source for this match. Choose another match.';
 $('moments-list').replaceChildren();$('incident-detail').hidden=true;
 for(const m of rows){const button=element('button',undefined,'incident-button');button.type='button';button.setAttribute('aria-pressed','false');
 button.append(element('strong',L.incidentLabel(m)),element('span',m.title),element('small',(m.player?.name?m.player.name+' · ':'')+m.team.name));
 button.addEventListener('click',()=>{document.querySelectorAll('.incident-button').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));const detail=$('incident-detail');detail.hidden=false;detail.replaceChildren(element('strong',m.title+' · '+L.incidentLabel(m)),element('p',m.player?.name?'Player recorded by StatsBomb: '+m.player.name:'No player name is attached to this event in the source.'),element('p',m.team.name+' · '+m.detail));
 detail.append(element('p',m.clock?.label?'StatsBomb event clock: '+m.clock.label+'. This is source match time, not broadcast-video time.':'Exact match clock unavailable; the source period timestamp is '+m.timestamp+'.','micro'));
 detail.append(element('p',m.frame_available?'A genuine event-associated 360 view is available. Open it below; it is one snapshot, not a replay.':'No 360 view is available for this event. No substitute image or animation is created.'));
 if(m.frame_available){const view=element('button','Open this event snapshot','secondary');view.type='button';view.addEventListener('click',()=>openIncidentSnapshot(m));detail.append(view);}
 if(state.shotSceneEnabled&&m.three_d_available){const view3d=element('button','Open this shot in 3D','secondary shot3d-open');view3d.type='button';view3d.addEventListener('click',()=>openShot3D(Number($('matches').value),m.event_uuid));detail.append(view3d);}
 const source=element('details');source.append(element('summary','Source reference'),element('p',m.event_uuid+' · event '+m.index));detail.append(source);});$('moments-list').append(button);}
}
$('moment-filter').addEventListener('change',renderIncidents);
$('playback-speed').addEventListener('change',()=>{const playing=Boolean(state.modalTimer);stopModalPlayback();if(playing)toggleModalPlayback();});

$('shot3d-close').addEventListener('click',closeShot3D);
$('shot3d-modal').addEventListener('close',()=>{shotScene.generation++;shotScene.data=null;});
$('shot3d-reset').addEventListener('click',()=>{shotScene.yaw=-.43;shotScene.elevation=.58;shotScene.zoom=1;drawShotScene();});
$('shot3d-canvas').addEventListener('pointerdown',event=>{shotScene.drag={x:event.clientX,y:event.clientY};$('shot3d-canvas').setPointerCapture(event.pointerId);});
$('shot3d-canvas').addEventListener('pointermove',event=>{if(!shotScene.drag)return;const dx=event.clientX-shotScene.drag.x,dy=event.clientY-shotScene.drag.y;shotScene.drag={x:event.clientX,y:event.clientY};shotScene.yaw+=dx*.006;shotScene.elevation=Math.max(.2,Math.min(1.2,shotScene.elevation+dy*.004));drawShotScene();});
$('shot3d-canvas').addEventListener('pointerup',()=>shotScene.drag=null);
$('shot3d-canvas').addEventListener('pointercancel',()=>shotScene.drag=null);
$('shot3d-canvas').addEventListener('wheel',event=>{event.preventDefault();shotScene.zoom=Math.max(.65,Math.min(2.5,shotScene.zoom*(event.deltaY<0?1.08:.93)));drawShotScene();},{passive:false});
new ResizeObserver(drawShotScene).observe($('shot3d-canvas'));
document.addEventListener('visibilitychange',()=>{if(document.hidden)shotScene.drag=null;});
