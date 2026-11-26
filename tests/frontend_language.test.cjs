'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const L=require('../src/tacticscopilot/web_assets/language.js');
const assets=path.join(__dirname,'../src/tacticscopilot/web_assets');
const appSource=fs.readFileSync(path.join(assets,'app.js'),'utf8');

test('pressure true, false, missing and unknown stay different',()=>{
 assert.equal(L.pressure('RECORDED_TRUE'),'Marked as under pressure in the data');
 assert.match(L.pressure('RECORDED_FALSE'),/does not prove there was no pressure/);
 assert.match(L.pressure('NOT_RECORDED'),/not recorded/);
 assert.equal(L.pressure(null),'Pressure information is unavailable.');
});
test('half names and timestamps are understandable, including an hour of source time',()=>{
 assert.equal(L.period(1),'First half');assert.equal(L.period(2),'Second half');
 assert.equal(L.clock('00:16:57.000'),'16:57');assert.equal(L.clock('01:01:02.000'),'61:02');
 assert.equal(L.clock(null),'Time unavailable');
});
test('sequence labels omit database indices; actual duration uses original timestamps',()=>{
 const c={panels:{T0:{period:1,timestamp:'00:16:57.000',index:636},T2:{period:1,timestamp:'00:17:04.500',index:641}}};
 assert.equal(L.sequence(c,0),'Sequence 1 · First half, 16:57–17:04');assert.equal(L.duration(c),7.5);
 c.panels.T2.period=2;assert.equal(L.duration(c),null);
});
test('plain-language display does not alter values or the original model string',()=>{
 const raw='T0 records a Pass with RECORDED_TRUE pressure. T2 records a Ball Receipt* with NOT_RECORDED pressure. Distance 1.9481340975847372 StatsBomb_coordinate_units.';
 const display=L.plainDraft(raw);
 assert.doesNotMatch(display,/\bT[012]\b|RECORDED_TRUE|NOT_RECORDED|Ball Receipt\*/);
 assert.match(display,/1\.9481340975847372 pitch-map units/);
 assert.match(display,/no pressure information recorded/);
 assert.match(raw,/RECORDED_TRUE/);assert.equal(L.plainDraft(null),'');
});
test('false and missing flags are not rewritten as physical pressure absence',()=>{
 assert.match(L.plainDraft('Pass with RECORDED_FALSE pressure.'),/does not prove there was no pressure/);
 assert.match(L.plainDraft('NOT_RECORDED'),/unknown/);
 assert.match(L.plainDraft('t0 cohort'),/start snapshot.*visible group/i);
 assert.equal(L.panel('T1'),'Middle');assert.equal(L.action('Ball Receipt*'),'Receiving the ball');
});

test('recorded match clock is separate from half clock; shootout stays separate',()=>{
 const ref={period:2,timestamp:'00:02:43.564',clock:{label:'47:43'}};
 assert.equal(L.eventClock(ref),'47:43');assert.equal(L.timeLabel(ref),'Second half · 47:43 match clock');
 assert.equal(L.timeLabel({...ref,clock:{label:null}}),'Second half · 47:43 match clock');
 assert.equal(L.period(5),'Penalty shootout');
 assert.equal(L.timeLabel({period:5,timestamp:'00:02:43.564'}),'Penalty shootout · 02:43 into this period');
 const c={panels:{T0:ref,T2:{period:2,timestamp:'00:02:55.686',clock:{label:'47:55'}}}};
 assert.equal(L.sequence(c,1),'Sequence 2 · Second half, 47:43–47:55');
 assert.ok(Math.abs(L.duration(c)-12.122)<1e-10);
});

test('published goal minutes are explicitly derived, including stoppage and extra time',()=>{
 assert.equal(L.reportedMinute({period:1,clock:{label:'09:31',minute:9,second:31}}),'10′');
 assert.equal(L.reportedMinute({period:1,clock:{label:'45:36',minute:45,second:36}}),'45+1′');
 assert.equal(L.reportedMinute({period:4,clock:{label:'107:58',minute:107,second:58}}),'108′');
 assert.equal(L.reportedMinute({period:5,clock:{label:null,minute:121,second:2}}),null);
});

test('AI focus labels preserve the actual routing choice instead of silently replacing it',()=>{
 assert.equal(L.intent('carry'),'recorded ball-carry actions');
 assert.equal(L.intent('pressure'),'recorded pressure information');
 assert.equal(L.intent('abstain'),'unclear request');assert.equal(L.intent('unrecognized'),'unavailable focus');
});

test('frontend copy uses direct status labels and omits the flagged slogans',()=>{
 for(const asset of ['app.js','language.js']){
  const source=fs.readFileSync(path.join(assets,asset),'utf8');
  assert.doesNotMatch(source,/Read the game\.|A source in\.|Choose a match\. Explore what the data captured\./);
 }
 assert.ok(appSource.includes('NO ANALYSIS YET')&&appSource.includes('Analysis complete.'));
});

test('snapshot clock shows match time and stoppage without mutating period-relative source',()=>{
 const examples=[
  [1,'00:00:00.000','00:00'],
  [1,'00:47:14.836','45+2:14'],
  [2,'00:07:14.123','52:14'],
  [2,'00:48:05.000','90+3:05'],
  [3,'00:00:00.000','90:00'],
  [3,'00:17:11.777','105+2:11'],
  [4,'00:00:00.000','105:00'],
  [4,'00:15:00.000','120:00'],
  [4,'00:16:09.999','120+1:09']
 ];
 for(const [period,timestamp,label] of examples){
  const ref=Object.freeze({period,timestamp});
  assert.equal(L.eventClock(ref),label);
  assert.deepEqual(ref,{period,timestamp});
 }
 const ref={period:4,timestamp:'00:01:02.500',clock:{minute:106,second:3,label:'106:03'}};
 assert.equal(L.eventClock(ref),'106:03');
 assert.equal(L.eventClock({...ref,clock:{label:'121:34'}}),'120+1:34');
 const scene=fs.readFileSync(path.join(assets,'visualizations.js'),'utf8');
 assert.match(scene,/clock=config\.clockForSource\(d\.panel\.source\)/);
 assert.match(scene,/\.attr\('data-period',d\.panel\.source\.period\)\.attr\('data-timestamp',d\.panel\.source\.timestamp\)/);
});

