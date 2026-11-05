/* Presentation labels only. Source records, model receipts and numeric values stay unchanged. */
(function(root){
'use strict';
const phaseNames={T0:'Start',T1:'Middle',T2:'End'};
const periods={1:'First half',2:'Second half',3:'Extra time, first half',4:'Extra time, second half',5:'Penalty shootout'};
function panel(code){return phaseNames[code]||'Snapshot';}
function period(value){return periods[value]||'Period '+value;}
function clock(timestamp){return typeof timestamp==='string'&&/^\d{2}:\d{2}:\d{2}\.\d{3}$/.test(timestamp)?String(Number(timestamp.slice(0,2))*60+Number(timestamp.slice(3,5))).padStart(2,'0')+timestamp.slice(5,8):'Time unavailable';}
function seconds(timestamp){if(typeof timestamp!=='string'||!/^\d{2}:\d{2}:\d{2}\.\d{3}$/.test(timestamp))return null;const [h,m,s]=timestamp.split(':').map(Number);return h*3600+m*60+s;}
function duration(candidate){const a=seconds(candidate.panels.T0.timestamp),b=seconds(candidate.panels.T2.timestamp);return a===null||b===null||b<a||candidate.panels.T0.period!==candidate.panels.T2.period?null:b-a;}
function eventClock(ref){return ref?.clock?.label||clock(ref?.timestamp);}
function timeLabel(ref){return period(ref.period)+' · '+eventClock(ref)+(ref?.clock?.label?' match clock':' into this period');}
function reportedMinute(ref){const c=ref?.clock;if(!c?.label||ref.period===5)return null;const end={1:45,2:90,3:105,4:120}[ref.period],n=c.minute+1;return end&&n>end?end+'+'+(n-end)+'′':n+'′';}
function incidentLabel(m){const min=reportedMinute(m);return min?`${min} · ${period(m.period)}`:`${eventClock(m)} · ${period(m.period)}`;}
function sequence(candidate,index){const p=candidate.panels;return `Sequence ${index+1} · ${period(p.T0.period)}, ${eventClock(p.T0)}–${eventClock(p.T2)}`;}
function pressure(code){return ({RECORDED_TRUE:'Marked as under pressure in the data',RECORDED_FALSE:'Not marked as under pressure. This does not prove there was no pressure.',NOT_RECORDED:'Pressure was not recorded. We do not know from this field.'})[code]||'Pressure information is unavailable.';}
function action(value){return ({Pass:'Pass',Carry:'Moving with the ball','Ball Receipt*':'Receiving the ball','Ball Recovery':'Recovering the ball',Interception:'Interception',Shot:'Shot',Duel:'Duel','50/50':'Contested ball'})[value]||value||'Action unavailable';}
function intent(value){return ({shape:'visible defenders and spacing',pressure:'recorded pressure information',defender_motion:'limits on player movement',carry:'recorded ball-carry actions',pass_travel:'recorded pass travel',pass_geometry:'observed passing geometry',result:'recorded actions and outcomes',factors:'possible tactical factors',refuse:'unsupported certainty',outside:'outside football scope',abstain:'unclear request'})[value]||'unavailable focus';}
function plainDraft(text){if(typeof text!=='string')return '';return text
.replace(/\bwith RECORDED_TRUE pressure\b/g,'with an “under pressure” marker in the data')
.replace(/\bwith RECORDED_FALSE pressure\b/g,'without an “under pressure” marker (this does not prove there was no pressure)')
.replace(/\bwith NOT_RECORDED pressure\b/g,'with no pressure information recorded')
.replace(/\bRECORDED_TRUE\b/g,'marked as under pressure in the data')
.replace(/\bRECORDED_FALSE\b/g,'not marked as under pressure in the data')
.replace(/\bNOT_RECORDED\b/g,'not recorded (unknown)')
.replace(/\bT0\b/gi,'the start snapshot').replace(/\bT1\b/gi,'the middle snapshot').replace(/\bT2\b/gi,'the end snapshot')
.replace(/Ball Receipt\*/g,'ball reception')
.replace(/Anonymous snapshots do not establish player identities\./g,'We cannot identify individual players from these views.')
.replace(/Separate snapshots do not establish continuous tracking\./g,'These are separate moments; they do not show how players moved between them.')
.replace(/StatsBomb_coordinate_units_squared|source units\^2|squared source units/g,'squared pitch-map units')
.replace(/StatsBomb_coordinate_units|source units/g,'pitch-map units')
.replace(/actor[- ]team/g,'team making the action').replace(/visible[- ]area polygon|camera polygon/g,'camera-visible area')
.replace(/defending[- ]cohort/g,'visible defending group').replace(/convex[- ]hull area/g,'area inside the outermost visible players')
.replace(/\bcohort\b/gi,'visible group').replace(/freeze[- ]frames?/gi,'saved snapshots').replace(/cross[- ]panel/gi,'between snapshots')
.replace(/(^|[.!?]\s+)(the (?:start|middle|end) snapshot)/g,(_,prefix,label)=>prefix+label[0].toUpperCase()+label.slice(1));}
const api=Object.freeze({panel,period,clock,eventClock,timeLabel,reportedMinute,incidentLabel,duration,sequence,pressure,action,intent,plainDraft});
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.FootballLanguage=api;
})(typeof window==='undefined'?globalThis:window);
