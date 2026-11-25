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