test('experimental measurements distinguish counts, coverage, and distances',()=>{
 for(const radius of [3,5,10]){
  const key=`observed_defenders_within_${radius}_units`;
  assert.equal(L.metricLabel(key),`Visible defenders within ${radius} pitch-map units of the action`);
  assert.equal(L.metricUnit(key,'players'),'defenders');
 }
 for(const key of ['camera_pitch_coverage_percent','local_window_camera_coverage_percent']){
  assert.equal(L.metricUnit(key,'percent'),'%');
  assert.doesNotMatch(L.metricLabel(key),/_/);
 }
 assert.equal(L.metricUnit('recorded_pass_segment_length','StatsBomb_coordinate_units'),'pitch-map units');
 assert.equal(L.metricUnit('observed_defenders_near_recorded_pass_segment','players'),'defenders');
 assert.equal(L.metricUnit('visible_player_count','players'),'players');
 assert.equal(L.metricLabel('future_visible_player_count'),'Future visible player count');
});

test('evidence tabs show distinct passages and place raw audit codes behind a closed disclosure',()=>{
 const element=(tag,text='',className='')=>({
  tag,text,className,children:[],open:false,
  append(...children){this.children.push(...children);},
  replaceChildren(...children){this.children=children;}
 });
 const tabs={literature:element('div'),limits:element('div')};
 const context={$:id=>tabs[id],element,L,URL,state:{presentation:[]}};
 const render=appSource.slice(appSource.indexOf('function showSources('),appSource.indexOf('function updateProgress('));
 vm.runInNewContext(render,context);
 const paper={title:'Same paper',doi:'10.0000/test',canonical_url:'https://example.org/paper'};
 context.showSources({
  screening:{strict_status:'REJECT'},source_warnings:['OUTSIDE_CAMERA'],
  literature:{status:'MATCH',citations:[
   {...paper,chunk_id:'chunk-1',excerpt:'First passage explains the sample.'},
   {...paper,chunk_id:'chunk-2',excerpt:'Second passage describes the results.'}
  ]}
 });
 const [,first,second]=tabs.literature.children;
 for(const [i,card] of [[1,first],[2,second]]){
  assert.equal(card.tag,'article');
  assert.equal(card.children[0].text,paper.title);
  assert.equal(card.children[2].text,`Passage chunk-${i}`);
  assert.equal(card.children[3].tag,'blockquote');
 }
 assert.notEqual(first.children[3].text,second.children[3].text);
 const [caveats,audit]=tabs.limits.children;
 assert.match(JSON.stringify(caveats),/StatsBomb 360.*camera-visible area.*anonymous.*why a play happened/);
 assert.doesNotMatch(JSON.stringify(caveats),/OUTSIDE_CAMERA|REJECT/);
 assert.equal(audit.tag,'details');
 assert.equal(audit.open,false);
 assert.equal(audit.children[0].text,'Technical audit flags');
 assert.match(JSON.stringify(audit),/Strict research screen: REJECT.*OUTSIDE_CAMERA/);
});


test('analysis controls and starters use the correct scope',()=>{
 assert.equal(L.analysisCopy.fullMatch.cta,'Analyze full match');
 assert.equal(L.analysisCopy.sequence.cta,'Analyze selected sequence');
 assert.match(L.analysisCopy.fullMatch.placeholder,/90 or 120.*stoppage.*46:20.*45\+2/);
 assert.match(L.analysisCopy.sequence.placeholder,/Start, Middle or End/);
 const {fullMatch,sequence}=L.questionStarters;
 assert.deepEqual(fullMatch.map(([icon])=>icon),['⏱️','👥','📋','⚡','🚩','🎯','🛡️','⏳']);
 assert.deepEqual(sequence.map(([icon])=>icon),['🧭','🛡️','🏃','🎯','📊','🔄']);
 assert.match(fullMatch[0][1],/46:20/);
 assert.match(fullMatch[1][1],/players.*fouls, free kicks, or corners/);
 assert.match(fullMatch[3][1],/both teams/);
 for(const [,question] of [...fullMatch,...sequence]){
  assert.doesNotMatch(question,/Argentina|France/i);
  assert.match(question,/[?.]$/);
 }
});

