'use strict';
const $=id=>document.getElementById(id);
const L=window.FootballLanguage;
const state={token:'',busy:false,loading:false,ready:false,shotSceneEnabled:false,matches:[],sequenceMatchIds:new Set(),sequenceCatalogVerified:false,candidates:new Map(),generation:0,lastCase:null,lastResult:null,moment:0,fullMatchMoment:0,presentation:[],imageJob:null,playTimer:null,spatialTimer:null,modalTimer:null,modalMode:null,modalJob:null,modalMoment:0,modalActiveLayer:'main',modalImageRequest:0,snapshotImageRequest:0,clocks:{},incidents:[],candidateShot3D:{},incidentId:null};
const names={verified_facts_ready:'Verified numbers are ready · AI is still working',find_match:'Confirming match',locate_full_match:'Finding events across the match',find_transition_events:'Loading the selected sequence',get_360_frame:'Checking a camera snapshot',compute_tactical_metrics:'Computing verified measurements',validate_evidence:'Validating evidence',search_tactical_literature:'Retrieving research context',render_tactical_storyboard:'Rendering the three snapshots',route_question:'Understanding your question',draft_explanation:'Writing the local AI explanation',prepare_readable_snapshots:'Preparing the snapshot viewer',load_local_model:'Loading local AI · first use can take a few minutes'};
function element(tag,text,className){const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(className)e.className=className;return e;}
const broadcastDialog=$('broadcast-modal');
const broadcastModes={clip:'Video Clip',frame:'Real-Life Frame',compare:'Side-by-Side 360 vs. Broadcast'};
let broadcastStatus=null,broadcastStatusReady=Promise.resolve(),incidentsReady=Promise.resolve();
let theater=null,broadcastRender=0;

function broadcastButton(label,open,className='secondary broadcast-trigger'){
 const button=element('button',label,className);
 button.type='button';
 button.setAttribute('aria-haspopup','dialog');
 button.addEventListener('click',open);
 return button;
}
function broadcastRef(source,timing,pitchImage,event){
 const moment=state.incidents.find(row=>row.event_uuid===source.event_uuid);
 const match=selectedMatch();
 return {...timing,eventId:source.event_uuid,clock:moment?.clock??event?.clock??timed(source).clock,
  category:moment?.categories?.[0],eventType:event?.type??event?.action??timing.eventType,
  player:moment?.player??(event?.player?{name:event.player}:null),
  team:moment?.team??[match?.home_team,match?.away_team].find(team=>team?.name===event?.team),has360:true,pitchImage};
}
function broadcastSources(ref,end){
 const status=broadcastStatus;
 if(status?.available!==true||String(status.match_id)!==String(ref.matchId)||!ref.timestamp)return {};
 const calibrated=item=>status.calibrated_periods.includes(String(item.period));
 return {
  frame:status.capabilities.frame&&calibrated(ref),
  clip:status.capabilities.clip&&calibrated(ref)&&(!end||calibrated(end)),
  embed:status.capabilities.embed&&((!end&&status.moment_embeds?.[ref.eventId])||
    (status.embed_url&&calibrated(ref))),
  compare:status.capabilities.side_by_side&&Number(ref.period)!==5&&ref.has360
 };
}
function scenarioBroadcast(snapshots){
 const refs=snapshots.filter(ref=>ref.matchId&&ref.period&&ref.timestamp)
  .sort((a,b)=>Number(a.period)-Number(b.period)||a.timestamp.localeCompare(b.timestamp));
 if(!refs.length)return null;
 const start=refs[0],end=refs.length>1?refs.at(-1):null;
 const sources=broadcastSources(start,end);
 if(!sources.clip&&!sources.embed)return null;
 return broadcastButton('Watch real-life scenario video',()=>openBroadcast(start,'clip',start.summary,end));
}
function loadBroadcastStatus(matchId,generation){
 return request('/api/media/status?'+new URLSearchParams({match_id:matchId})).then(status=>{
  if(generation!==state.generation||String(status.match_id)!==matchId)return;
  broadcastStatus=status;
  $('broadcast-sync-badge').hidden=status.available!==true;
 }).catch(()=>{});
}
function clearBroadcastMedia(){
 const content=$('broadcast-content'),video=content.querySelector('video');
 if(video){video.pause();video.removeAttribute('src');video.load();}
 content.replaceChildren();
}
function closeBroadcast(){
 if(!broadcastDialog.open)return;
 theater=null;
 broadcastRender++;
 clearBroadcastMedia();
 broadcastDialog.close();
}
broadcastDialog.addEventListener('cancel',event=>{event.preventDefault();closeBroadcast();});
broadcastDialog.addEventListener('click',event=>{if(event.target===broadcastDialog)closeBroadcast();});
$('broadcast-close').addEventListener('click',closeBroadcast);

