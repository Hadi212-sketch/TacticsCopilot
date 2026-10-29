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