const workspaceUrl=process.env.TACTICSCOPILOT_TEST_URL;
const broadcastMode=process.env.TACTICSCOPILOT_BROADCAST_MODE;
async function launchWorkspace(t){
 const {spawn}=require('node:child_process');
 const {once}=require('node:events');
 const {setTimeout:delay}=require('node:timers/promises');
 const profile=process.env.TACTICSCOPILOT_BROWSER_PROFILE;
 const browser=spawn(process.env.TACTICSCOPILOT_CHROMIUM,[
  '--headless','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check',
  '--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'
 ],{stdio:'ignore',windowsHide:true});
 t.after(()=>browser.kill());

 async function until(probe,description){
  for(let i=0;i<150;i++){
   const result=await probe();
   if(result)return result;
   await delay(100);
  }
  assert.fail('Timed out waiting for '+description);
 }

 const portFile=path.join(profile,'DevToolsActivePort');
 const port=await until(()=>fs.existsSync(portFile)&&fs.readFileSync(portFile,'utf8').split(/\r?\n/)[0],
  'Chromium debugging port');
 const targets=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();
 const socket=new WebSocket(targets.find(target=>target.type==='page').webSocketDebuggerUrl);
 t.after(()=>socket.close());
 await once(socket,'open');
 let id=0;
 const pending=new Map();
 const embedRequests=[];
 socket.addEventListener('message',({data})=>{
  const message=JSON.parse(data);
  if(message.method==='Fetch.requestPaused'){
   void command('Fetch.fulfillRequest',{requestId:message.params.requestId,responseCode:200,
    responseHeaders:[{name:'Content-Type',value:'text/html'}],
    body:Buffer.from('<p>Synthetic broadcast embed</p>').toString('base64')})
    .then(()=>embedRequests.push(message.params.request.url));
  }
  const finish=pending.get(message.id);
  if(finish){pending.delete(message.id);finish(message);}
 });
 async function command(method,params){
  const response=await new Promise(resolve=>{
   pending.set(++id,resolve);
   socket.send(JSON.stringify({id,method,params}));
  });
  assert.equal(response.error,undefined,JSON.stringify(response.error));
  return response.result;
 }
 async function evaluate(expression){
  const response=await command('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
  assert.equal(response.exceptionDetails,undefined,response.exceptionDetails?.exception?.description);
  return response.result.value;
 }

 await command('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
 await command('Fetch.enable',{patterns:[{urlPattern:'https://example.test/embed/*'}]});
 await command('Page.navigate',{url:workspaceUrl});
 await until(()=>evaluate('document.querySelector("#matches")?.options.length > 1'),'match catalogue');
 return {command,evaluate,until,embedRequests};
}

test('Chromium workspace switches between full-match and sequence analysis', {
 skip:!workspaceUrl, timeout:90000
},async t=>{
 const {command,evaluate,until}=await launchWorkspace(t);
 async function waitForAnalysis(description){
  await until(()=>evaluate(`
   (() => {
    if(get('activity').classList.contains('failed'))throw new Error(get('status').textContent);
    return get('activity').classList.contains('finished');
   })()
  `),description);
 }

 async function checkStarters(scope, expected){
  const group=scope+'-starters';
  const toggle="get('starters-toggle')";
  const selector=`[...get('${group}').querySelectorAll('[data-question]')]`;
  const visible=`${selector}.filter(row=>row.getClientRects().length)`;
  assert.equal(await evaluate(`${visible}.length`),4);
  assert.equal(await evaluate(`${toggle}.textContent`),`Show more starters (+${expected.length-4})`);
  await evaluate(`${toggle}.click()`);
  assert.equal(await evaluate(`${toggle}.getAttribute('aria-expanded')`),'true');
  assert.deepEqual(await evaluate(`${visible}.map(row=>[row.firstElementChild.textContent,row.lastElementChild.textContent])`),
   expected);
  assert.equal(await evaluate(`${visible}.every(row=>row.firstElementChild.getAttribute('aria-hidden')==='true')`),true);
  for(const [index,[,question]] of expected.entries()){
   assert.deepEqual(await evaluate(`
    (() => {
     const row=${visible}[${index}];
     row.firstElementChild.click();
     return [get('question').value,document.activeElement.id,row.getAttribute('aria-pressed'),get('analyze').disabled];
    })()
   `),[question,'question','true',false]);
  }
  assert.equal(await evaluate(`${toggle}.textContent`),'Show fewer');
  await evaluate(`${toggle}.click()`);
  assert.equal(await evaluate(`${toggle}.getAttribute('aria-expanded')`),'false');
  assert.equal(await evaluate(`${visible}.length`),4);
 }

 assert.deepEqual(await evaluate(`[
  document.querySelector('#hub-tab-analyst').getAttribute('aria-selected'),
  document.querySelector('#hub-tab-analyst').textContent,
  document.querySelector('#hub-analyst').hidden,
  document.querySelector('#hub-stats').hidden
 ]`),['true','AI Tactical Analyst',false,true]);
 await evaluate(`
  window.sentAnalyses=[];
  const originalFetch=window.fetch;
  const discoveryGate=new Promise(resolve=>window.finishDiscovery=resolve);
  window.fetch=async (url,options)=>{
   if(url==='/api/discover')await discoveryGate;
   if(url==='/api/analyze')window.sentAnalyses.push(JSON.parse(options.body));
   return originalFetch(url,options);
  };
  window.get=id=>document.getElementById(id);
  window.setQuestion=value=>{
   get('question').value=value;
   get('question').dispatchEvent(new Event('input',{bubbles:true}));
  };
  get('search').click();
  document.querySelector('[data-match="10"]').click();
 `);
 assert.deepEqual(await evaluate(`[
  get('question').disabled,get('condition').disabled,get('candidates').disabled,
  get('analyze').disabled,get('analyze-label').textContent,get('sequence-starters').hidden
 ]`),[false,false,true,true,'Analyze full match',true]);
 assert.equal(await evaluate("get('preview').getClientRects().length"),0);
 assert.deepEqual(await evaluate("[...get('condition').options].map(option=>[option.value,option.text,option.selected])"),[
  ['B','AI explanation + supporting research',false],
  ['C','AI explanation + research + pitch views',true]
 ]);
 assert.deepEqual(await evaluate("[...get('stage-filter').options].map(option=>[option.value,option.textContent])"),[
  ['','All stages'],['10','Group Stage'],['33','Round of 16'],['11','Quarter-finals'],
  ['15','Semi-finals'],['26','Final']
 ]);
 await checkStarters('full-match',L.questionStarters.fullMatch);
 await evaluate("get('full-match-starters').querySelector('button').click()");
 assert.equal(await evaluate("get('question').value"),'What happened around minute 46:20?');
 assert.equal(await evaluate("get('analyze').disabled"),false);
 await evaluate("get('analyze').click()");
 assert.equal(await evaluate("get('analyze').disabled"),true);
 await waitForAnalysis('the full-match answer');
 await until(()=>evaluate(`
  [...document.querySelectorAll('.pitch-snapshot-card img')].filter(image=>image.complete&&image.naturalWidth>0).length===3
 `),'the three decoded PNGs');
 assert.deepEqual(await evaluate('sentAnalyses[0]'),{
  match_id:10,question:'What happened around minute 46:20?',condition:'C'
 });
 assert.match(await evaluate("get('full-match-focus').textContent"),/46:20.*Second half.*matching events.*source events/);
 assert.equal(await evaluate("get('verified-answer')"),null);
 assert.equal(await evaluate("get('draft-section').querySelector('h3').textContent"),'AI explanation');
 assert.equal(await evaluate("get('draft-mode-badge').textContent"),'EVIDENCE-GROUNDED');
 assert.equal(await evaluate("get('draft-mode-badge').classList.contains('grounded')"),true);
 assert.doesNotMatch(await evaluate("get('draft-section').textContent"),
  /DRAFT · CHECK AGAINST EVIDENCE|Check this explanation against the match evidence/);
 assert.match(await evaluate("get('draft').textContent"),/France recovered the ball at 46:20/i);
 assert.match(await evaluate("get('limits').textContent"),/StatsBomb 360/);
 const cards=await evaluate(`[...document.querySelectorAll('.pitch-snapshot-card')].map(card=>({
  ...card.dataset, text:card.textContent,src:card.querySelector('img').getAttribute('src'),
  loaded:card.querySelector('img').naturalWidth>0,href:card.querySelector('a').getAttribute('href'),
  linkText:card.querySelector('a').textContent,preview:card.querySelector('.broadcast-actions button')?.textContent??null
 }))`);
 assert.equal(cards.length,3);
 assert.equal(await evaluate("get('candidates').value"),'');
 assert.equal(await evaluate("get('sequence-chart').nextElementSibling.id"),'full-match-pitch');
 assert.deepEqual(await evaluate("[...document.querySelectorAll('[data-spatial-panel]:not([hidden])')].map(el=>el.textContent)"),
  ['Layer 1','Layer 2','Layer 3']);
 const stack=await evaluate("[...get('spatial-scene').querySelectorAll('.spatial-layer')].map(layer=>[layer.dataset.matchClock,layer.dataset.period,layer.dataset.timestamp])");
 assert.deepEqual(stack,cards.map(card=>[card.matchClock,card.period,card.timestamp]));
 await evaluate("document.querySelector('[data-spatial-panel=\"2\"]').click()");
 assert.match(await evaluate("get('active-pitch-caption').textContent"),new RegExp('Layer 3.*'+cards[2].matchClock));
 const inspectMark="get('spatial-scene').querySelector('.is-focused .spatial-player')";
 await evaluate(`${inspectMark}.dispatchEvent(new PointerEvent('pointerenter',{clientX:300,clientY:300}))`);
 assert.equal(await evaluate("get('spatial-tooltip').hidden"),false);
 assert.match(await evaluate("get('spatial-tooltip').textContent"),/Layer 3 snapshot.*anonymous row/);
 await evaluate("get('spatial-zoom-in').click()");
 assert.equal(await evaluate("get('spatial-zoom-level').textContent"),'112%');
 await evaluate("get('spatial-reset').click()");
 assert.equal(await evaluate("get('spatial-zoom-level').textContent"),'100%');
 for(const [index,card] of cards.entries()){
  assert.equal(card.matchId,'10');
  assert.equal(card.period,'2');
  assert.match(card.timestamp,/^00:01:\d{2}\.000$/);
  assert.match(card.matchClock,/^46:2\d$/);
  assert.match(card.text,new RegExp(card.matchClock));
  assert.match(card.text,/France/);
  assert.match(card.src,new RegExp('^/api/images/[a-f0-9]{32}/'+index+'$'));
  assert.equal(card.loaded,true);
  assert.equal(card.href,card.src);
  assert.equal(card.linkText,'Open this view at full size');
  assert.equal(card.preview,null);
 }
 assert.equal(await evaluate("get('full-match-pitch').querySelector('.moment-heading .broadcast-trigger')"),null);
 await evaluate("get('condition').value='B';setQuestion('Who carried the ball?');get('analyze').click()");
 await waitForAnalysis('the two-layer answer');
 assert.deepEqual(await evaluate("[...document.querySelectorAll('[data-spatial-panel]:not([hidden])')].map(el=>el.textContent)"),
  ['Layer 1','Layer 2']);
 await evaluate("setQuestion('When was the last carry?');get('analyze').click()");
 await waitForAnalysis('the one-layer answer');
 assert.deepEqual(await evaluate("[...document.querySelectorAll('[data-spatial-panel]:not([hidden])')].map(el=>el.textContent)"),
  ['Layer 1']);
 assert.equal(await evaluate("get('spatial-play').hidden"),true);

 await evaluate("setQuestion('When was Upamecano shown a yellow card?');get('analyze').click()");
 await waitForAnalysis('the event-only answer');
 assert.match(await evaluate("get('full-match-pitch-note').textContent"),/No StatsBomb 360 freeze frame was recorded/);
 assert.match(await evaluate("get('draft').textContent"),/yellow card/i);
 assert.equal(await evaluate("get('sequence-chart').hidden"),true);
 assert.equal(await evaluate("get('spatial-scene').querySelectorAll('.spatial-layer').length"),0);
 assert.equal(await evaluate("get('full-match-snapshots').children.length"),0);
 assert.match(await evaluate("get('literature').textContent"),/Synthetic counterattack study/);
 assert.equal(await evaluate("get('draft-section').hidden"),false);
 await evaluate("setQuestion('When was Upamecano shown a yellow card? Let the model time out.');get('analyze').click()");
 await waitForAnalysis('the full-match timeout fallback');
 assert.equal(await evaluate("get('draft-mode-badge').textContent"),L.answerCopy.fallback);
 assert.match(await evaluate("get('draft').textContent"),/yellow card at 55:00/i);
 assert.equal(await evaluate("get('verified-answer')"),null);

 await evaluate('finishDiscovery()');
 await until(()=>evaluate("!get('candidates').disabled"),'the sequence list');
 await until(()=>evaluate("document.querySelector('.incident-button')"),'Key match moments');
 assert.deepEqual(await evaluate(`
  (() => {
   const sidebar=document.querySelector('.match-moments');
   sidebar.style.width='210px';
   const player=sidebar.querySelector('.incident-player');
   const team=sidebar.querySelector('.incident-team span:last-child');
   const result=[getComputedStyle(player).overflowWrap,getComputedStyle(player).wordBreak,
    getComputedStyle(team).overflowWrap,team.textContent,team.scrollWidth===team.clientWidth];
   sidebar.style.removeProperty('width');
   return result;
  })()
 `),['normal','normal','normal','France',true]);
 await evaluate("document.querySelector('.incident-button').click()");
 assert.equal(await evaluate("document.querySelectorAll('.incident-broadcast,.broadcast-trigger').length"),0);
 assert.equal(await evaluate("get('broadcast-sync-badge').hidden"),true);
 assert.equal(await evaluate("get('broadcast-modal').open"),false);
 const candidate=await evaluate(`
  get('candidates').selectedIndex=1;
  get('candidates').dispatchEvent(new Event('change',{bubbles:true}));
  get('candidates').value
 `);
 assert.equal(await evaluate("get('preview').getClientRects().length"),1);
 assert.equal(await evaluate("get('analyze-label').textContent"),'Analyze selected sequence');
 assert.deepEqual(await evaluate("[get('full-match-starters').hidden,get('sequence-starters').hidden]"),[true,false]);
 await checkStarters('sequence',L.questionStarters.sequence);
 await evaluate("get('sequence-starters').querySelector('button').click()");
 for(const mode of ['B','C']){
  await evaluate(`get('condition').value='${mode}';get('analyze').click()`);
  await waitForAnalysis('sequence Mode '+mode);
  assert.deepEqual(await evaluate('sentAnalyses.at(-1)'),{
   match_id:10,candidate_id:candidate,question:L.questionStarters.sequence[0][1],condition:mode
  });
  assert.equal(await evaluate("get('verified-answer')"),null);
  assert.equal(await evaluate("get('draft-section').hidden"),false);
 }
 assert.equal(await evaluate("get('sequence-chart').hidden"),false);
 assert.equal(await evaluate("get('metric-picker').options.length"),17);
 const layers=await evaluate("[...document.querySelectorAll('.spatial-layer')].map(layer=>({...layer.dataset}))");
 assert.equal(layers.length,3);
 await evaluate("get('metric-picker').selectedIndex=3;get('metric-picker').dispatchEvent(new Event('change'))");
 assert.match(await evaluate("get('metric-definition').textContent"),/Anonymous rows/);
 for(const [index,layer] of layers.entries()){
  if(index)await evaluate("get('next-snapshot').click()");
  const snapshot=await evaluate("({...get('image-section').dataset})");
  assert.equal(snapshot.matchId,'10');
  assert.equal(snapshot.period,'2');
  assert.deepEqual(snapshot,layer);
  assert.match(await evaluate("get('snapshot-caption').textContent"),new RegExp(['Start','Middle','End'][index]));
  assert.deepEqual(await evaluate("[...get('image-section').querySelector('.broadcast-actions').children].map(el=>el.textContent)"),
   ['Open this view at full size']);
 }
 assert.equal(await evaluate("get('image-section').querySelector('.moment-heading .broadcast-trigger')"),null);
 await evaluate("setQuestion('How many defenders are visible at the start? Let the model time out.');get('analyze').click()");
 await waitForAnalysis('the sequence timeout fallback');
 assert.equal(await evaluate("get('verified-answer')"),null);
 assert.equal(await evaluate("get('draft-mode-badge').textContent"),L.answerCopy.fallback);
 assert.match(await evaluate("get('draft').textContent"),/4 at the start.*opposing outfield players/i);
 await evaluate("get('sequence-starters').querySelector('button').click();get('clear-sequence').click()");
 assert.deepEqual(await evaluate(`[
  get('candidates').value,get('analyze-label').textContent,get('sequence-starters').hidden,
  get('full-match-starters').hidden,get('result').hidden,get('question').value
 ]`),['','Analyze full match',true,false,true,'']);
 await evaluate(`
  get('candidates').selectedIndex=1;
  get('candidates').dispatchEvent(new Event('change',{bubbles:true}));
  setQuestion('My own question');
  get('switch-full-match').click();
 `);
 assert.deepEqual(await evaluate(`[
  get('candidates').value,get('question-scope').textContent,get('switch-full-match').hidden,
  get('question').value,document.activeElement.id
 ]`),['','Full match',true,'My own question','question']);
 assert.equal(await evaluate("performance.getEntriesByType('resource').some(entry=>entry.name.endsWith('/api/matches/10/stats'))"),false);
 await evaluate("get('hub-tab-stats').click()");
 await until(()=>evaluate("get('stats-view')?.querySelectorAll('.stats-ring').length===6"),'Match Stats Summary');
 assert.deepEqual(await evaluate(`[
  get('hub-tab-stats').getAttribute('aria-selected'),get('hub-analyst').hidden,get('hub-stats').hidden,
  get('search').getClientRects().length > 0
 ]`),['true',true,false,true]);
 assert.match(await evaluate("getComputedStyle(get('hub-stats')).backgroundImage"),/rgb\(86, 4, 44\)/);
 const statsScore="[...get('stats-header').querySelector('.stats-scoreline').children].map(row=>row.lastElementChild?.textContent??row.textContent)";
 assert.deepEqual(await evaluate(statsScore),['Argentina','1 – 1','France']);
 assert.equal(await evaluate("get('stats-view').querySelectorAll('.stats-compare-plot').length"),19);
 await evaluate("get('stats-tab-shooting').click()");
 assert.equal(await evaluate("get('stats-view').querySelectorAll('.stats-shot-map').length"),2);
 await evaluate("get('stats-view').querySelector('.stats-shot-goal').dispatchEvent(new PointerEvent('pointerenter'))");
 assert.match(await evaluate("get('stats-view').querySelector('.stats-detail').textContent"),/Test Forward.*0.64 xG/);
 await evaluate("get('stats-tab-passing').click()");
 assert.deepEqual(await evaluate(`['.stats-ring','.stats-pass-network','.stats-pass-link']
  .map(selector=>get('stats-view').querySelectorAll(selector).length)`),[2,2,1]);
 await evaluate("get('stats-tab-defending').click()");
 assert.match(await evaluate("get('stats-view').textContent"),/Tackle win rate.*Goalkeeping.*Save rate/);
 await evaluate("get('stats-tab-summary').click();get('stats-view').querySelector('.stats-link').click()");
 assert.equal(await evaluate("get('stats-tab-leaders').getAttribute('aria-selected')"),'true');
 assert.equal(await evaluate("get('stats-view').querySelector('.stats-leaders-grid').children.length"),6);
 await until(()=>evaluate("get('stats-view').querySelector('.stats-spotlight [data-identity=portrait] img')?.naturalWidth > 0"),
  'a Match Stats portrait served from Task 10');
 assert.match(await evaluate("get('stats-view').textContent"),/StatsBomb Event Impact Score/);
 assert.equal(await evaluate("performance.getEntriesByType('resource').some(entry=>entry.name.endsWith('/api/matches/10/lineups'))"),false);
 await evaluate(`
  get('hub-tab-analyst').click();
  get('candidates').selectedIndex=1;
  get('candidates').dispatchEvent(new Event('change',{bubbles:true}));
  get('hub-tab-lineups').click();
 `);
 const lineupPanel="get('hub-lineups')";
 const lineupQuery=(selector)=>lineupPanel+'.querySelector('+JSON.stringify(selector)+')';
 const lineupText=(selector)=>lineupQuery(selector)+'.textContent';
 await until(()=>evaluate(lineupQuery('.lineup-stage')+'!==null'),'both World Cup lineups');
 assert.deepEqual(await evaluate(`[
  get('hub-tab-lineups').getAttribute('aria-selected'),get('hub-analyst').hidden,get('hub-stats').hidden,
  ...[...get('hub-lineups').querySelectorAll('.lineup-field')].map(pitch=>pitch.querySelectorAll('.lineup-jersey text').length)
 ]`),['true',true,true,11,11]);
 assert.match(await evaluate(lineupText('.lineup-stage')),/Argentina Coach.*France Coach/);
 assert.equal(await evaluate(lineupPanel+".querySelectorAll('.lineup-bench').length"),2);
 assert.match(await evaluate(lineupText('.lineup-player-title')),/Dayotchanculle Upamecano/);
 await until(()=>evaluate(lineupQuery('.lineup-portrait img')+'?.naturalWidth > 0'),'lineup archive portrait');
 assert.match(await evaluate(lineupText('.lineup-stat-grid')),/Tackles won.*Interceptions.*Clearances.*Blocks/);

 const choose=(id)=>evaluate(lineupQuery(`[data-lineup-player="${id}"]`)+'.click()');
 const chooseControl=(group,label)=>evaluate(`[...get('hub-lineups').querySelectorAll('[aria-label="${group}"] button')]
  .find(button=>button.textContent===${JSON.stringify(label)}).click()`);
 await choose(3);
 assert.match(await evaluate(lineupText('.lineup-player-title')),/GK.*Test Keeper/);
 assert.equal(await evaluate("FootballLanguage.playerQuestion({used:true,full_name:'Test Keeper',role_group:'GK'})"),
  "Analyze Test Keeper's saves, distribution, and key goalkeeping moments in this match.");
 assert.match(await evaluate(lineupText('.lineup-stat-grid')),/Saves.*Save rate.*Shots faced.*Goals conceded/);
 await chooseControl('Player statistics','Goalkeeping');
 assert.match(await evaluate(lineupText('.lineup-stat-grid')),/Shootout saves/);
 await choose(4);
 assert.equal(await evaluate("FootballLanguage.playerQuestion({used:true,full_name:'Harry Maguire',role_group:'DEF'})"),
  "Analyze Harry Maguire's defensive actions, passing, and key moments in this match.");
 await chooseControl('Pitch map layers','Defensive Actions');
 assert.equal(await evaluate(lineupPanel+".querySelectorAll('.lineup-map-mark').length"),6);
 await choose(1);
 assert.match(await evaluate(lineupText('.lineup-stat-grid')),/Completed passes.*Key passes.*Pressure passes.*Completed dribbles/);
 assert.ok(await evaluate(lineupQuery('.lineup-heat-zone')+' instanceof SVGElement'));
 await chooseControl('Pitch map layers','Key Passes');
 assert.ok(await evaluate(lineupQuery('.lineup-map-mark line')+' instanceof SVGElement'));
 await choose(2);
 assert.equal(await evaluate("FootballLanguage.playerQuestion({used:true,full_name:'Bukayo Saka',role_group:'FWD'})"),
  "Analyze Bukayo Saka's goals, assists, shots, and key moments in this match.");
 assert.match(await evaluate(lineupText('.lineup-stat-grid')),/Goals · xG.*Shots · on target.*Assists/);
 await chooseControl('Player statistics','Shooting');
 assert.match(await evaluate(lineupText('.lineup-stat-grid')),/Shot technique.*Normal 6/);
 await chooseControl('Pitch map layers','Shots');
 await evaluate(lineupQuery('.lineup-map-goal')+".parentNode.dispatchEvent(new PointerEvent('pointerenter'))");
 assert.match(await evaluate(lineupText('.lineup-tooltip')),/Goal · 0.64 xG/);
 await choose(6);
 assert.match(await evaluate(lineupText('.lineup-empty')),/Unused substitute — did not enter the match/);
 assert.equal(await evaluate(lineupQuery('.lineup-hero .stats-ring')+'===null'),true);
 await choose(5);
 assert.match(await evaluate(lineupText('.lineup-player-title')),/Test Substitute.*15′ played/);
 assert.equal(await evaluate(lineupQuery('.lineup-sub[aria-pressed="true"]')+".dataset.used"),'true');
 assert.ok(await evaluate(lineupQuery('.lineup-action-pitch')+' instanceof SVGElement'));
 const stagesStack=()=>evaluate(`(() => {
  const pitches=[...get('hub-lineups').querySelectorAll('.lineup-field')];
  return pitches[1].getBoundingClientRect().top>pitches[0].getBoundingClientRect().bottom;
 })()`);
 assert.equal(await stagesStack(),false);
 await command('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
 assert.equal(await stagesStack(),true);
 await command('Emulation.clearDeviceMetricsOverride');
 await evaluate(lineupQuery('.lineup-ask')+'.click()');
 assert.deepEqual(await evaluate(`[
  get('hub-analyst').hidden,get('hub-lineups').hidden,get('candidates').value,
  get('question-scope').textContent,document.activeElement.id
 ]`),[false,true,'','Full match','question']);
 assert.equal(await evaluate("get('question').value"),
  "Analyze Test Substitute's passing, assists, chance creation, and key moments in this match.");
 assert.equal(await evaluate("get('preview').getClientRects().length"),0);
 await evaluate("get('hub-tab-stats').click()");
 await evaluate(`
  get('search').value='Japan';
  get('search').dispatchEvent(new Event('input',{bubbles:true}));
  document.querySelector('[data-match="11"]').click();
 `);
 await until(()=>evaluate("get('stats-header').textContent.includes('Japan')&&get('stats-view')"),
  'Match Stats refresh for a new fixture');
 assert.deepEqual(await evaluate(statsScore),['Japan','1 – 1','Denmark']);
 assert.match(await evaluate("get('stats-view').querySelector('.stats-spotlight').textContent"),/Denmark/);
 assert.equal(await evaluate("get('stats-tab-leaders').getAttribute('aria-selected')"),'true');
 await evaluate("get('hub-tab-analyst').click()");
 assert.deepEqual(await evaluate("[get('hub-analyst').hidden,get('hub-stats').hidden,get('matches').value]"),[false,true,'11']);
 await evaluate("get('hub-tab-lineups').click()");
 await until(()=>evaluate(lineupQuery('.lineup-squad h3')+"?.textContent==='Japan'"),'lineups for match 11');
 await evaluate(`
  get('search').value='Argentina';
  get('search').dispatchEvent(new Event('input',{bubbles:true}));
  document.querySelector('[data-match="10"]').click();
 `);
 await until(()=>evaluate(lineupQuery('.lineup-squad h3')+"?.textContent==='Argentina'"),'active lineups refreshed for match 10');
 assert.match(await evaluate(lineupText('.lineup-player-title')),/Dayotchanculle Upamecano/);
 if(process.env.TACTICSCOPILOT_BROWSER_ENGLAND_LINEUP==='1'){
  await evaluate(`
   get('search').value='England';
   get('search').dispatchEvent(new Event('input',{bubbles:true}));
   document.querySelector('[data-match="3869118"]').click();
  `);
  await until(()=>evaluate(lineupQuery('.lineup-squad h3')+"?.textContent==='England'"),'England–Senegal lineups');
  await choose(3336);
  assert.match(await evaluate(lineupText('.lineup-player-nation')),/England\s*· Manchester United\s*·\s*DEF/);
  assert.match(await evaluate(lineupQuery('.lineup-starter[data-lineup-player="3336"]')+'.title'),
   /^Harry Maguire · Manchester United$/);
  await evaluate(lineupQuery('.lineup-ask')+'.click()');
  assert.equal(await evaluate("get('question').value"),
   "Analyze Harry Maguire's defensive actions, passing, and key moments in this match.");
  assert.equal(await evaluate("get('preview').getClientRects().length"),0);
  await evaluate("get('hub-tab-stats').click()");
  await until(()=>evaluate("get('stats-header').textContent.includes('Senegal')&&get('stats-view')"),
   'England–Senegal Match Stats');
  assert.ok(await evaluate("get('stats-view').querySelector('.stats-spotlight .stats-player-club')?.textContent"));
 }
});

test('Chromium Final broadcast and Morocco broadcast gate unconfigured matches', {
 skip:!workspaceUrl||!broadcastMode, timeout:130000
},async t=>{
 const {command,evaluate,until,embedRequests}=await launchWorkspace(t);
 const local=broadcastMode==='local';
 const trigger='.incident-broadcast,.broadcast-trigger,.lineup-broadcast-chip,.stats-broadcast-trigger';
 const goal='6cc0d5e2-6999-4006-8a7a-34de4cbe3ffd';
 const shootout='d0f76056-0d67-4aae-b44a-83bef0b1cf27';
 const visibleControls="[...document.querySelectorAll('#broadcast-controls button')].map(button=>button.textContent)";
 const modes="[...document.querySelectorAll('#broadcast-modes button')].map(button=>button.textContent)";
 const viewMode=name=>evaluate("document.querySelector('[data-broadcast-mode="+name+"]').click()");
 const step=offset=>evaluate("document.querySelector('#broadcast-controls [data-nudge=\""+offset+"\"]').click()");
 const media="get('broadcast-content')";
 const mediaParam=(tag,key)=>evaluate("(() => {const node="+media+".querySelector('"+tag+"');"+
  "return node?new URL(node.src).searchParams.get('"+key+"'):null;})()");
 const jpeg=()=>evaluate(media+".querySelector('img[src*=\"/api/media/frame\"]')?.naturalWidth>0");
 const clip=()=>evaluate(media+".querySelector('video')?.readyState>=2");
 const assertGated=async ()=>{
  assert.equal(await evaluate("document.querySelectorAll("+JSON.stringify(trigger)+").length"),0);
  assert.equal(await evaluate("get('broadcast-sync-badge').hidden"),true);
  assert.equal(await evaluate("get('broadcast-modal').open"),false);
 };
 await evaluate('window.get=id=>document.getElementById(id)');
 async function choose(id){
  await evaluate("get('hub-tab-analyst').click();chooseFixture("+id+")");
  await until(()=>evaluate("get('matches').value==='"+id+"'&&document.querySelector('.incident-button')"),
   'recorded incidents for '+id);
 }
 async function analyze(){
  await evaluate("get('condition').value='C';get('question').value='What happened around minute 46:20?';"+
   "get('question').dispatchEvent(new Event('input'));get('analyze').click()");
  await until(()=>evaluate("get('activity').classList.contains('finished')&&"+
   "document.querySelector('.pitch-snapshot-card img')?.naturalWidth>0"),'analyzed match snapshots');
 }
 await choose(3869685);
 assert.equal(await evaluate("get('broadcast-sync-badge').textContent"),'Broadcast Sync Active');
 assert.equal(await evaluate("get('broadcast-sync-badge').getClientRects().length"),1);
 const heroAction=label=>evaluate("[...get('incident-detail').querySelectorAll('.broadcast-trigger')]"+
  ".find(button=>button.textContent==="+JSON.stringify(label)+").click()");
 await evaluate("document.querySelector('.incident-button[data-event-id=\""+goal+"\"]').click()");
 assert.deepEqual(await evaluate("[...get('incident-detail').querySelectorAll('.broadcast-trigger')]"+
  ".map(button=>button.textContent)"),local?['Watch real-life clip','Real-life frame']:['Watch real-life clip']);
 await evaluate("document.querySelector('.incident-broadcast[data-event-id=\""+goal+"\"]').click()");
 assert.equal(await evaluate("get('broadcast-title').textContent"),'Qatar 2022 Media Theater');
 assert.equal(await evaluate("get('broadcast-clock').textContent"),'79:24 · Second half');
 assert.equal(await evaluate("get('broadcast-summary').textContent"),'Goal · Penalty');
 assert.match(await evaluate("get('broadcast-identity').textContent"),/France.*Kylian Mbappé/);
 assert.ok(await evaluate("get('broadcast-identity').querySelector('.player-mark') instanceof HTMLElement"));
 assert.deepEqual(await evaluate(modes),local?['Video Clip','Real-Life Frame','Side-by-Side 360 vs. Broadcast']:
  ['Video Clip','Side-by-Side 360 vs. Broadcast']);
 assert.deepEqual(await evaluate(visibleControls),['−3s','+3s','Replay']);

 if(local){
  await until(clip,'decoded Final broadcast clip');
  assert.equal(await mediaParam('video','timestamp'),'00:34:24.975');
  assert.equal(await mediaParam('video','category'),'goal');
  assert.equal(await mediaParam('video','pre_roll'),null);
  await step(3);
  await until(clip,'nudged clip');
  assert.equal(await mediaParam('video','nudge_sec'),'3');
  for(let i=0;i<5;i++)await step(3);
  assert.equal(await mediaParam('video','nudge_sec'),'15');
  await evaluate("get('broadcast-controls').lastElementChild.click()");
  assert.equal(await mediaParam('video','pre_roll'),null);
  await viewMode('frame');
  await until(jpeg,'Final action-lead broadcast JPEG');
  assert.deepEqual(await evaluate(visibleControls),['−2s','−1s','Action frame','+1s','+2s']);
  assert.equal(await mediaParam('img','category'),'goal');
  assert.equal(await mediaParam('img','action_lead'),'1');
  await step(-1);
  await until(jpeg,'previous-second Final JPEG');
  assert.equal(await mediaParam('img','nudge_sec'),'-1');
  await step(0);
  assert.equal(await mediaParam('img','nudge_sec'),'0');
 }else{
  const start=()=>mediaParam('iframe','start');
  await until(()=>embedRequests.some(url=>new URL(url).searchParams.get('start')==='2088'),'calibrated embed response');
  assert.equal(await start(),'2088');
  assert.equal(await mediaParam('iframe','autoplay'),'1');
  assert.equal(await mediaParam('iframe','rel'),'0');
  await step(3);
  await until(async()=>await start()==='2091','nudged embed');
  assert.equal(await start(),'2091');
  assert.equal(await evaluate("get('broadcast-content').querySelector('iframe').allowFullscreen"),true);
 }

 await viewMode('compare');
 await until(()=>evaluate(media+".querySelector('.broadcast-pane img')?.naturalWidth>0"),'event-linked StatsBomb 360 pitch');
 await until(local?jpeg:()=>evaluate(media+".querySelector('iframe')"),'synced comparison broadcast pane');
 const captions=await evaluate("[...get('broadcast-content').querySelectorAll('figcaption')].map(node=>node.textContent)");
 assert.match(captions[0],/StatsBomb 360 Tactical Pitch View.*79:24 · Second half.*camera/);
 assert.match(captions[1],/Synced Broadcast (Frame|Video).*79:24 · Second half.*Kylian Mbappé/);
 await command('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
 await until(()=>evaluate("!get('broadcast-modal').open"),'Escape dismissal');
 assert.equal(await evaluate(media+'.children.length'),0);
 await evaluate("state.incidents.find(moment=>moment.event_uuid==='"+shootout+"').frame_available=true;renderIncidents()");
 await evaluate("document.querySelector('.incident-broadcast[data-event-id=\""+shootout+"\"]').click()");
 const shootoutModes=local?['Video Clip','Real-Life Frame']:['Video Clip'];
 assert.equal(await evaluate("get('broadcast-modal').open"),true);
 assert.deepEqual(await evaluate(modes),shootoutModes);
 await evaluate("get('broadcast-close').click()");
 if(local){
  await evaluate("document.querySelector('.incident-button[data-event-id=\""+goal+"\"]').click()");
  await heroAction('Real-life frame');
  await until(jpeg,'hero card exact broadcast frame');
  await evaluate("get('broadcast-modal').click()");
  assert.equal(await evaluate("get('broadcast-modal').open"),false);
 }

 await analyze();
 const scenario=".moment-heading .broadcast-trigger";
 assert.equal(await evaluate("get('full-match-pitch').querySelector("+JSON.stringify(scenario)+").textContent"),
  'Watch real-life scenario video');
 const cardPreview=".pitch-snapshot-card .broadcast-trigger";
 assert.equal(await evaluate("document.querySelector("+JSON.stringify(cardPreview)+")?.textContent??null"),
  local?'Real-life screenshot':null);
 if(local){
  await evaluate("document.querySelector("+JSON.stringify(cardPreview)+").click()");
  await until(jpeg,'AI-card broadcast frame');
  await viewMode('compare');
  await until(()=>evaluate(media+".querySelector('.broadcast-pane img')?.naturalWidth>0"),'AI-card StatsBomb snapshot');
  await evaluate("get('broadcast-close').click()");
 }
 await until(()=>evaluate("!get('candidates').disabled&&get('candidates').options.length>1"),'Final sequences');
 await evaluate("get('candidates').selectedIndex=1;get('candidates').dispatchEvent(new Event('change'));get('preview').click()");
 await until(()=>evaluate("(()=>{if(get('activity').classList.contains('failed'))throw new Error(get('status').textContent);"+
  "return get('activity').classList.contains('finished')&&"+
  "get('image-section').querySelector('.moment-heading .broadcast-trigger');})()"),'sequence broadcast controls');
 assert.equal(await evaluate("get('image-section').querySelector('.sequence-broadcast-frame')?.textContent??null"),
  local?'Real-life screenshot':null);
 await evaluate("get('hub-tab-stats').click()");
 await until(()=>evaluate("document.querySelector('.stats-broadcast-trigger')"),'Match Stats broadcast playback');
 assert.equal(await evaluate("get('broadcast-sync-badge').getClientRects().length"),1);
 await evaluate("get('hub-tab-lineups').click()");
 const reel=".lineup-broadcast-reel";
 await until(()=>evaluate("document.querySelector('"+reel+" .lineup-broadcast-chip')"),'Final player reel');
 assert.match(await evaluate("document.querySelector('"+reel+" h3').textContent"),/^Watch Kylian Mbappé/);
 assert.match(await evaluate("document.querySelector('"+reel+"').textContent"),/79:24 Goal \(Penalty\).*80:59 Goal \(Open Play\).*117:05 Goal \(Penalty\)/);
 await evaluate("document.querySelector('.lineup-broadcast-chip[data-event-id=\""+goal+"\"]').click()");
 assert.equal(await evaluate("get('broadcast-modal').open"),true);
 assert.equal(await evaluate("get('broadcast-clock').textContent"),'79:24 · Second half');
 assert.ok(await evaluate("document.querySelector('#broadcast-modes [data-broadcast-mode=compare]')"));
 await evaluate("get('broadcast-close').click()");
 await evaluate("document.querySelector('.lineup-broadcast-chip[data-event-id=\""+shootout+"\"]').click()");
 assert.equal(await evaluate("get('broadcast-modal').open"),true);
 assert.deepEqual(await evaluate(modes),shootoutModes);
 await evaluate("get('broadcast-close').click()");

 await choose(3869552);
 assert.equal(await evaluate("get('broadcast-sync-badge').hidden"),false);
 const theoGoal='f4d06d6c-d7fb-41e4-b25e-1cb9a106f88b';
 const event=await evaluate("fetch('/api/media/event?match_id=3869552&event_id="+theoGoal+"').then(r=>r.json())");
 assert.match(event.player.name,/Theo.*Hernández/);
 await evaluate("document.querySelector('.incident-broadcast[data-event-id=\""+theoGoal+"\"]').click()");
 await until(local?clip:()=>evaluate(media+".querySelector('iframe')"),'France–Morocco playback');
 assert.equal(await evaluate("get('broadcast-modal').open"),true);
 await evaluate("get('broadcast-close').click()");

 for(const [id,team] of [[3869118,'England'],[3869117,'Netherlands']]){
  await choose(id);
  await evaluate("document.querySelector('.incident-button').click()");
  await assertGated();
  await analyze();
  await assertGated();
  await evaluate("get('hub-tab-lineups').click()");
  await until(()=>evaluate("document.querySelector('.lineup-squad h3')?.textContent==='"+team+"'"),team+' lineups');
  await assertGated();
 }
});
