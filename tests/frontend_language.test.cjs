'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const L=require('../src/tacticscopilot/web_assets/language.js');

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
 assert.equal(L.timeLabel({...ref,clock:{label:null}}),'Second half · 02:43 into this period');
 assert.equal(L.period(5),'Penalty shootout');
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