function theaterClock(ref){
 return (ref.clock?.label||ref.matchClock||L.eventClock(ref))+' · '+L.period(Number(ref.period));
}
function theaterIdentity(ref,summary){
 const identity=$('broadcast-identity');
 const nation=element('span',undefined,'broadcast-nation');
 if(ref.team)nation.append(teamMark(ref.team),element('span',ref.team.name));
 const words=element('div',undefined,'broadcast-actor');
 if(ref.team)words.append(nation);
 if(ref.player?.name)words.append(element('strong',ref.player.name));
 $('broadcast-summary').textContent=summary;
 identity.replaceChildren();
 if(ref.player?.name)identity.append(playerMark(ref.player,portraitFor(ref.player,ref.team,selectedMatch()?.season)));
 if(words.children.length)identity.append(words);
 $('broadcast-clock').textContent=theaterClock(ref);
}
function openBroadcast(ref,mode,summary,end=null){
 const sources=broadcastSources(ref,end);
 if(mode==='frame'?!sources.frame:!sources.clip&&!sources.embed)return;
 const modes=[];
 if(sources.clip||sources.embed)modes.push('clip');
 if(sources.frame)modes.push('frame');
 if(sources.compare&&(sources.frame||sources.clip||sources.embed))modes.push('compare');
 const session={ref,end,sources,mode,modes,clipNudge:0,frameNudge:0,preview:null};
 theater=session;
 theaterIdentity(ref,summary);
 if(!broadcastDialog.open)broadcastDialog.showModal();
 renderTheater();
 if(!ref.player?.id&&ref.eventId){
  const query=new URLSearchParams({match_id:ref.matchId,event_id:ref.eventId});
  request('/api/media/event?'+query).then(context=>{
   if(theater!==session)return;
   Object.assign(ref,{player:context.player,team:context.team,clock:context.clock});
   theaterIdentity(ref,context.label||summary);
  }).catch(()=>{});
 }
}
function theaterPreview(session){
 if(!session.preview)session.preview=(async()=>{
  const ref=session.ref;
  const {job_id}=await request('/api/moment-preview',{match_id:Number(ref.matchId),event_uuid:ref.eventId});
  for(let i=0;i<120&&theater===session;i++){
   const job=await request('/api/jobs/'+job_id);
   if(job.status==='DONE')return job.result.image_available?'/api/images/'+job_id+'/incident':null;
   if(job.status==='ERROR')break;
   await new Promise(resolve=>setTimeout(resolve,400));
  }
  throw new Error('Tactical pitch view unavailable.');
 })();
 return session.preview;
}
function theaterControl(label,action,pressed){
 const button=element('button',label,'broadcast-pill');
 button.type='button';
 if(pressed!==undefined)button.setAttribute('aria-pressed',String(pressed));
 button.addEventListener('click',action);
 return button;
}
function renderTheater(restoreFocus){
 const session=theater,{ref,end,sources,mode,modes}=session;
 const render=++broadcastRender;
 const active=()=>theater===session&&render===broadcastRender;
 const compare=mode==='compare',still=mode==='frame'||(compare&&sources.frame);
 const embed=!still&&!sources.clip;
 const clock=theaterClock(ref);
 const nudge=still?session.frameNudge:session.clipNudge;
 const tabs=$('broadcast-modes'),controls=$('broadcast-controls'),content=$('broadcast-content');
 const loading=$('broadcast-loading');
 const refresh=button=>renderTheater(button.textContent);
 const switchMode=(next,button)=>{
  if(next===mode)return;
  session.mode=next;
  refresh(button);
 };
 tabs.replaceChildren(...modes.map(name=>{
  const button=theaterControl(broadcastModes[name],()=>switchMode(name,button),name===mode);
  button.dataset.broadcastMode=name;
  return button;
 }));
 if(still){
  controls.replaceChildren(...[-2,-1,0,1,2].map(offset=>{
   const button=theaterControl(offset===0?'Action frame':(offset<0?'−':'+')+Math.abs(offset)+'s',()=>{
    session.frameNudge=offset;
    refresh(button);
   },nudge===offset);
   button.dataset.nudge=offset;
   return button;
  }));
 }else{
  const steps=[-3,3].map(offset=>{
   const button=theaterControl(offset<0?'−3s':'+3s',()=>{
    session.clipNudge=Math.max(-15,Math.min(15,nudge+offset));
    refresh(button);
   });
   button.dataset.nudge=offset;
   return button;
  });
  const replay=theaterControl('Replay',()=>{
   const video=content.querySelector('video');
   if(video?.readyState){video.currentTime=0;video.play().catch(()=>{});return;}
   refresh(replay);
  });
  controls.replaceChildren(...steps,element('span',(nudge>0?'+':'')+nudge+' s sync','broadcast-offset'),replay);
 }
 if(restoreFocus)[...tabs.children,...controls.children].find(button=>button.textContent===restoreFocus)?.focus();
 clearBroadcastMedia();
 content.classList.toggle('broadcast-compare',compare);
 loading.hidden=false;
 let target=content;
 if(compare){
  const pitch=element('figure',undefined,'broadcast-pane');
  const title=element('figcaption','StatsBomb 360 Tactical Pitch View');
  title.append(element('small',clock+' · Players visible to the camera'));
  const image=element('img');
  image.alt='StatsBomb 360 tactical pitch · '+clock;
  pitch.append(title,image);
  const showPitch=src=>{
   if(!active())return;
   if(src)image.src=src;
   else image.replaceWith(element('p','This tactical pitch view could not be loaded.','broadcast-fallback'));
  };
  if(ref.pitchImage)showPitch(ref.pitchImage);
  else theaterPreview(session).then(showPitch).catch(()=>showPitch(null));
  const camera=element('figure',undefined,'broadcast-pane');
  const caption=element('figcaption',still?'Synced Broadcast Frame':'Synced Broadcast Video');
  caption.append(element('small',clock+' · '+(ref.player?.name||'Tournament camera view')));
  target=element('div');
  camera.append(caption,target);
  content.append(pitch,camera);
 }
 const params=new URLSearchParams({match_id:ref.matchId,period:ref.period,timestamp:ref.timestamp,nudge_sec:nudge});
 if(ref.eventId&&!end)params.set('event_id',ref.eventId);
 if(ref.category)params.set('category',ref.category);
 if(typeof ref.eventType==='string')params.set('event_type',ref.eventType);
 if(still)params.set('action_lead','1');
 if(embed)params.set('pre_roll',end?5:6);
 if(!still&&end){params.set('end_period',end.period);params.set('end_timestamp',end.timestamp);}
 const error=()=>{
  if(!active())return;
  loading.hidden=true;
  target.replaceChildren(element('p','Broadcast media could not load at this time. Check the kickoff offset or recording.','broadcast-fallback'));
 };
 const showEmbed=async()=>{
  try{
   const {url}=await request('/api/media/embed?'+params);
   if(!active())return;
   const frame=element('iframe');
   frame.title='Broadcast video · '+clock;
   frame.setAttribute('sandbox','allow-scripts allow-same-origin allow-presentation');
   frame.setAttribute('allow','autoplay; fullscreen');
   frame.setAttribute('allowfullscreen','');
   frame.referrerPolicy='strict-origin-when-cross-origin';
   frame.src=url;
   target.replaceChildren(frame);
   loading.hidden=true;
  }catch{error();}
 };
 if(embed){showEmbed();return;}
 const media=element(still?'img':'video');
 if(still)media.alt='Real-life broadcast frame · '+clock;
 else{
  media.controls=true;
  media.autoplay=true;
  media.playsInline=true;
  media.setAttribute('aria-label','Broadcast video · '+clock);
 }
 media.addEventListener(still?'load':'loadeddata',()=>{if(active())loading.hidden=true;},{once:true});
 media.addEventListener('error',()=>{
  if(!active())return;
  if(!still&&sources.embed)showEmbed();
  else error();
 },{once:true});
 media.src='/api/media/'+(still?'frame':'clip')+'?'+params;
 target.append(media);
}
const themePreference=window.matchMedia('(prefers-color-scheme: dark)');
let chosenTheme;
try{chosenTheme=localStorage.getItem('tacticscopilot.theme');}catch{}
if(!['light','dark'].includes(chosenTheme))chosenTheme=null;
function applyTheme(theme){
 document.documentElement.dataset.theme=theme;
 document.querySelector('meta[name="theme-color"]').content=theme==='dark'?'#101915':'#f3f5ee';
 document.querySelectorAll('[data-theme-choice]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.themeChoice===theme)));
 if($('shot3d-modal').open)drawShotScene();
}
document.querySelectorAll('[data-theme-choice]').forEach(button=>button.addEventListener('click',()=>{
 chosenTheme=button.dataset.themeChoice;
 try{localStorage.setItem('tacticscopilot.theme',chosenTheme);}catch{}
 applyTheme(chosenTheme);
}));
themePreference.addEventListener('change',()=>{if(!chosenTheme)applyTheme(themePreference.matches?'dark':'light');});
applyTheme(chosenTheme||(themePreference.matches?'dark':'light'));
function teamMonogram(name){
 const words=name.match(/[\p{L}\p{N}]+/gu)||[];
 return (words.length>1?words.slice(0,3).map(word=>[...word][0]).join(''):[...(words[0]||'')].slice(0,3).join('')).toUpperCase();
}
const footballData=JSON.parse($('football-display-data')?.textContent||'{}');
let localPortraits={};
const localPortraitsReady=fetch('/api/media/portraits/manifest',{
 credentials:'same-origin',signal:AbortSignal.timeout(2500)
}).then(response=>response.ok?response.json():{}).then(data=>{localPortraits=data||{};}).catch(()=>{});
const competitionStyles={43:'worldcup'};
const competitionNames={43:'FIFA World Cup Qatar 2022'};
const competitionName=competition=>competitionNames[competition.competition_id]||competition.competition_name;
const competitionCaption=match=>match.competition.competition_id===43&&match.season.season_id===106
 ?competitionName(match.competition)
 :[competitionName(match.competition),match.season.season_name].join(' · ');
const fixtureDate=new Intl.DateTimeFormat('en-GB',{dateStyle:'medium',timeZone:'UTC'});
let activeFixture=-1, svgSerial=0;
const portraitBitmaps=new Map();
const competitionBitmaps=new Map();
const teamBitmaps=new Map();
function dateLabel(date){
 const value=/^\d{4}-\d{2}-\d{2}$/.test(date||'')?new Date(date+'T00:00:00Z'):null;
 return value&&!Number.isNaN(value.getTime())?fixtureDate.format(value):'Date unavailable';
}
function vectorMark(markup){
 const svg=new DOMParser().parseFromString(markup,'image/svg+xml').documentElement;
 if(svg.localName!=='svg')return null;
 const prefix='football-mark-'+(++svgSerial)+'-';
 for(const node of [svg,...svg.querySelectorAll('*')]){
  for(const attr of [...node.attributes]){
   if(attr.localName==='id')attr.value=prefix+attr.value;
   else if(attr.localName==='href')attr.value='#'+prefix+attr.value.slice(1);
   else if(attr.value.includes('url(#'))attr.value=attr.value.replace(/url\(#([^)]+)\)/g,(_,id)=>'url(#'+prefix+id+')');
  }
 }
 svg.setAttribute('aria-hidden','true');
 return document.importNode(svg,true);
}
function teamMark(team){
 const mark=element('span',undefined,'identity-mark');
 mark.setAttribute('aria-hidden','true');
 const entry=footballData.teams?.[team.id];
 const asset=entry?.name===team.name?entry:null;
 const artwork=asset?.svg?vectorMark(asset.svg):null;
 if(artwork){mark.dataset.identity=asset.kind;mark.append(artwork);}
 else {
  mark.dataset.identity='monogram';
  mark.textContent=teamMonogram(team.name);
  if(asset?.png)drawArtwork(mark,teamBitmaps,team.id,asset.png,'image/png',()=>{mark.dataset.identity=asset.kind;});
 }
 return mark;
}
function competitionMark(id,season){
 const mark=element('span',undefined,'competition-mark');
 mark.dataset.competition=competitionStyles[id]||'neutral';
 mark.setAttribute('aria-hidden','true');
 const entry=footballData.competitions?.[id];
 const asset=entry&&(!season||entry.seasons.includes(season))?entry:null;
 const svg=asset?.svg;
 const artwork=svg?vectorMark(svg):null;
 if(artwork)mark.append(artwork);
 else {
  mark.textContent=({43:'22'})[id]||'◎';
  if(asset?.png)drawArtwork(mark,competitionBitmaps,id,asset.png,'image/png');
 }
 return mark;
}
function scoreFor(match){
 const score=footballData.scores?.[match.match_id];
 return score&&score.date===match.match_date&&score.teams[0]===match.home_team.id&&score.teams[1]===match.away_team.id&&
  score.competition===match.competition.competition_id&&score.season===match.season.season_id&&
  [score.home,score.away].every(value=>Number.isInteger(value)&&value>=0)?score:null;
}
function renderFixture(){
 const match=state.matches.find(row=>String(row.match_id)===$('matches').value);
 $('fixture').hidden=!match;
 $('fixture-selected').hidden=!match;
 $('fixture-moment').textContent='';
 if(!match){delete $('analysis-workspace').dataset.competition;return;}
 const competition=match.competition.competition_id;
 $('analysis-workspace').dataset.competition=competitionStyles[competition]||'neutral';
 for(const side of ['home','away']){
  const team=match[side+'_team'];
  $('fixture-'+side).textContent=team.name;
  $('fixture-'+side+'-mark').replaceChildren(teamMark(team));
 }
 $('fixture-competition').replaceChildren(competitionMark(competition,match.season.season_id),
  element('span',competitionCaption(match)));
 $('fixture-date').textContent=[match.stage?.name,dateLabel(match.match_date)].filter(Boolean).join(' · ');
 const score=scoreFor(match);
 $('fixture-score').textContent=score?score.home+' – '+score.away:'VS';
 $('fixture-score-label').textContent=score?'Final score':'Score unavailable';
 const source=$('fixture-score-source');
 source.hidden=!score;
 if(score)source.href=score.source;else source.removeAttribute('href');
 const chosen=element('div',undefined,'fixture-selected-teams');
 for(const side of ['home','away']){
  const team=match[side+'_team'];
  const identity=element('span',undefined,'fixture-selected-team');
  identity.append(teamMark(team),element('strong',team.name));
  if(side==='away')chosen.append(element('span','vs','fixture-selected-vs'));
  chosen.append(identity);
 }
 $('fixture-selected').replaceChildren(element('small','The selected match is'),chosen);
}

function notify(message,error=false){$('activity').hidden=false;$('status').textContent=message;$('status').className=error?'error':'';$('activity').classList.toggle('failed',error);}
function setEvidenceLoader(id,visible,message){const loader=$(id);if(!loader)return;if(message){const label=loader.querySelector('[data-loader-message]');if(label)label.textContent=message;}loader.hidden=!visible;}
function selectedMatch(){return state.matches.find(match=>String(match.match_id)===$('matches').value);}
function mountStarters(group, starters){
 const buttons=starters.map(([icon,question])=>{
  const button=element('button');
  const symbol=element('span',icon,'starter-icon');
  symbol.setAttribute('aria-hidden','true');
  button.type='button';
  button.dataset.question=question;
  button.append(symbol,element('span',question));
  return button;
 });
 const more=element('div',undefined,'question-tiles');
 more.id=group.id+'-more';
 more.hidden=true;
 more.append(...buttons.slice(4));
 group.append(...buttons.slice(0,4),more);
}
function ready(){
 const match=selectedMatch(),sequence=state.candidates.get($('candidates').value);
 const copy=sequence?L.analysisCopy.sequence:L.analysisCopy.fullMatch;
 const controlsDisabled=state.busy||!match;
 $('matches').disabled=state.busy||!state.ready;
 $('candidates').disabled=state.busy||state.loading||!state.candidates.size;
 $('clear-sequence').disabled=controlsDisabled||!sequence;
 $('question').disabled=controlsDisabled;
 $('question').placeholder=copy.placeholder;
 $('question-scope').textContent=sequence?'Selected sequence':'Full match';
 $('switch-full-match').hidden=!sequence;
 $('switch-full-match').disabled=controlsDisabled;
 $('analyze-label').textContent=copy.cta;
 $('condition').disabled=controlsDisabled;
 $('full-match-starters').hidden=Boolean(sequence);
 $('sequence-starters').hidden=!sequence;
 const starterGroup=sequence?$('sequence-starters'):$('full-match-starters');
 const more=$(starterGroup.id+'-more');
 const toggle=$('starters-toggle');
 toggle.setAttribute('aria-controls',more.id);
 toggle.setAttribute('aria-expanded',String(!more.hidden));
 toggle.textContent=more.hidden?`Show more starters (+${more.childElementCount})`:'Show fewer';
 const starters=[...starterGroup.querySelectorAll('[data-question]')];
 if(state.starterQuestion&&!starters.some(button=>button.dataset.question===state.starterQuestion)){
  $('question').value='';
  state.starterQuestion=null;
 }
 const question=$('question').value.trim();
 for(const button of starters){
  button.disabled=controlsDisabled;
  button.setAttribute('aria-pressed',String(button.dataset.question===question));
 }
 $('analyze').disabled=controlsDisabled||!question;
 $('preview').hidden=!sequence?.all_selected_frames_available;
 $('preview').disabled=state.busy||$('preview').hidden;
 $('pitch-preview').disabled=$('preview').disabled;
 $('search').disabled=state.busy||!state.ready;
 $('search-button').disabled=state.busy||!state.ready;
 $('stage-filter').disabled=state.busy;
 if(state.busy)closePicker();
 $('ready-hint').textContent=state.busy?'Working locally. Progress is shown alongside.':
  !match?'Choose a match to start asking questions.':
  !question?'Enter a question or choose a starter.':
  sequence?'Analyze your question or preview the three snapshots.':'Ready to analyze your full-match question.';
}
async function request(path,body,retry=true){const response=await fetch(path,{method:body===undefined?'GET':'POST',credentials:'same-origin',headers:body===undefined?{}:{'Content-Type':'application/json','X-TacticsCopilot-Token':state.token},body:body===undefined?undefined:JSON.stringify(body)});let data;try{data=await response.json();}catch{throw new Error('The local server returned an unreadable response.');}if(response.status===403&&body!==undefined&&retry){const current=await request('/api/status');state.token=current.csrf;return request(path,body,false);}if(!response.ok)throw new Error(data.error==='ONE_LOCAL_JOB_AT_A_TIME'?'Another local analysis is running. Wait for it to finish, then retry.':data.error==='RESEARCH_MODEL_NOT_ENABLED'?'The local AI is not enabled. Use Verified facts or restart with the documented model setup.':data.error==='LOCAL_SOURCE_UNAVAILABLE'?'The official source could not be reached. Try again when connected.':data.error==='UNKNOWN_JOB'?'This result expired after the server restarted. Run the analysis again.':'The local request could not complete. Please retry.');return data;}
function normal(text){return text.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/\b(?:usa|u\.s\.a\.?|us)\b/g,'united states').replace(/\b(?:vs|versus|v)\b/g,' ').replace(/[^a-z0-9]+/g,' ').trim();}
function closePicker(){
 $('fixture-options').hidden=true;
 $('fixture-search-status').hidden=true;
 $('search').setAttribute('aria-expanded','false');
 $('search').removeAttribute('aria-activedescendant');
 $('fixture-options').querySelector('[data-active]')?.removeAttribute('data-active');
 activeFixture=-1;
}
function fixtureOption(match){
 const row=element('div',undefined,'fixture-option');
 row.id='fixture-option-'+match.match_id;
 row.dataset.match=match.match_id;
 row.setAttribute('role','option');
 row.setAttribute('aria-selected',String($('matches').value===String(match.match_id)));
 const content=element('span',undefined,'fixture-option-content');
 for(const side of ['home','away']){
  const team=match[side+'_team'];
  const line=element('span',undefined,'fixture-option-team');
  line.append(teamMark(team),element('span',team.name));
  content.append(line);
 }
 const info=element('span',undefined,'fixture-option-meta');
 info.append(element('span',dateLabel(match.match_date)),element('small',competitionCaption(match)));
 const score=scoreFor(match);
 if(score)info.append(element('b',score.home+' – '+score.away,'fixture-option-score'));
 row.append(content,info);
 row.addEventListener('click',()=>chooseFixture(match.match_id));
 return row;
}
function chooseFixture(match){
 if(state.busy||!state.ready)return;
 $('matches').value=String(match);
 $('search').focus({preventScroll:true});
 closePicker();
 loadCandidates();
}
function renderStages(stages){
 const filter=$('stage-filter');
 filter.replaceChildren(element('option','All stages'),...stages.map(({id,name})=>{
  const option=element('option',name);
  option.value=String(id);
  return option;
 }));
 filter.options[0].value='';
 $('match-count').textContent=state.matches.length+' FIFA World Cup Qatar 2022 fixtures';
}
function filterMatches(){
 if(!state.ready||state.busy)return;
 const stage=$('stage-filter').value;
 const terms=normal($('search').value).split(' ').filter(Boolean);
 const rows=state.matches.filter(match=>{
  if(stage&&String(match.stage.id)!==stage)return false;
  const content=normal([match.home_team.name,match.away_team.name,match.stage.name,match.competition.competition_name,competitionName(match.competition),
   match.season.season_name,match.match_date,dateLabel(match.match_date)].join(' '));
  return terms.length===1&&terms[0]==='final'?match.stage.name==='Final':terms.every(term=>content.includes(term));
 });
 closePicker();
 $('fixture-options').replaceChildren(...rows.map(fixtureOption));
 if(rows.length){$('fixture-options').hidden=false;$('search').setAttribute('aria-expanded','true');}
 if(!rows.length){
  $('fixture-search-status').hidden=false;
  $('fixture-search-status').textContent='No matching fixtures. Try another team, stage or date.';
 }
}
function browseFixtures(event){
 const options=$('fixture-options');
 if(event.key==='Escape'||event.key==='Tab'){
  if(event.key==='Escape'&&!options.hidden)event.preventDefault();
  closePicker();
 }else if(event.key==='ArrowDown'||event.key==='ArrowUp'){
  event.preventDefault();
  if(options.hidden)filterMatches();
  const rows=options.children;
  if(!rows.length)return;
  if(activeFixture<0)activeFixture=event.key==='ArrowDown'?0:rows.length-1;
  else activeFixture=Math.max(0,Math.min(rows.length-1,activeFixture+(event.key==='ArrowDown'?1:-1)));
  options.querySelector('[data-active]')?.removeAttribute('data-active');
  const row=rows[activeFixture];row.dataset.active='';
  $('search').setAttribute('aria-activedescendant',row.id);
  row.scrollIntoView({block:'nearest'});
 }else if(event.key==='Enter'){
  event.preventDefault();
  if(options.hidden)filterMatches();
  else if(activeFixture>=0||options.children.length===1)chooseFixture(options.children[Math.max(0,activeFixture)].dataset.match);
 }
}

function resetResult(){stopSlideshow();stopSpatialPlayback();closeSnapshotModal();setEvidenceLoader('snapshot-loader',false);setEvidenceLoader('shot3d-loader',false);state.moment=0;state.fullMatchMoment=0;state.presentation=[];state.imageJob=null;window.TacticsVisualizations?.clearSelection();window.TacticsVisualizations?.setLasso(false);window.TacticsVisualizations?.resetAngle();$('snapshot-image').removeAttribute('src');$('moment-facts').replaceChildren();state.lastCase=null;state.lastResult=null;$('empty-state').hidden=false;$('result').hidden=true;$('image-section').hidden=true;$('sequence-chart').hidden=true;renderFullMatch(null);$('storyboard').removeAttribute('src');$('draft-section').hidden=true;$('draft-source-links').replaceChildren();$('metrics').replaceChildren();$('metric-note').hidden=true;$('answer-note').hidden=true;$('result-badge').textContent='NO ANALYSIS YET';for(const id of ['trace','literature','limits'])$(id).replaceChildren(element('p',id==='trace'?'Actual operations will appear as the analysis runs.':'No question analyzed yet.','placeholder'));}
function resetSelection(){
 state.generation++;
 broadcastStatus=null;
 broadcastStatusReady=incidentsReady=Promise.resolve();
 $('broadcast-sync-badge').hidden=true;
 document.querySelectorAll('.stats-broadcast-trigger,#image-section .broadcast-trigger').forEach(node=>node.remove());
 closeBroadcast();
 state.loading=false;state.candidates.clear();state.clocks={};state.incidents=[];state.incidentId=null;state.candidateShot3D={};$('activity').hidden=true;closeShot3D();renderFixture();renderIncidents();$('incident-detail').replaceChildren();$('incident-detail').hidden=true;$('candidates').replaceChildren(element('option','Choose a match first'));$('candidates').firstChild.value='';$('selection-meta').textContent='Three saved moments: Start, Middle and End.';resetResult();ready();
}
function timed(ref){return {...ref,clock:state.clocks[ref.event_uuid]||ref.clock};}
function panelTime(ref){return L.timeLabel(timed(ref));}
async function loadCandidates(){
 resetSelection();
 const match=$('matches').value,generation=state.generation;
 if(match){
  broadcastStatusReady=loadBroadcastStatus(match,generation);
  incidentsReady=loadIncidents(Number(match),generation);
 }
 matchStats.refresh();matchLineups.refresh(true);
 if(!match)return;
 state.loading=true;ready();$('selection-meta').textContent='Checking this match for real sequences and complete snapshots…';$('moments-summary').textContent='Loading recorded events…';
 const incidents=incidentsReady;
 try{
  let offset=0;const rows=[];
  for(let page=0;page<50;page++){const data=await request('/api/discover',{match_id:Number(match),query:'',offset});if(generation!==state.generation)return;if(!data.ok)throw new Error('Could not retrieve candidate sequences.');rows.push(...data.result.candidates);offset=data.result.next_offset;if(offset===null)break;}
  await incidents;if(generation!==state.generation)return;
  const complete=rows.filter(c=>c.all_selected_frames_available===true),omitted=rows.length-complete.length;
  $('candidates').replaceChildren(element('option',complete.length?'Full match (no sequence)':'No complete sequence in this match'));$('candidates').firstChild.value='';
  for(const [index,c] of complete.entries()){state.candidates.set(c.candidate_id,c);const o=element('option',L.sequence({...c,panels:Object.fromEntries(Object.entries(c.panels).map(([k,v])=>[k,timed(v)]))},index));o.value=c.candidate_id;$('candidates').append(o);}
  if(complete.length)$('selection-meta').textContent=`${complete.length} sequence${complete.length===1?'':'s'} have all three real snapshots.${omitted?` ${omitted} incomplete sequence${omitted===1?' was':'s were'} hidden; no replacement frames are used.`:''}`;
  else if(rows.length)$('selection-meta').textContent=`${rows.length} sequence${rows.length===1?'':'s'} matched the discovery rules, but each is missing at least one saved snapshot. No replacement image is used.`;
  else $('selection-meta').textContent='The current approved method found no defensive-transition sequence in this match. You can still browse its recorded events under Key match moments.';
 }catch(e){if(generation===state.generation){$('selection-meta').textContent='Could not load sequences. Choose the match again to retry.';notify(e.message,true);}}
 finally{await broadcastStatusReady;if(generation===state.generation){state.loading=false;ready();}}
}
function selectCandidate(){resetResult();const c=state.candidates.get($('candidates').value);const duration=c?L.duration(c):null;$('selection-meta').textContent=c?(c.all_selected_frames_available?`Three recorded snapshots${duration===null?'':` spanning about ${Math.round(duration)} seconds`}. Preview to see the Start, Middle and End.`:'An image was not captured for one of these moments. Choose another sequence.'):'Full match selected. Choose a sequence to focus on three snapshots.';if(!state.incidentId)$('fixture-moment').textContent='';ready();}
function caseHeading(){
 const match=selectedMatch(),sequence=state.candidates.get($('candidates').value);
 const title=match?`${match.home_team.name} – ${match.away_team.name}`:'Selected match';
 const subtitle=sequence?`${match.stage.name} · ${panelTime(sequence.panels.T0)} to ${panelTime(sequence.panels.T2)}`:
  match?`${match.stage.name} · Full match`:'';
 $('case-heading').replaceChildren(element('h3',title,'case-title'),element('p',subtitle,'case-subtitle'));
}
function formatValue(c){return c?.availability==='AVAILABLE'?new Intl.NumberFormat('en',{maximumFractionDigits:2}).format(c.value):'Unavailable';}
function showSupplemental(data,panel){
 const box=$('supplemental'),content=$('supplemental-content');content.replaceChildren();
 const rows=data.supplemental_geometry||[];box.hidden=!data.supplemental_geometry_status||data.supplemental_geometry_status==='NOT_COMPUTED';
 if(box.hidden)return;
 if(data.supplemental_geometry_status!=='AVAILABLE'){
  content.append(element('p','The selected source records could not verify the extra measurements.','micro'));return;
 }
 const row=rows.find(x=>x.source?.event_uuid===panel?.source?.event_uuid);
 if(!row){content.append(element('p','No extra measurement is available for this moment.'));return;}
 if(row.source_issue_codes?.length)content.append(element('p','This snapshot has a source-quality review flag. Read the measurements with caution.','micro'));
 if(row.status!=='AVAILABLE')content.append(element('p','Not enough reliable visible evidence for these extra measurements.'));
 for(const m of row.measurements||[]){
  const unit=L.metricUnit(m.key,m.unit);
  const value=m.status==='AVAILABLE'&&Number.isFinite(m.value)
   ?formatNumber(m.value)+(unit==='%'?'%':unit?' '+unit:''):'Unavailable';
  content.append(element('p',`${L.metricLabel(m.key)}: ${value}`));
 }
 if(row.recorded_pass_segment?.status!=='AVAILABLE')content.append(element('p','Pass-path measurements are unavailable for this snapshot.'));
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
function showAnswer(data,pending=false){
 const direct=data.verified_direct_answer;
 const sourceAnswer=direct?.status!=='UNAVAILABLE'?direct?.text:'';
 const sequenceFacts=(data.panels||[]).map((panel,index)=>
  L.action(panel.action).toLowerCase()+' '+['at the start','in the middle','at the end'][index]);
 const fallback=data.answer_fallback||sourceAnswer||(sequenceFacts.length?
  'The sequence records '+new Intl.ListFormat('en').format(sequenceFacts)+'. The views show the camera-visible part of the pitch.':'');
 const hasDraft=Boolean(data.draft?.draft);
 const text=hasDraft?(data.analysis_scope==='full_match'?data.draft.draft:L.plainDraft(data.draft.draft)):fallback;
 const badge=$('draft-mode-badge');
 $('draft-section').hidden=!text;
 $('draft').textContent=text||'';
 badge.textContent=pending?'LOCAL AI WORKING':hasDraft?L.answerCopy.grounded:L.answerCopy.fallback;
 badge.classList.toggle('grounded',hasDraft&&!pending);
 $('draft-warning').hidden=hasDraft||!direct?.source_warnings?.length;
 $('draft-warning').textContent=(direct?.source_warnings||[]).map(w=>L.panel(w.panel)+' · '+(w.codes||[]).join(', ')).join(' · ');
 $('route-note').textContent=hasDraft&&data.route?(
  data.route.selection?.startsWith('HOST_')?'Focus: '+L.intent(data.route.intent)+'.':'AI selected '+L.intent(data.route.intent)+'.'):'';
 $('route-note').hidden=!$('route-note').textContent;
 renderAnswerLinks('draft-source-links',hasDraft?(data.panels||[]).map(panel=>panel.source):direct?.source_references||[]);
}
function setSnapshotMetadata(card,source){
 const ref=timed(source);
 Object.assign(card.dataset,{
  matchId:source.match_id??$('matches').value,
  period:source.period,
  timestamp:source.timestamp,
  matchClock:L.matchClock(ref)??''
 });
}
function renderFullMatch(data,job){
 const scope=$('full-match-focus'),pitch=$('full-match-pitch'),note=$('full-match-pitch-note');
 const cards=$('full-match-snapshots');
 const chart=$('sequence-chart');
 const home=$(data?'full-match-stack-home':'sequence-stack-home');
 if(chart.previousElementSibling!==home)home.after(chart);
 chart.hidden=true;
 scope.hidden=pitch.hidden=!data;
 $('sequence-moments').hidden=Boolean(data);
 scope.replaceChildren();
 cards.replaceChildren();
 pitch.querySelector('.moment-heading .broadcast-trigger')?.remove();
 note.hidden=true;
 if(!data)return;

 const focus=data.full_match_focus;
 const count=focus.matched_event_count;
 const snapshots=data.snapshots||[],facts=data.verified_facts;
 const profile=facts?.player_profile;
 scope.append(element('h3',focus.clock_window_label),
  element('span',profile?.played===false?'Unused substitute':
   `${count} ${profile?'player':'matching'} event${count===1?'':'s'}`),
  element('p',focus.summary_note,'micro'));

 renderFullMatchStack(data.layers||[]);
 if(profile?.played!==false&&(!snapshots.length||focus.has_360_geometry===false)){
  note.hidden=false;
  note.textContent=snapshots.length?'StatsBomb 360 freeze frames are available, but spatial measurements could not be calculated.':
   facts?.focal_event?.frame_available===false?'No StatsBomb 360 freeze frame was recorded for this event.':
   count?'No StatsBomb 360 freeze frame is available for the matched event records.':
   'There are no matching events to show on the pitch.';
 }
 const events=new Map([
  ...(facts?.context_events||[]),...(facts?.matched_events||[]),
  ...(facts?.focal_event?[facts.focal_event]:[])
 ].map(event=>[event.event_uuid,event]));
 const broadcastRefs=[];
 for(const snapshot of snapshots){
  const {source,image_index}=snapshot;
  const focal=facts?.focal_event;
  const title=snapshot.title==='Focal event'&&focal&&focal.event_uuid!==source.event_uuid?'Nearby event':snapshot.title;
  const clock=panelTime(source);
  const event=events.get(source.event_uuid);
  const summary=[event?.team,event?.detail||L.action(snapshot.action)].filter(Boolean).join(' · ');
  const card=element('article',undefined,'pitch-snapshot-card');
  setSnapshotMetadata(card,source);
  const src='/api/images/'+job+'/'+image_index;
  const ref=broadcastRef(source,{...card.dataset,eventType:snapshot.action},src,event);
  broadcastRefs.push({...ref,summary:summary||title});
  const image=element('img');
  image.alt=title+' · '+clock;
  image.decoding='async';
  image.src=src;
  const link=element('a','Open this view at full size');
  link.href=src;
  link.target='_blank';
  link.rel='noopener noreferrer';
  const controls=element('div',undefined,'broadcast-actions');
  controls.append(link);
  if(broadcastSources(ref).frame)controls.append(broadcastButton('Real-life screenshot',()=>openBroadcast(ref,'frame',summary||title)));
  card.append(element('h4',title),element('p',clock,'micro'),element('p',summary),image,controls);
  cards.append(card);
 }
 const scenario=scenarioBroadcast(broadcastRefs);
 if(scenario)pitch.querySelector('.moment-heading').append(scenario);
}
function renderFullMatchStack(layers){
 const chart=$('sequence-chart');
 chart.hidden=!layers.length;
 $('metric-explorer').hidden=true;
 $('pitch-unavailable').hidden=true;
 for(const selector of ['.spatial-controls','.spatial-scene-wrap','.spatial-legend','#spatial-caption','#lasso-status','#active-pitch-caption']){
  chart.querySelector(selector).hidden=false;
 }
 chart.querySelector('.chart-stamp').textContent=layers.length+' recorded '+(layers.length===1?'view':'views');
 $('spatial-play').hidden=layers.length<2;
 state.fullMatchMoment=Math.min(state.fullMatchMoment,Math.max(0,layers.length-1));
 const active=layers[state.fullMatchMoment];
 $('active-pitch-caption').textContent=active?
  L.layerLabel(state.fullMatchMoment)+' · '+panelTime(active.source)+' · '+L.action(active.action):'';
 window.TacticsVisualizations?.render({layers},layers,state.fullMatchMoment,{fullMatch:true});
}
function selectSpatialLayer(index,playing=false){
 if(state.lastResult?.analysis_scope!=='full_match'){showMoment(index,playing);return;}
 const layers=state.lastResult.layers||[];
 if(index<0||index>=layers.length)return;
 if(!playing)stopSpatialPlayback();
 state.fullMatchMoment=index;
 renderFullMatchStack(layers);
}
function showResult(data,job,pending=false){
 state.lastResult=data;state.lastCase=data.candidate_id;$('empty-state').hidden=true;$('result').hidden=false;caseHeading();
 $('case-heading').append(element('p','Your question: '+data.question,'micro'));
 $('result-badge').textContent=pending?'FACTS READY · AI WORKING':
  (data.status==='AVAILABLE_WITH_LIMITATIONS'||data.answer_fallback||data.numeric_claims?.length)?'READY TO EXPLORE':'INCOMPLETE';
 const claims=data.numeric_claims||[],fullMatch=data.analysis_scope==='full_match';
 renderFullMatch(fullMatch?data:null,job);
 if(fullMatch){
  configureSnapshots([],job);
  $('evidence-jumps').hidden=true;
 }else{
  $('metric-note').hidden=!claims.length;
  showSupplemental(data,data.panels?.[state.moment||0]);
  if(data.presentation?.length)configureSnapshots(data.presentation,job);
  else if(state.displayCase!==data.candidate_id||!state.presentation.length)configureSnapshots([],job);
  showMoment(0);
 }
 showAnswer(data,pending);
 $('answer-note').hidden=!data.unsupported_certainty_veto;
 if(data.unsupported_certainty_veto)$('answer-note').textContent='The data cannot support that level of certainty.';
 showTrace(data.trace||[]);showSources(data);if(!pending)notify(data.error?'Analysis complete with a local-model fallback.':'Analysis complete.');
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
 chart.querySelector('.chart-stamp').textContent='3 recorded views';
 $('spatial-play').hidden=false;
 const hasMeasurements=panels.length===3, hasPitch=state.presentation.length===3;
 $('evidence-jumps').hidden=!hasMeasurements&&!hasPitch;
 $('jump-pitch').hidden=!hasPitch;
 $('jump-snapshot').hidden=!hasPitch;
 $('jump-chart').hidden=!hasMeasurements;
 document.querySelector('.moment-tabs').hidden=hasPitch;
 if(!hasMeasurements&&!hasPitch){chart.hidden=true;return;}
 chart.hidden=false;
 $('metric-explorer').hidden=!hasMeasurements;
 $('pitch-unavailable').hidden=hasPitch;
 for(const selector of ['.spatial-controls','.spatial-scene-wrap','.spatial-legend','#spatial-caption','#lasso-status','#active-pitch-caption']){
  chart.querySelector(selector).hidden=!hasPitch;
 }
 if(window.TacticsVisualizations)window.TacticsVisualizations.render(state.lastResult,state.presentation,state.moment);
}
const sequencePitch=$('image-section');
const sequenceActions=element('div',undefined,'broadcast-actions');
const fullStoryboard=$('full-storyboard');
fullStoryboard.before(sequenceActions);
sequenceActions.append(fullStoryboard);
function configureSnapshots(panels,job){
 stopSlideshow();state.presentation=panels;state.imageJob=job;state.displayCase=panels.length?$('candidates').value:null;
 sequencePitch.hidden=panels.length!==3;
 const heading=sequencePitch.querySelector('.moment-heading');
 heading.querySelector('.broadcast-trigger')?.remove();
 if(sequencePitch.hidden)return;
 const scenario=scenarioBroadcast(panels.map(({source,action})=>broadcastRef(source,{
  matchId:source.match_id??$('matches').value,period:source.period,timestamp:source.timestamp,
  matchClock:L.matchClock(timed(source)),summary:L.action(action),eventType:action
 })));
 if(scenario)heading.append(scenario);
}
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
 $('active-pitch-caption').textContent=p?.source?`${label} · ${panelTime(p.source)} · ${L.action(p.action)}`:'';
 sequenceActions.querySelector('.sequence-broadcast-frame')?.remove();
 if(meta){
  const source=meta.source;
  const ref=broadcastRef(source,{matchId:source.match_id??$('matches').value,period:source.period,
   timestamp:source.timestamp,eventType:meta.action},
   '/api/images/'+state.imageJob+'/'+state.moment);
  if(broadcastSources(ref).frame)sequenceActions.append(broadcastButton('Real-life screenshot',
   ()=>openBroadcast(ref,'frame',L.action(meta.action)),'secondary broadcast-trigger sequence-broadcast-frame'));
 }
 if(p?.source)$('fixture-moment').textContent=$('active-pitch-caption').textContent;
 $('moment-facts').replaceChildren();
 if(p){$('moment-facts').append(element('strong',L.action(p.action)),element('p',p.pressure?L.pressure(p.pressure):'Analyze this sequence for its pressure information.'));}
 const labels=['Defenders shown','Closest visible defender','Visible group’s area'];
 const units=['opposing outfield players','pitch-map units','squared pitch-map units'];
 const help=['Opposing outfield players inside the camera view. Goalkeepers are not counted.','Distance from the player making the action to the nearest opposing outfield player shown. This is not metres.','Area enclosed by the outermost visible opposing outfield players. This is not the whole team.'];
 $('metrics').hidden=!state.lastResult?.numeric_claims?.length;
 $('metrics').replaceChildren();
 metricKeys.forEach((key,i)=>{const claim=state.lastResult?.numeric_claims?.find(c=>c.metric_key===key&&c.source.event_uuid===p?.source?.event_uuid);const tile=element('div',undefined,'metric');tile.append(element('small',labels[i]),element('strong',formatValue(claim)),element('small',units[i]),element('p',help[i],'metric-help'));if(claim)tile.title=`Exact: ${claim.value} ${claim.unit}`;$('metrics').append(tile);});
 showSupplemental(state.lastResult||{},p);
 if(meta){setSnapshotMetadata($('image-section'),meta.source);const image=$('snapshot-image'),requestId=++state.snapshotImageRequest,src='/api/images/'+state.imageJob+'/'+state.moment;setEvidenceLoader('snapshot-loader',true,'Loading the '+label.toLowerCase()+' snapshot…');image.classList.remove('snapshot-enter');image.onload=()=>{if(requestId!==state.snapshotImageRequest)return;setEvidenceLoader('snapshot-loader',false);image.classList.add('snapshot-enter');};image.onerror=()=>{if(requestId!==state.snapshotImageRequest)return;setEvidenceLoader('snapshot-loader',false);$('snapshot-caption').textContent='This saved snapshot could not be loaded. No replacement image was used.';};image.src=src;image.alt=label+' snapshot · '+panelTime(meta.source);$('snapshot-caption').textContent=label+' · '+L.eventClock(timed(meta.source))+(meta.excluded_rows?' · Some recorded positions were left out because they are not reliably visible.':' · Only players inside the camera boundary are shown.');$('full-storyboard').href=image.src;if(image.complete&&image.naturalWidth)image.onload();}else setEvidenceLoader('snapshot-loader',false);
 $('image-section').classList.remove('phase-0','phase-1','phase-2');$('image-section').classList.add('phase-'+state.moment);
 $('previous-snapshot').disabled=state.moment===0;$('next-snapshot').disabled=state.moment===2;
 if(!state.modalTimer){$('play-snapshots').textContent='Play';$('play-snapshots').setAttribute('aria-pressed','false');}
 renderSequenceChart();
}
function stopSlideshow(){if(state.playTimer){clearInterval(state.playTimer);state.playTimer=null;}$('image-section').classList.remove('playing');}
function stopSpatialPlayback(){if(state.spatialTimer){clearInterval(state.spatialTimer);state.spatialTimer=null;}const button=$('spatial-play');if(button){button.textContent='Play';button.setAttribute('aria-pressed','false');}}
function toggleSpatialPlayback(){
 if(state.spatialTimer){stopSpatialPlayback();return;}
 const fullMatch=state.lastResult?.analysis_scope==='full_match';
 const active=()=>fullMatch?state.fullMatchMoment:state.moment;
 const last=fullMatch?(state.lastResult.layers||[]).length-1:2;
 if(last<1)return;
 if(active()===last)selectSpatialLayer(0);
 $('spatial-play').textContent='Pause';$('spatial-play').setAttribute('aria-pressed','true');
 state.spatialTimer=setInterval(()=>{if(active()<last)selectSpatialLayer(active()+1,true);else stopSpatialPlayback();},Number($('playback-speed').value));
}
function modalSource(index){return '/api/images/'+state.modalJob+'/'+index;}
function updateModalTabs(index){document.querySelectorAll('[data-modal-moment]').forEach(b=>{const selected=Number(b.dataset.modalMoment)===index;b.classList.toggle('selected',selected);b.setAttribute('aria-pressed',String(selected));});$('modal-previous').disabled=index===0;$('modal-next').disabled=index===2;}
function showModalMoment(index,animate=true){
 if(state.modalMode!=='sequence'||state.presentation.length!==3)return;
 state.modalMoment=Math.max(0,Math.min(2,index));showMoment(state.modalMoment);updateModalTabs(state.modalMoment);
 const meta=state.presentation[state.modalMoment],src=modalSource(state.modalMoment),img=$('modal-image'),next=$('modal-image-next');
 $('modal-title').textContent=`${L.panel(meta.label)} · ${L.action(meta.action)}`;
 $('modal-subtitle').textContent=panelTime(meta.source);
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
function openSequencePlayback(){if(state.presentation.length!==3||!state.imageJob)return;stopModalPlayback();state.modalMode='sequence';state.modalJob=state.imageJob;$('modal-kicker').textContent='THREE RECORDED SNAPSHOT DIAGRAMS';$('modal-sequence-controls').hidden=false;$('modal-evidence-note').textContent='The saved views crossfade for easier comparison. No player positions are drawn between captures.';if(!$('snapshot-modal').open)$('snapshot-modal').showModal();showModalMoment(state.moment,false);}
function stopModalPlayback(){if(state.modalTimer){clearInterval(state.modalTimer);state.modalTimer=null;}$('modal-play').textContent='Play';$('modal-play').setAttribute('aria-pressed','false');$('play-snapshots').textContent='Play';$('play-snapshots').setAttribute('aria-pressed','false');}
function toggleModalPlayback(){if(state.modalTimer){stopModalPlayback();return;}if(state.modalMoment===2)showModalMoment(0,false);$('modal-play').textContent='Pause';$('modal-play').setAttribute('aria-pressed','true');$('play-snapshots').textContent='Pause';$('play-snapshots').setAttribute('aria-pressed','true');state.modalTimer=setInterval(()=>{if(state.modalMoment<2)showModalMoment(state.modalMoment+1,true);else stopModalPlayback();},Number($('playback-speed').value));}
async function openIncidentSnapshot(moment){
 if(state.busy){notify('Wait for the current analysis to finish before opening another source image.',true);return;}
 const requestId=++state.modalImageRequest;const dialog=$('snapshot-modal');stopModalPlayback();state.modalMode='incident';state.modalJob=null;state.modalActiveLayer='main';setEvidenceLoader('modal-loader',true,'Checking this event and preparing its camera snapshot…');$('modal-kicker').textContent='RECORDED EVENT SNAPSHOT';$('modal-title').textContent=moment.title;$('modal-subtitle').textContent=(moment.player?.name?moment.player.name+' · ':'')+moment.team.name+' · '+L.incidentLabel(moment);$('modal-caption').textContent='Loading the exact event-associated view…';$('modal-sequence-controls').hidden=true;$('modal-evidence-note').textContent='One camera snapshot, not a replay. No missing frames or player movement are filled in.';$('modal-image-next').removeAttribute('src');$('modal-image-next').classList.remove('is-active');$('modal-image').classList.add('is-active');$('modal-image').removeAttribute('src');if(!dialog.open)dialog.showModal();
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
 const palette=getComputedStyle(canvas);
 const colour=(name,fallback)=>palette.getPropertyValue(name).trim()||fallback;
 const w=canvas.width,h=canvas.height;ctx.fillStyle=colour('--shot-stage','#0b1c24');ctx.fillRect(0,0,w,h);ctx.font=`${12*ratio}px system-ui`;ctx.fillStyle=colour('--shot-text','#d3e0dc');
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
 ctx.fillStyle=colour('--shot-text','#eef5ef');ctx.font=`600 ${13*ratio}px system-ui`;ctx.fillText('Shot event location',18*ratio,25*ratio);
 ctx.fillStyle=colour('--shot-accent','#fff1ad');ctx.fillText(`x ${event[0]} · y ${event[1]}`,18*ratio,45*ratio,w-36*ratio);
 ctx.fillText(`Endpoint · x ${endpoint[0]} · y ${endpoint[1]} · z ${endpoint[2]}`,18*ratio,67*ratio,w-36*ratio);
 ctx.fillStyle=colour('--shot-text','#c7d5ce');ctx.font=`${11*ratio}px system-ui`;ctx.fillText('Endpoint height shown at 5× · raw z unchanged',18*ratio,h-17*ratio,w-36*ratio);
}
function showTrace(rows){
 const trace=$('trace');
 trace.replaceChildren();
 if(!rows.length){trace.append(element('p','No completed operations yet.','placeholder'));return;}
 for(const t of rows){
  const row=element('div',undefined,'trace-row');
  const body=element('div');
  const heading=element('div',undefined,'trace-step-heading');
  heading.append(element('strong',names[t.action]||t.action));
  if(Number.isFinite(t.seconds))heading.append(element('small',t.seconds.toFixed(2)+' s','trace-duration'));
  const technical=element('details');
  technical.append(element('summary','Technical details'),element('p',[t.action,t.selection,t.transport].join(' · ')));
  body.append(heading,technical);
  row.append(element('span',String(t.step).padStart(2,'0'),'number'),body);
  trace.append(row);
 }
}
function showSources(data){
 const literature=$('literature'),research=data.literature;
 const fullMatch=data.analysis_scope==='full_match';
 const guidance=research?.status==='MATCH'?(fullMatch?'These passages give background for the full-match question.':'These passages give background for the question. Check their relevance to the selected sequence.'):
  research?.status==='REJECTED_MATCH_CONTEXT_RELEVANCE'?'The retrieved passages did not meet the strict match-context relevance threshold.':
  research?.status==='NOT_REQUESTED'?'Research retrieval is available in the AI modes.':'No matching passages from the local research library are available.';
 literature.replaceChildren(element('p',guidance,'placeholder'));
 for(const citation of research?.citations||[]){
  const citationTitle=citation.alias?'['+citation.alias+'] '+citation.title:citation.title;
  const card=element('article',undefined,'citation');
  let title=element('strong',citationTitle);
  try{
   const url=new URL(citation.canonical_url);
   if(url.protocol==='https:'){
    title=element('a',citationTitle);
    title.href=url.href;title.target='_blank';title.rel='noopener noreferrer';
   }
  }catch{}
  card.append(title);
  if(citation.doi)card.append(element('small',citation.doi));
  if(citation.chunk_id)card.append(element('small',`Passage ${citation.chunk_id}`,'passage-id'));
  if(citation.excerpt)card.append(element('blockquote',citation.excerpt));
  literature.append(card);
 }

 const caveats=element('ul');
 for(const caveat of [
  'StatsBomb 360 measurements cover only players within the recorded camera-visible area.',
  'The player IDs in these snapshots are anonymous and apply to each snapshot separately. The views cannot track individuals between events.',
  'The measurements describe positions and recorded actions. They cannot establish why a play happened.',
  'Distances and areas use StatsBomb pitch-map units.',
  'The match records and measurements are the basis for checking AI explanations and research context.'
 ])caveats.append(element('li',caveat));
 const audit=element('details');
 audit.append(element('summary','Technical audit flags'),
  element('p',`Source revision: ${data.source_revision||'unavailable'}`,'source-ref'),
  element('p',`Strict research screen: ${data.screening?.strict_status||'unavailable'}. Benchmark: not assessed.`,'micro'));
 const warnings=new Set([
  ...(data.source_warnings||[]),...(research?.warnings||[]),
  ...(research?.citations||[]).flatMap(citation=>citation.source_warnings||[]),
  ...(data.panels||[]).flatMap(panel=>panel.source_issue_codes||[]),
  ...(fullMatch?data.snapshots||[]:state.presentation).flatMap(panel=>panel.source_issue_codes||[])
 ].map(warning=>typeof warning==='string'?warning:JSON.stringify(warning)));
 if(warnings.size){
  const list=element('ul');
  for(const warning of warnings)list.append(element('li',warning));
  audit.append(list);
 }
 for(const panel of data.panels||[]){
  const details=element('details');
  const exact=(data.numeric_claims||[]).filter(claim=>claim.source.event_uuid===panel.source.event_uuid);
  details.append(element('summary',`${L.panel(panel.panel)} · ${L.action(panel.action)} · source record`),
   element('p',`${panel.source.event_uuid} · ${panel.source.timestamp}`,'source-ref'),
   element('p',L.pressure(panel.pressure)),
   element('pre',exact.map(claim=>`${claim.metric_key}: ${claim.value} ${claim.unit} (${claim.availability})`).join('\n')));
  audit.append(details);
 }
 if(data.draft){
  const raw=element('details');
  const spotlight=data.draft.synthesis==='EVIDENCE_BOUND_PLAYER_PROFILE';
  raw.append(element('summary',spotlight?'Source-checked player breakdown':'Original AI wording'),
   element('pre',data.draft.draft));
  audit.append(raw);
 }
 const playerProfile=data.verified_facts?.player_profile;
 const assistSource=playerProfile?.assists?.find(assist=>assist.source?.startsWith('https://www.englandfootball.com/'));
 if(assistSource){
  const source=element('a','England Football match report · assist attribution');
  source.href=assistSource.source;source.target='_blank';source.rel='noopener noreferrer';
  audit.append(source);
 }
 if(data.image?.available&&state.imageJob){
  const link=element('a',fullMatch?'Original full-match audit image':'Original three-panel audit image');
  link.href='/api/images/'+state.imageJob;link.target='_blank';link.rel='noopener noreferrer';
  audit.append(link);
 }
 $('limits').replaceChildren(caveats,audit);
}
function updateProgress(rows){
 const latest=new Map();
 for(const row of rows)latest.set((row.step||0)+':'+row.action,row);
 const list=$('progress');
 if(list.dataset.count===String(rows.length))return;
 const follow=list.scrollHeight-list.clientHeight-list.scrollTop<20;
 const scroll=list.scrollTop;
 list.dataset.count=String(rows.length);
 list.replaceChildren(...[...latest.values()].map((row,index)=>{
  const item=element('li',undefined,'activity-step');
  item.dataset.status=row.status.toLowerCase();
  const status={RUNNING:'In progress',DONE:'Complete',ERROR:'Error',FAILED:'Failed'}[row.status]||row.status;
  item.append(element('span',String(index+1).padStart(2,'0'),'activity-index'),
   element('span',names[row.action]||row.action,'activity-action'),element('span',status,'activity-state'));
  return item;
 }));
 list.scrollTop=follow?list.scrollHeight:scroll;
 const last=rows.at(-1);
 const title=last?.status==='RUNNING'?(names[last.action]||last.action):'Working through the evidence…';
 if(last&&$('activity-title').textContent!==title)$('activity-title').textContent=title;
}
function showElapsed(start){
 const seconds=Math.floor((Date.now()-start)/1000);
 $('elapsed').textContent=Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
}
async function runJob(preview=false){
 const match=selectedMatch(),candidate=$('candidates').value,question=$('question').value.trim();
 if(state.busy||!match||(preview?!state.candidates.get(candidate)?.all_selected_frames_available:!question))return;
 const req={match_id:match.match_id};
 if(candidate)req.candidate_id=candidate;
 if(!preview)Object.assign(req,{question,condition:$('condition').value});
 state.busy=true;
 ready();
 if(!preview){
  $('draft-section').hidden=true;
  $('answer-note').hidden=true;
  $('result-badge').textContent='WORKING';
  state.fullMatchMoment=0;
  stopSpatialPlayback();
 }
 const activity=$('activity'),activityTitle=$('activity-title');
 activity.hidden=false;
 activity.classList.remove('finished','failed');
 $('progress').replaceChildren();
 delete $('progress').dataset.count;
 activityTitle.textContent=preview?'Preparing snapshots…':'Preparing your answer…';
 notify('Processing locally. You can follow each stage below.');
 activity.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
 const began=Date.now();
 showElapsed(began);
 const timer=setInterval(()=>showElapsed(began),1000);
 let failed=false,partialShown=false;
 try{
  const job=await request(preview?'/api/preview':'/api/analyze',req);
  for(let n=0;n<3600;n++){
   await new Promise(resolve=>setTimeout(resolve,500));
   const record=await request('/api/jobs/'+job.job_id);
   updateProgress(record.progress||[]);
   if(!preview&&record.status!=='DONE'&&record.partial_result&&!partialShown){
    await broadcastStatusReady;
    showResult(record.partial_result,record.partial_result.analysis_scope==='full_match'?job.job_id:null,true);
    partialShown=true;
   }
   if(record.status==='ERROR'){
    throw new Error(preview?'This storyboard could not be rendered from the selected evidence.':'The local workflow could not complete. Check the source connection or local model setup.');
   }
   if(record.status!=='DONE')continue;
   await broadcastStatusReady;
   if(!preview){
    showResult(record.result,job.job_id);
    return;
   }
   caseHeading();
   if(state.lastResult?.question)$('case-heading').append(element('p','Answer shown for: '+state.lastResult.question,'micro'));
   $('empty-state').hidden=true;
   $('result').hidden=false;
   $('image-section').hidden=false;
   configureSnapshots(record.result.presentation||[],job.job_id);
   showMoment(0);
   if(state.lastResult)showAnswer(state.lastResult);
   $('result-badge').textContent='MOMENTS READY';
   notify('Your three snapshots are ready. Use Start, Middle and End, or press Play snapshots.');
   return;
  }
  throw new Error('This job is still running. Check the server before starting another job.');
 }catch(e){
  failed=true;
  if(!preview){
   $('result-badge').textContent=partialShown?'FACTS READY · AI UNAVAILABLE':'REQUEST INCOMPLETE';
   if(partialShown)showAnswer(state.lastResult);
  }
  notify(e.message,true);
 }finally{
  clearInterval(timer);
  showElapsed(began);
  state.busy=false;
  activity.classList.add(failed?'failed':'finished');
  activityTitle.textContent=failed?'Could not finish · see the message below':'Local operation finished';
  ready();
 }
}
$('analysis-form').addEventListener('submit',e=>{e.preventDefault();runJob();});$('preview').addEventListener('click',()=>runJob(true));$('pitch-preview').addEventListener('click',()=>runJob(true));$('search').addEventListener('input',filterMatches);$('search').addEventListener('focus',filterMatches);$('search').addEventListener('click',()=>{if($('fixture-options').hidden)filterMatches();});$('search').addEventListener('keydown',browseFixtures);
$('stage-filter').addEventListener('change',filterMatches);
$('search-button').addEventListener('click',()=>{$('search').value='';$('stage-filter').value='';$('search').focus();filterMatches();});
$('fixture-picker').addEventListener('focusout',event=>{if(!$('fixture-picker').contains(event.relatedTarget)&&event.relatedTarget)closePicker();});
document.addEventListener('pointerdown',event=>{if(!$('fixture-picker').contains(event.target))closePicker();});
$('candidates').addEventListener('change',selectCandidate);
for(const id of ['clear-sequence','switch-full-match'])$(id).addEventListener('click',()=>{
 $('candidates').value='';
 selectCandidate();
 $('question').focus();
});
$('question').addEventListener('input',()=>{
 state.starterQuestion=null;
 ready();
});
mountStarters($('full-match-starters'),L.questionStarters.fullMatch);
mountStarters($('sequence-starters'),L.questionStarters.sequence);
$('starters-toggle').addEventListener('click',event=>{
 const more=$(event.currentTarget.getAttribute('aria-controls'));
 more.hidden=!more.hidden;
 ready();
});
document.querySelector('.question-starters').addEventListener('click',event=>{
 const button=event.target.closest('[data-question]');
 if(!button||button.disabled)return;
 state.starterQuestion=$('question').value=button.dataset.question;
 $('question').focus();
 ready();
});
ready();
document.querySelectorAll('[data-tab]').forEach(tab=>tab.addEventListener('click',()=>{document.querySelectorAll('[data-tab]').forEach(x=>{x.classList.toggle('active',x===tab);x.setAttribute('aria-selected',String(x===tab));x.tabIndex=x===tab?0:-1;});document.querySelectorAll('.tab-panel').forEach(x=>x.hidden=x.id!==tab.dataset.tab);}));
(async()=>{try{const config=await request('/api/status');state.token=config.csrf;state.shotSceneEnabled=config.match_linked_3d_scene==='match-linked-shot-scene-v1';$('model-state').textContent=config.model_enabled?L.answerCopy.online:L.answerCopy.offline;const data=await request('/api/matches');state.matches=data.matches;animateCount($('hero-match-count'),data.match_count??data.matches.length);state.sequenceCatalogVerified=Array.isArray(data.sequence_match_ids);state.sequenceMatchIds=new Set(data.sequence_match_ids||[]);state.ready=true;for(const match of state.matches){const option=element('option',match.match_id);option.value=match.match_id;$('matches').append(option);}renderStages(data.stages);}catch(e){notify('Could not initialize the local workspace. Reload to retry. '+e.message,true);}finally{ready();}})();

document.querySelectorAll('[data-tab]').forEach((tab,index)=>tab.addEventListener('keydown',event=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;event.preventDefault();const tabs=[...document.querySelectorAll('[data-tab]')];const next=event.key==='Home'?0:event.key==='End'?tabs.length-1:(index+(event.key==='ArrowRight'?1:tabs.length-1))%tabs.length;tabs[next].click();tabs[next].focus();}));

document.querySelectorAll('[data-moment]').forEach(button=>button.addEventListener('click',()=>showMoment(Number(button.dataset.moment))));
$('previous-snapshot').addEventListener('click',()=>showMoment(state.moment-1));$('next-snapshot').addEventListener('click',()=>showMoment(state.moment+1));$('play-snapshots').addEventListener('click',toggleSlideshow);$('modal-close').addEventListener('click',closeSnapshotModal);$('modal-previous').addEventListener('click',()=>showModalMoment(state.modalMoment-1));$('modal-next').addEventListener('click',()=>showModalMoment(state.modalMoment+1));$('modal-play').addEventListener('click',toggleModalPlayback);document.querySelectorAll('[data-modal-moment]').forEach(b=>b.addEventListener('click',()=>showModalMoment(Number(b.dataset.modalMoment))));$('snapshot-modal').addEventListener('close',()=>{stopModalPlayback();state.modalImageRequest++;state.modalMode=null;});$('snapshot-modal').addEventListener('click',event=>{if(event.target===$('snapshot-modal'))closeSnapshotModal();});document.addEventListener('visibilitychange',()=>{if(document.hidden){stopSlideshow();stopModalPlayback();}});

window.TacticsVisualizations?.bind({onSelect:index=>selectSpatialLayer(index),clockForSource:source=>L.eventClock(timed(source)),matchClockForSource:source=>L.matchClock(timed(source))});
document.querySelectorAll('[data-spatial-panel]').forEach(button=>button.addEventListener('click',()=>selectSpatialLayer(Number(button.dataset.spatialPanel))));
$('spatial-play').addEventListener('click',toggleSpatialPlayback);
$('spatial-select-mode').addEventListener('click',()=>window.TacticsVisualizations?.setLasso($('spatial-select-mode').getAttribute('aria-pressed')!=='true'));
$('spatial-clear-selection').addEventListener('click',()=>window.TacticsVisualizations?.clearSelection());
$('spatial-reset').addEventListener('click',()=>window.TacticsVisualizations?.resetAngle());
$('spatial-zoom-in').addEventListener('click',()=>window.TacticsVisualizations?.zoomBy(1.12));
$('spatial-zoom-out').addEventListener('click',()=>window.TacticsVisualizations?.zoomBy(.89));
$('metric-picker').addEventListener('change',()=>window.TacticsVisualizations?.selectMetric($('metric-picker').value));

async function loadIncidents(match,generation){
 const statusReady=broadcastStatusReady;
 const rows=[];let offset=0;let overview;
 try{for(let page=0;page<100;page++){overview=await request('/api/moments',{match_id:match,offset});if(generation!==state.generation)return;rows.push(...overview.moments);offset=overview.next_offset;if(offset===null)break;}
 await Promise.all([localPortraitsReady,statusReady]);
 if(generation!==state.generation)return;state.clocks=overview.candidate_clocks;state.candidateShot3D=overview.candidate_shot_3d||{};state.incidents=rows;renderIncidents();
 }catch(e){if(generation===state.generation){$('moments-summary').textContent='Match moments could not load. The transition list can still be used; reselect the match to retry.';}}
}
function portraitFor(player,team,season){
 const archive=footballData.players?.[player?.id];
 if(archive?.name===player?.name){
  const variant=archive?.variants?.[team?.id+':'+season?.season_id];
  if(variant?.jpeg)return variant;
  if(archive?.jpeg)return archive;
 }
 if(!player?.name)return null;
 const key=player.name.toLowerCase().normalize('NFKD').replace(/\p{M}+/gu,'')
  .replace(/[^\p{L}\p{N}]+/gu,' ').trim();
 const url=localPortraits[player.name]||localPortraits[key];
 return typeof url==='string'&&/^\/api\/media\/portrait\/[a-z0-9][a-z0-9_-]*\.(?:jpe?g|png|webp)$/.test(url)?{url}:null;
}
function decodeArtwork(encoded,type){
 const bytes=Uint8Array.from(atob(encoded),character=>character.charCodeAt(0));
 return createImageBitmap(new Blob([bytes],{type}));
}
function drawArtwork(mark,bitmaps,key,encoded,type,onDraw){
 if(typeof createImageBitmap!=='function')return;
 if(!bitmaps.has(key))bitmaps.set(key,decodeArtwork(encoded,type).catch(()=>null));
 bitmaps.get(key).then(bitmap=>{
  if(!bitmap)return;
  const canvas=document.createElement('canvas');
  canvas.width=bitmap.width;canvas.height=bitmap.height;
  const ctx=canvas.getContext('2d');
  if(ctx){ctx.drawImage(bitmap,0,0);mark.replaceChildren(canvas);onDraw?.();}
 });
}
function playerMark(player,photo,caption){
 const mark=element('span',undefined,'player-mark');
 const initials=element('span',player?.name?teamMonogram(player.name):'—');
 mark.append(initials);
 mark.setAttribute('aria-hidden','true');
 if(photo?.jpeg)drawArtwork(mark,portraitBitmaps,photo.source,photo.jpeg,'image/jpeg',()=>{
  mark.dataset.identity='portrait';
  if(caption)caption.textContent=photo.context||'Archive portrait';
 });
 else if(photo?.url){
  const image=element('img');
  image.alt=player.name;
  image.loading='lazy';
  image.addEventListener('load',()=>{
   mark.dataset.identity='portrait';
   initials.hidden=true;
   if(caption)caption.textContent='Local archive portrait';
  },{once:true});
  image.addEventListener('error',()=>image.remove(),{once:true});
  image.src=photo.url;
  mark.append(image);
 }
 return mark;
}
function eventStyle(m){
 if(m.categories.includes('card'))return /red|second yellow/i.test(m.title)?['red','▮']:['yellow','▮'];
 if(m.categories.includes('shootout'))return ['penalty','◎'];
 if(m.categories.includes('goal'))return ['goal','⚽︎'];
 if(m.categories.includes('penalty'))return ['penalty','◎'];
 return ['event','◇'];
}
function eventGlyph(symbol){
 const icon=element('span',symbol,'event-glyph');
 icon.setAttribute('aria-hidden','true');
 return icon;
}
function incidentBroadcastRef(m){
 return {matchId:$('matches').value,period:m.period,timestamp:m.timestamp,clock:m.clock,eventId:m.event_uuid,
  category:m.categories[0],player:m.player,team:m.team,has360:m.frame_available};
}
function incidentBroadcastLabel(moment){
 if(moment.categories.includes('goal')&&moment.categories.includes('penalty'))return 'Goal · Penalty';
 return [moment.title,moment.detail].filter(Boolean).join(' · ');
}
function showIncident(m,button){
 state.incidentId=m.event_uuid;
 document.querySelectorAll('.incident-button').forEach(row=>row.setAttribute('aria-pressed',String(row===button)));
 $('fixture-moment').textContent=[L.incidentLabel(m),m.title,m.player?.name,m.team.name].filter(Boolean).join(' · ');
 const detail=$('incident-detail');
 const [style,symbol]=eventStyle(m);detail.dataset.eventCategory=style;
 const match=state.matches.find(row=>String(row.match_id)===$('matches').value);
 const photo=portraitFor(m.player,m.team,match?.season);
 const hero=element('div',undefined,'event-hero');
 const headline=element('div',undefined,'event-headline');
 const strap=element('p',undefined,'event-strap');
 strap.append(eventGlyph(symbol),element('span',L.incidentLabel(m)));
 headline.append(strap,element('h3',m.title,'case-title'),element('p',m.player?.name||'Player name unavailable','event-player'));
 const team=element('p',undefined,'event-team');
 team.append(teamMark(m.team),element('span',m.team.name));headline.append(team);
 if(match)headline.append(element('p',competitionCaption(match),'event-competition'));
 const portrait=element('div',undefined,'event-portrait');
 const caption=element('small','Archive portrait unavailable');
 portrait.append(playerMark(m.player,photo,caption));
 portrait.append(caption);
 hero.append(portrait,headline);
 const context=element('div',undefined,'event-context');
 context.append(element('p',m.detail,'event-description'),element('p',m.clock?.label?'StatsBomb match clock · '+m.clock.label:'Source period timestamp · '+m.timestamp,'micro'));
 const controls=element('div',undefined,'event-evidence-controls');
 controls.append(element('span',m.frame_available?'360 snapshot available':'Event record only','event-availability'));
 if(m.frame_available){const view=element('button','Open this event snapshot','secondary');view.type='button';view.addEventListener('click',()=>openIncidentSnapshot(m));controls.append(view);}
 if(state.shotSceneEnabled&&m.three_d_available){const view=element('button','Open this shot in 3D','secondary shot3d-open');view.type='button';view.addEventListener('click',()=>openShot3D(Number($('matches').value),m.event_uuid));controls.append(view);}
 const broadcast=incidentBroadcastRef(m),sources=broadcastSources(broadcast);
 if(sources.clip||sources.embed)controls.append(broadcastButton('Watch real-life clip',
  ()=>openBroadcast(broadcast,'clip',incidentBroadcastLabel(m))));
 if(sources.frame)controls.append(broadcastButton('Real-life frame',
  ()=>openBroadcast(broadcast,'frame',incidentBroadcastLabel(m))));
 const source=element('details',undefined,'event-source');
 source.append(element('summary','Source and image credits'),element('p',m.event_uuid+' · event '+m.index,'source-ref'));
 if(photo?.jpeg){
  const credit=element('p',photo.credit+' · Archive photo, resized for display. ','micro');
  for(const [label,url] of [['Image source',photo.source],[photo.license,photo.terms]]){
   const link=element('a',label);link.href=url;link.target='_blank';link.rel='noopener noreferrer';credit.append(link,' ');
  }
  source.append(credit);
 }
 detail.replaceChildren(hero,context,controls,source);detail.hidden=false;detail.focus();
}
function renderIncidents(){
 const filter=$('moment-filter');
 const selected=filter.value;
 const rows=state.incidents.filter(m=>selected==='all'||m.categories.includes(selected));
 const counts={all:state.incidents.length};
 for(const moment of state.incidents){
  for(const category of moment.categories)counts[category]=(counts[category]||0)+1;
 }
 for(const option of filter.options){
  const label=option.dataset.label??option.textContent.trim();
  option.dataset.label=label;
  option.textContent=state.incidents.length?`${label} (${counts[option.value]||0})`:label;
 }
 if(state.incidentId){state.incidentId=null;$('fixture-moment').textContent='';}
 if(rows.length)$('moments-summary').textContent=`${rows.length} recorded moment${rows.length===1?'':'s'} shown.`;
 else if(state.incidents.length)$('moments-summary').textContent='No recorded moments in this category.';
 else $('moments-summary').textContent=$('matches').value?'No recorded moments loaded for this match.':'Choose a match to see its event timeline.';
 $('incident-detail').hidden=true;$('incident-detail').replaceChildren();
 const match=state.matches.find(row=>String(row.match_id)===$('matches').value);
 const buttons=rows.map(m=>{
  const button=element('button',undefined,'incident-button');button.type='button';button.setAttribute('aria-pressed','false');
  const [style,symbol]=eventStyle(m);button.dataset.eventCategory=style;button.dataset.eventId=m.event_uuid;
  const time=element('span',undefined,'incident-clock');time.append(eventGlyph(symbol),element('b',L.incidentLabel(m)));
  const identity=element('span',undefined,'incident-identity');
  const team=element('small',undefined,'incident-team');team.append(teamMark(m.team),element('span',m.team.name));
  identity.append(element('b',m.title),element('span',m.player?.name||'Player name unavailable','incident-player'),team);
  button.append(time,playerMark(m.player,portraitFor(m.player,m.team,match?.season)),identity);
  if(m.frame_available)button.append(element('span','360','incident-evidence'));
  button.addEventListener('click',()=>showIncident(m,button));
  const row=element('div',undefined,'incident-row');
  row.append(button);
  const ref=incidentBroadcastRef(m),sources=broadcastSources(ref);
  if(sources.clip||sources.embed){
   const preview=broadcastButton('▶',()=>openBroadcast(ref,'clip',incidentBroadcastLabel(m)),'secondary incident-broadcast');
   preview.dataset.eventId=m.event_uuid;
   preview.setAttribute('aria-label','Watch real-life clip · '+m.title+' · '+L.incidentLabel(m));
   row.append(preview);
  }
  return row;
 });
 $('moments-list').replaceChildren(...buttons);
 $('moments-list').scrollTop=0;
}

$('moment-filter').addEventListener('change',renderIncidents);
$('playback-speed').addEventListener('change',()=>{const playing=Boolean(state.modalTimer);stopModalPlayback();if(playing)toggleModalPlayback();});

$('shot3d-close').addEventListener('click',closeShot3D);
$('shot3d-modal').addEventListener('close',()=>{shotScene.generation++;shotScene.data=null;});
$('shot3d-reset').addEventListener('click',()=>{shotScene.yaw=-.43;shotScene.elevation=.58;shotScene.zoom=1;drawShotScene();});
for(const [id,turn,scale] of [['left',-.16,1],['right',.16,1],['out',0,.9],['in',0,1.1]]){
 $('shot3d-'+id).addEventListener('click',()=>{shotScene.yaw+=turn;shotScene.zoom=Math.max(.65,Math.min(2.5,shotScene.zoom*scale));drawShotScene();});
}
$('shot3d-canvas').addEventListener('pointerdown',event=>{shotScene.drag={x:event.clientX,y:event.clientY};$('shot3d-canvas').setPointerCapture(event.pointerId);});
$('shot3d-canvas').addEventListener('pointermove',event=>{if(!shotScene.drag)return;const dx=event.clientX-shotScene.drag.x,dy=event.clientY-shotScene.drag.y;shotScene.drag={x:event.clientX,y:event.clientY};shotScene.yaw+=dx*.006;shotScene.elevation=Math.max(.2,Math.min(1.2,shotScene.elevation+dy*.004));drawShotScene();});
$('shot3d-canvas').addEventListener('pointerup',()=>shotScene.drag=null);
$('shot3d-canvas').addEventListener('pointercancel',()=>shotScene.drag=null);
$('shot3d-canvas').addEventListener('wheel',event=>{event.preventDefault();shotScene.zoom=Math.max(.65,Math.min(2.5,shotScene.zoom*(event.deltaY<0?1.08:.93)));drawShotScene();},{passive:false});
new ResizeObserver(drawShotScene).observe($('shot3d-canvas'));
document.addEventListener('visibilitychange',()=>{if(document.hidden)shotScene.drag=null;});

const teamKit=team=>team.name.toLowerCase().replaceAll(' ','-');

const matchStats=(()=>{
 const charts=window.MatchStatsCharts;
 const panel=$('hub-stats'),header=$('stats-header'),content=$('stats-content'),tabs=$('stats-tabs');
 const cache=new Map();
 let active=false,current=null,section='summary',revision=0;
 const number=(value,key='')=>value==null?'—':key==='xg'||key==='non_penalty_xg'?value.toFixed(2):
  key.endsWith('_pct')?value.toFixed(1)+'%':String(value);
 const kit=teamKit;
 const summaryRows=[
  ['Possession','possession_pct'],['Shots','shots'],['Shots on target','shots_on_target'],['Expected goals','xg'],
  ['Passes','passes_attempted'],['Tackles','tackles_attempted'],['Tackles won','tackles_won'],
  ['Interceptions','interceptions'],['Saves','saves'],['Clearances','clearances'],['Fouls committed','fouls_committed'],
  ['Offsides','offsides'],['Corners','corners'],['Free kicks','free_kicks'],['Yellow cards','yellow_cards'],['Red cards','red_cards']
 ];
 const shootingRows=[
  ['Shots','shots'],['On target','shots_on_target'],['Off target','off_target'],['Woodwork','woodwork'],
  ['Blocked','blocked_shots'],['Saved off target','saved_off_target'],
  ['Shot accuracy','shot_accuracy_pct'],['Goals','goals'],['Penalty goals','penalty_goals'],
  ['Expected goals','xg'],['Non-penalty xG','non_penalty_xg']
 ];
 const passingRows=[
  ['Passes','passes_attempted'],['Completed','passes_completed'],['Incomplete or intercepted','passes_incomplete'],
  ['Offside passes','offside_passes'],['Key passes','key_passes'],['Assists','assists'],
  ['Crosses attempted','crosses_attempted'],['Crosses completed','crosses_completed'],
  ['Through balls','through_balls'],['Passes under pressure','passes_under_pressure']
 ];
 const defendingRows=[
  ['Tackles attempted','tackles_attempted'],['Tackles won','tackles_won'],['Tackle win rate','tackle_win_pct'],
  ['Interceptions','interceptions'],['Clearances','clearances'],['Blocks','blocks'],['Ball recoveries','ball_recoveries'],
  ['Counterpress actions','counterpress_actions'],['Dribbled past','dribbled_past'],['Fouls committed','fouls_committed'],
  ['Penalties conceded','penalties_conceded'],['Yellow cards','yellow_cards'],['Red cards','red_cards']
 ];
 const keeperRows=[
  ['Shots faced','shots_faced'],['Shots on target faced','on_target_faced'],['Saves','saves'],['Save rate','save_pct'],
  ['Goals conceded','goals_conceded'],['Punches','punches'],['Claims','claims'],
  ['Keeper sweeper actions','sweeper_actions'],['Smothers','smothers'],['Penalty saves','penalty_saves']
 ].map(([label,key])=>[label,key,team=>team.goalkeeper[key]]);
 const shootoutRows=[
  ['Attempts','attempts'],['Goals','goals'],['Saves','saves']
 ].map(([label,key])=>[label,key,team=>team.shootout[key]]);

 function teamLabel(team){
  const label=element('span',undefined,'stats-team-label');
  label.append(teamMark(team),element('span',team.name));
  return label;
 }
 function card(title){
  const node=element('section',undefined,'stats-card');
  node.append(element('h3',title));
  return node;
 }
 function grid(...children){
  const node=element('div',undefined,'stats-grid');
  node.append(...children);
  return node;
 }
 function compare(title,rows){
  const node=card(title),teams=current.teams;
  const labels=element('div',undefined,'stats-compare-teams');
  labels.append(...teams.map(teamLabel));
  node.append(labels);
  for(const [label,key,read] of rows){
   const values=teams.map(team=>read?read(team):team[key]);
   const row=element('div',undefined,'stats-compare-row');
   const left=element('strong',number(values[0],key),values[0]>values[1]&&values[1]!==null?'stats-win':'');
   const right=element('strong',number(values[1],key),values[1]>values[0]&&values[0]!==null?'stats-win':'');
   row.append(left,element('span',label),right,charts.comparison(values,teams.map(kit)));
   node.append(row);
  }
  return node;
 }
 function breakdown(title,key,order=[]){
  const names=[...new Set([...order,...current.teams.flatMap(team=>Object.keys(team[key]))])];
  return compare(title,names.map(name=>[name,key,team=>team[key][name]||0]));
 }
 function rings(team,metrics){
  const node=card(team.name);
  node.dataset.kit=kit(team);
  const items=element('div',undefined,'stats-rings');
  for(const [label,key] of metrics){
   const ring=element('figure',undefined,'stats-ring-item');
   ring.append(charts.ring(team[key],label,{display:number(team[key],key)}),element('figcaption',label));
   items.append(ring);
  }
  node.append(items);
  return node;
 }
 function pitchCards(draw,title,prompt){
  return grid(...current.teams.map(team=>{
   const node=card(team.name+' · '+title);
   node.dataset.kit=kit(team);
   const detail=element('p',prompt,'stats-detail');
   detail.setAttribute('aria-live','polite');
   node.append(draw(team,label=>{detail.textContent=label;}),detail);
   return node;
  }));
 }
 function playerIdentity(player){
  const match=selectedMatch();
  const id={id:player.player_id,name:player.player};
  return playerMark(id,portraitFor(id,{id:player.team_id},match.season));
 }
 function spotlight(player,title,compact=false){
  const node=card(title);
  if(!player)return node;
  node.classList.add('stats-spotlight');
  if(compact)node.classList.add('stats-spotlight-compact');
  const row=element('div',undefined,'stats-player-row');
  const info=element('div',undefined,'stats-player-info');
  info.append(element('strong',player.player),element('p',[player.team,player.position,
   player.jersey_number==null?'':'#'+player.jersey_number].filter(Boolean).join(' · ')));
  if(player.club)info.append(element('p',player.club,'stats-player-club'));
  const badge=compact?element('strong',player.impact_score.toFixed(1),'stats-score-badge'):
   charts.ring(player.impact_score,'StatsBomb Event Impact Score',{max:10,display:player.impact_score.toFixed(1),highlight:true});
  row.append(playerIdentity(player),info,badge);
  const highlights=element('ul',undefined,'stats-chips');
  highlights.append(...player.highlights.map(label=>element('li',label)));
  node.append(row,highlights);
  if(compact){
   const button=element('button','See Leaders & Impact','stats-link');
   button.type='button';
   button.addEventListener('click',()=>{
    selectSection('leaders');
    $('stats-tab-leaders').focus();
   });
   node.append(button);
  }
  return node;
 }
 function eventSummary(){
  const node=card('Match events');
  const totals=element('ul',undefined,'stats-chips');
  for(const [category,total] of Object.entries(current.event_counts))totals.append(element('li',total+' '+category.toLowerCase()));
  const details=element('details');
  details.append(element('summary','View event timeline'));
  const list=element('ol',undefined,'stats-chips stats-timeline');
  const incidents=new Map(state.incidents.map(moment=>[moment.event_uuid,moment]));
  for(const row of current.timeline){
   const labels=row.detail==='Own goal'?'Own goal against '+row.team:row.categories.join(' / ');
   const item=element('li',[row.clock,labels,row.player||row.team,row.detail==='Saved to post'?row.detail:''].filter(Boolean).join(' · '));
   const moment=incidents.get(row.event_id);
   if(moment){
    const ref=incidentBroadcastRef(moment),sources=broadcastSources(ref);
    if(sources.clip||sources.embed) {
     const play=broadcastButton('▶',()=>openBroadcast(ref,'clip',incidentBroadcastLabel(moment)),
      'broadcast-pill stats-broadcast-trigger');
     play.setAttribute('aria-label','Watch real-life clip · '+moment.title+' · '+theaterClock(ref));
     item.append(play);
    }
   }
   list.append(item);
  }
  if(list.children.length)details.append(list);
  else details.append(element('p','No events in these categories.'));
  node.append(totals,details);
  return node;
 }
 function shootout(){
  if(!current.shootout_timeline.length)return null;
  const node=compare('Penalty shootout',shootoutRows);
  const list=element('ol',undefined,'stats-chips stats-timeline');
  for(const kick of current.shootout_timeline){
   list.append(element('li',[kick.player,kick.team,kick.outcome].filter(Boolean).join(' · ')));
  }
  node.append(list);
  return node;
 }
 function summary(){
  const metrics=[['Dribble success','dribble_success_pct'],['Shot accuracy','shot_accuracy_pct'],['Pass accuracy','pass_accuracy_pct']];
  const [home,away]=current.teams;
  const columns=element('div',undefined,'stats-summary-grid');
  columns.append(rings(home,metrics),compare('Team comparison',summaryRows),rings(away,metrics));
  return [columns,element('p',current.source.possession_basis,'stats-note'),
   spotlight(current.impact_leader,'Match Impact Leader',true),eventSummary(),shootout()].filter(Boolean);
 }
 function shooting(){
  return [pitchCards(charts.shotMap,'Shot map','Gold goals · cyan saves · marker size shows xG. Hover or focus a shot for details.'),
   grid(compare('Shooting breakdown',shootingRows),compare('Shot distance',[['Inside the box','inside_box'],['Outside the box','outside_box']])),
   grid(breakdown('Shot types','shot_types',['Open Play','Free Kick','Penalty','Corner']),
    breakdown('Body parts','body_parts',['Right Foot','Left Foot','Head','Other'])),
   breakdown('Shot techniques','shot_techniques'),shootout()].filter(Boolean);
 }
 function passing(){
  return [grid(...current.teams.map(team=>rings(team,[['Pass accuracy','pass_accuracy_pct']]))),
   pitchCards(charts.passNetwork,'Passing distribution','Hover or focus a player to see their completed passes.'),
   element('p',current.source.network_basis,'stats-note'),
   grid(compare('Passing breakdown',passingRows),
    breakdown('Pass heights','pass_heights',['Ground Pass','Low Pass','High Pass'])),
   grid(breakdown('Set-piece passes','set_piece_passes',['Corner','Free Kick','Throw-in']),
    breakdown('Pass outcomes','pass_outcomes'))];
 }
 function defending(){
  const goalkeeper=compare('Goalkeeping',keeperRows);
  goalkeeper.append(element('p',current.source.save_pct_basis,'stats-note'));
  return [grid(compare('Defending breakdown',defendingRows),goalkeeper),shootout()].filter(Boolean);
 }
 function leaders(){
  const cards=current.category_leaders.map(player=>{
   const node=card(player.category);
   const row=element('div',undefined,'stats-player-row');
   const info=element('div',undefined,'stats-player-info');
   info.append(element('strong',player.player),element('p',player.team));
   row.append(playerIdentity(player),info);
   node.append(row,element('strong',player.value_label,'stats-leader-value'),element('p',player.detail_label,'stats-detail'));
   return node;
  });
  const categoryGrid=element('div',undefined,'stats-leaders-grid');
  categoryGrid.append(...cards);
  const impact=[spotlight(current.impact_leader,'Match Impact Leader')];
  if(current.opposing_impact_leader)impact.push(spotlight(current.opposing_impact_leader,'Opposing Team Leader'));
  return [grid(...impact),element('p',current.score_note,'stats-note'),categoryGrid];
 }
 const sections={
  summary:['Summary',summary],shooting:['Shooting',shooting],passing:['Passing',passing],
  defending:['Defending',defending],leaders:['Leaders & Impact',leaders]
 };
 function selectSection(next){
  section=next;
  for(const button of tabs.children){
   const selected=button.dataset.statsSection===section;
   button.setAttribute('aria-selected',String(selected));
   button.tabIndex=selected?0:-1;
  }
  if(current){
   const view=element('div');
   view.id='stats-view';
   view.setAttribute('role','tabpanel');
   view.setAttribute('aria-labelledby','stats-tab-'+section);
   view.append(...sections[section][1]());
   content.replaceChildren(view);
  }
 }
 for(const [id,[label]] of Object.entries(sections)){
  const button=element('button',label);
  button.type='button';
  button.id='stats-tab-'+id;
  button.dataset.statsSection=id;
  button.setAttribute('role','tab');
  button.setAttribute('aria-controls','stats-view');
  button.addEventListener('click',()=>selectSection(id));
  tabs.append(button);
 }
 function renderHeader(match){
  const title=element('h2','Match Stats');
  const stage=element('p',[match?.stage?.name,'FIFA World Cup Qatar 2022'].filter(Boolean).join(' · '),'stats-stage');
  header.replaceChildren(title,stage);
  if(!match)return;
  const board=element('div',undefined,'stats-scoreline');
  board.append(teamLabel(match.home_team),element('strong',current?current.score.join(' – '):'vs'),teamLabel(match.away_team));
  header.append(board);
  if(current){
   const score=current.teams.map(team=>team.shootout?.goals);
   const detail=score[0]===undefined?current.regulation_minutes+' minutes':
    current.regulation_minutes+' minutes · Penalty shootout '+score.join(' – ');
   header.append(element('p',detail,'stats-stage'));
  }
 }
 function status(message){
  const node=element('p',message,'stats-status');
  node.setAttribute('role','status');
  content.replaceChildren(node);
  return node;
 }
 async function refresh(){
  if(!active)return;
  const version=++revision,match=selectedMatch();
  current=null;
  tabs.hidden=true;
  renderHeader(match);
  if(!match){status('Choose a match in the Match Desk to see its statistics.');return;}
  status('Loading StatsBomb match statistics…');
  const id=match.match_id;
  if(!cache.has(id)){
   cache.set(id,request('/api/matches/'+id+'/stats').catch(error=>{
    cache.delete(id);
    throw error;
   }));
  }
  try{
   const [stats]=await Promise.all([cache.get(id),localPortraitsReady,
    broadcastStatusReady.then(()=>broadcastStatus?.available===true?incidentsReady:null)]);
   if(version!==revision||!active)return;
   current=stats;
   renderHeader(match);
   tabs.hidden=false;
   selectSection(section);
  }catch{
   if(version!==revision||!active)return;
   const message=status('Match statistics could not load.');
   const retry=element('button','Retry','stats-link');
   retry.type='button';
   retry.addEventListener('click',refresh);
   message.after(retry);
  }
 }
 const hubTabs=$('match-hub-tabs');
 hubTabs.addEventListener('click',event=>{
  const tab=event.target.closest('[role=tab]');
  if(!tab)return;
  active=tab.id==='hub-tab-stats';
  for(const button of hubTabs.children){
   button.setAttribute('aria-selected',String(button===tab));
   button.tabIndex=button===tab?0:-1;
   $(button.getAttribute('aria-controls')).hidden=button!==tab;
  }
  $('match-hub-workspace').classList.toggle('match-hub-dashboard-active',tab.id!=='hub-tab-analyst');
  if(active)refresh();
  if(tab.id==='hub-tab-lineups')matchLineups.refresh();
 });
 for(const tabList of [hubTabs,tabs])tabList.addEventListener('keydown',event=>{
  if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
  const buttons=[...tabList.children],position=buttons.indexOf(event.target);
  if(position<0)return;
  event.preventDefault();
  const index=event.key==='Home'?0:event.key==='End'?buttons.length-1:
   (position+(event.key==='ArrowRight'?1:-1)+buttons.length)%buttons.length;
  buttons[index].click();
  buttons[index].focus();
 });
 selectSection(section);
 return {refresh};
})();

const matchLineups=(()=>{
 const panel=$('hub-lineups'),charts=window.MatchStatsCharts;
 const sections={summary:'Role Summary',shooting:'Shooting',passing:'Passing',defending:'Defending',goalkeeping:'Goalkeeping'};
 const layers={touches:'Action Heat Map',shots:'Shots',key_passes:'Key Passes',defensive_actions:'Defensive Actions'};
 const labels={xg:'xG',non_penalty_xg:'Non-penalty xG',on_target_faced:'Shots on target faced',
  off_target:'Shots off target',woodwork:'Shots off woodwork',passes_incomplete:'Incomplete or intercepted passes',
  passes_other_unsuccessful:'Other unsuccessful passes',
  passes_under_pressure:'Pressure passes attempted',passes_under_pressure_completed:'Pressure passes completed',
  saves:'Saves',save_pct:'Save rate',sweeper_actions:'Keeper sweeper actions',shootout_conceded:'Shootout goals conceded',
  dribble_success_pct:'Dribble success',tackle_success_pct:'Tackle success',pass_accuracy_pct:'Pass accuracy',
  shot_accuracy_pct:'Shot accuracy',techniques:'Shot technique',body_parts:'Shot body part'};
 const cache=new Map();
 let shown=null,revision=0;
 const labelFor=key=>labels[key]||key[0].toUpperCase()+key.slice(1).replaceAll('_',' ');
 const format=(value,key)=>value==null?'—':key.endsWith('_pct')?value.toFixed(1)+'%':
  key==='xg'||key==='non_penalty_xg'?value.toFixed(2):String(value);
 function button(label,cls,action){
  const node=element('button',label,cls);
  node.type='button';
  node.addEventListener('click',action);
  return node;
 }
 function badges(player,{formation=false}={}){
  const node=element('span',undefined,'lineup-badges');
  const chip=(value,label)=>{const tag=element('span',value);tag.title=label;tag.setAttribute('aria-label',label);node.append(tag);};
  if(player.goals)chip('⚽'+(player.goals>1?player.goals:''),player.goals+' goals');
  if(!formation&&player.assists)chip(player.assists+' A',player.assists+' assists');
  if(player.yellow_cards)chip('🟨'+(player.yellow_cards>1?player.yellow_cards:''),player.yellow_cards+' yellow cards');
  if(player.red_cards)chip('🟥'+(player.red_cards>1?player.red_cards:''),player.red_cards+' red cards');
  if(formation&&player.subbed_out_minute!=null)chip('↓'+player.subbed_out_minute+'′',
   'Substituted off at '+player.subbed_out_minute+' minutes');
  return node;
 }
 function render(data,match){
  shown=data.match_id;
  const roster=new Map(data.teams.flatMap(team=>[...team.starters,...team.substitutes]
   .map(player=>[player.player_id,{player,team}])));
  const stage=element('div',undefined,'lineup-stage');
  const inspector=element('section',undefined,'lineup-inspector');
  const hero=element('div',undefined,'lineup-hero');
  const quick=element('div',undefined,'lineup-quick');
  quick.setAttribute('role','group');
  quick.setAttribute('aria-label','Switch player within this squad');
  const body=element('div',undefined,'lineup-detail-grid');
  const references=element('details',undefined,'lineup-source');
  references.append(element('summary','How these figures are calculated'),
   element('p',data.score_note),element('p',data.minutes_note),element('p',data.pitch_note),
   element('p',data.source.save_pct_basis),
   element('p','Source: '+data.source.name+' · '+data.source.revision));
  inspector.append(hero,quick,body,references);

  let selected,section='summary',layer='touches';
  function picker(player,label,cls){
   const node=button(label,cls,()=>select(player.player_id));
   node.dataset.lineupPlayer=player.player_id;
   node.setAttribute('aria-pressed','false');
   node.title=[player.full_name,player.club].filter(Boolean).join(' · ');
   return node;
  }
  for(const team of data.teams){
   const squad=element('section',undefined,'lineup-squad');
   squad.dataset.kit=teamKit(team);
   const banner=element('header',undefined,'lineup-team');
   const heading=element('h3',team.name);
   banner.append(teamMark(team),heading,element('span',team.formation,'lineup-formation'));
   if(team.managers.length)banner.append(element('p','Coach · '+team.managers.join(', ')));
   const field=element('div',undefined,'lineup-field');
   field.setAttribute('aria-label',team.name+' Starting XI');
   field.append(charts.lineupPitch());
   for(const player of team.starters){
    const mark=picker(player,undefined,'lineup-starter');
    mark.dataset.role=player.role_group;
    mark.style.setProperty('--slot-x',100*player.pitch_x+'%');
    mark.style.setProperty('--slot-y',100*player.pitch_y+'%');
    mark.setAttribute('aria-label','#'+player.jersey_number+' '+player.full_name+' · '+player.position_name);
    mark.append(charts.jersey(player.jersey_number),element('b',player.short_name,'lineup-nameplate'),
     badges(player,{formation:true}));
    field.append(mark);
   }
   const bench=element('details',undefined,'lineup-bench');
   bench.open=true;
   bench.append(element('summary','Substitutes · '+team.substitutes.filter(player=>player.used).length+' used'));
   const list=element('div',undefined,'lineup-bench-list');
   for(const player of team.substitutes){
    const row=picker(player,undefined,'lineup-sub');
    row.dataset.used=String(player.used);
    const status=player.used?'↑ '+player.subbed_in_minute+'′':'Unused';
    row.append(element('b',player.jersey_number),element('span',player.short_name),badges(player),element('strong',status));
    list.append(row);
   }
   bench.append(list);
   squad.append(banner,field,bench);
   stage.append(squad);
  }
  panel.replaceChildren(stage,element('p','Jersey illustrations use tournament team colors and contrasting keeper colors.','lineup-kit-note'),
   inspector);
  function controls(values,current,onChoose,ariaLabel){
   const group=element('div',undefined,'lineup-controls');
   group.setAttribute('role','group');
   group.setAttribute('aria-label',ariaLabel);
   for(const [key,label] of Object.entries(values)){
    const node=button(label,'lineup-pill',()=>{
     for(const sibling of group.children)sibling.setAttribute('aria-pressed',String(sibling===node));
     onChoose(key);
    });
    node.setAttribute('aria-pressed',String(key===current));
    group.append(node);
   }
   return group;
  }
  function details(player){
   if(!player.used){
    body.replaceChildren(element('p','Unused substitute — did not enter the match','lineup-empty'));
    return;
   }
   const stats=element('section',undefined,'lineup-detail');
   const statsView=element('div',undefined,'lineup-stat-grid');
   function renderStats(){
    const content=section==='summary'?[
     ...player.role_highlights.map(item=>[item.label,Object.entries(item.stats).map(([key,value])=>format(value,key)).join(' · ')]),
     ['Passing · dribbling · tackling accuracy',['pass_accuracy_pct','dribble_success_pct','tackle_success_pct']
      .map(key=>format(player.summary[key],key)).join(' · ')]
    ]:Object.entries(player[section]).map(([key,value])=>[labelFor(key),
     value!==null&&typeof value==='object'?Object.entries(value).map(([name,count])=>name+' '+count).join(' · ')||'—':
      format(value,key)]);
    statsView.replaceChildren(...content.map(([label,value])=>{
     const tile=element('div',undefined,'lineup-stat');
     tile.append(element('span',label),element('strong',value));
     return tile;
    }));
   }
   stats.append(controls(sections,section,key=>{section=key;renderStats();},'Player statistics'),statsView);
   renderStats();
   const map=element('section',undefined,'lineup-detail');
   const mapView=element('div');
   const tooltip=element('p',undefined,'lineup-tooltip');
   tooltip.setAttribute('aria-live','polite');
   function renderMap(){
    const actions=player.pitch_map[layer];
    tooltip.textContent=actions.length?'Hover or focus a marker for details.':'No recorded actions in this layer.';
    mapView.replaceChildren(charts.playerPitch(player,layer,text=>{tooltip.textContent=text;}));
   }
   map.append(element('h3','Player Pitch Map'),controls(layers,layer,key=>{layer=key;renderMap();},'Pitch map layers'),
    mapView,tooltip);
   renderMap();
   body.replaceChildren(stats,map);
  }
  function select(id){
   const entry=roster.get(id);
   if(!entry)return;
   const {player,team}=entry;
   if(selected!==id){section='summary';layer='touches';}
   const changedSquad=roster.get(selected)?.team!==team;
   selected=id;
   if(changedSquad){
    quick.replaceChildren(...[...team.starters,...team.substitutes].map(row=>
     picker(row,'#'+row.jersey_number+' '+row.short_name,'lineup-pill')));
    quick.scrollLeft=0;
   }
   for(const node of panel.querySelectorAll('[data-lineup-player]')){
    node.setAttribute('aria-pressed',String(Number(node.dataset.lineupPlayer)===id));
   }
   const identity={id,name:player.full_name};
   const portrait=playerMark(identity,portraitFor(identity,team,match.season));
   portrait.classList.add('lineup-portrait');
   const title=element('div',undefined,'lineup-player-title');
   const nation=element('div',undefined,'lineup-player-nation');
   nation.append(teamMark(team),element('span',team.name));
   if(player.club)nation.append(element('span','· '+player.club,'lineup-player-club'));
   if(player.role_group)nation.append(element('span','·'),element('b',player.role_group,'lineup-role'));
   const meta=element('p',[player.position_name,
    player.used?(player.minutes_played?player.minutes_played+'′ played':'Under 1′ on regulation clock'):null]
    .filter(Boolean).join(' · '));
   if(player.used&&player.observed_seconds_played!=null){
    const seconds=Math.floor(player.observed_seconds_played);
    const recorded=Math.floor(seconds/60)+' min '+seconds%60+' s recorded';
    if(player.minutes_played===0)meta.append(' · '+recorded);
    meta.title=recorded+', including added time';
   }
   title.append(nation,element('h2','#'+player.jersey_number+' '+player.full_name),meta,badges(player));
   hero.replaceChildren(portrait,title);
   if(player.used){
    const score=element('figure',undefined,'stats-ring-item');
    score.append(charts.ring(player.impact_score,'StatsBomb Event Impact Score',
     {max:10,display:player.impact_score.toFixed(1),highlight:true}),element('figcaption','Event Impact Score'));
    hero.append(score);
   }
   const playerName=player.short_name||player.full_name;
   inspector.querySelector('.lineup-broadcast-reel')?.remove();
   const chips=[];
   for(const moment of player.broadcast_moments||[]){
    const ref={matchId:match.match_id,period:moment.period,timestamp:moment.timestamp,clock:moment.clock,
     eventId:moment.event_id,category:moment.category,player:identity,team,has360:moment.has_360};
    const sources=broadcastSources(ref);
    if(!sources.clip&&!sources.embed)continue;
    const clock=ref.clock?.label||L.eventClock(ref);
    const chip=broadcastButton('▶ '+clock+' '+moment.label,()=>openBroadcast(ref,'clip',moment.label),
     'broadcast-pill lineup-broadcast-chip');
    chip.dataset.eventId=moment.event_id;
    chips.push(chip);
   }
   if(chips.length){
    const reel=element('section',undefined,'lineup-broadcast-reel');
    const title=element('h3',`Watch ${playerName}'s Broadcast Moments`);
    const strip=element('div',undefined,'lineup-broadcast-strip');
    strip.append(...chips);
    reel.append(title,strip);
    hero.after(reel);
   }
   hero.append(button('Ask TacticsCopilot about '+playerName,'lineup-ask',()=>{
    $('hub-tab-analyst').click();
    $('candidates').value='';
    selectCandidate();
    const question=$('question');
    question.value=L.playerQuestion(player);
    question.dispatchEvent(new Event('input',{bubbles:true}));
    question.closest('.question-block').scrollIntoView({behavior:'smooth',block:'start'});
    question.focus({preventScroll:true});
   }));
   details(player);
  }
  select(roster.has(data.impact_leader_id)?data.impact_leader_id:data.teams[0]?.starters[0]?.player_id);
 }
 async function refresh(reload=false){
  const match=selectedMatch();
  if(panel.hidden){
   if(reload||shown!==match?.match_id){shown=null;panel.replaceChildren();}
   return;
  }
  const version=++revision;
  if(!match){shown=null;panel.replaceChildren(element('p','Choose a match to see the lineups.','lineup-empty'));return;}
  const id=match.match_id;
  if(id===shown&&!reload)return;
  shown=null;
  const status=element('p','Loading starting lineups…','lineup-empty');
  status.setAttribute('role','status');
  panel.replaceChildren(status);
  try{
   if(!cache.has(id)){
    cache.set(id,fetch('/api/matches/'+id+'/lineups').then(response=>{
     if(!response.ok)throw new Error('Lineups unavailable');
     return response.json();
    }).catch(error=>{cache.delete(id);throw error;}));
   }
   const [data]=await Promise.all([cache.get(id),localPortraitsReady,broadcastStatusReady]);
   if(version===revision&&!panel.hidden&&selectedMatch()?.match_id===id)render(data,match);
  }catch{
   if(version!==revision||panel.hidden)return;
   status.textContent='The lineups could not load.';
   status.append(button('Retry','lineup-pill',refresh));
  }
 }
 return {refresh};
})();
