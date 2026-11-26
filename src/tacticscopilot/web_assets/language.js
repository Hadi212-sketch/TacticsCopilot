/* Presentation labels only. Source records, model receipts and numeric values stay unchanged. */
(function(root){
'use strict';
const phaseNames={T0:'Start',T1:'Middle',T2:'End'};
const periods={1:'First half',2:'Second half',3:'Extra time, first half',4:'Extra time, second half',5:'Penalty shootout'};
const matchPeriods={1:[0,45],2:[45,90],3:[90,105],4:[105,120]};
const metricLabels={
 observed_defending_y_span:'Side-to-side spread of visible defenders',
 observed_defending_x_span:'Lengthwise spread of visible defenders',
 camera_pitch_coverage_percent:'Camera coverage of the pitch',
 local_window_camera_coverage_percent:'Camera coverage around the action',
 recorded_pass_segment_length:'Recorded pass length',
 observed_defenders_near_recorded_pass_segment:'Visible defenders near the pass path',
 nearest_observed_defender_to_recorded_pass_segment:'Distance from the pass path to the nearest visible defender'
};
const metricUnits={observed_rows:'players',StatsBomb_coordinate_units:'pitch-map units',
 StatsBomb_coordinate_units_squared:'squared pitch-map units',percent:'%'};
function panel(code){return phaseNames[code]||'Snapshot';}
function period(value){return periods[value]||'Period '+value;}
function clock(timestamp){return typeof timestamp==='string'&&/^\d{2}:\d{2}:\d{2}\.\d{3}$/.test(timestamp)?String(Number(timestamp.slice(0,2))*60+Number(timestamp.slice(3,5))).padStart(2,'0')+timestamp.slice(5,8):'Time unavailable';}
function seconds(timestamp){if(typeof timestamp!=='string'||!/^\d{2}:\d{2}:\d{2}\.\d{3}$/.test(timestamp))return null;const [h,m,s]=timestamp.split(':').map(Number);return h*3600+m*60+s;}
function duration(candidate){const a=seconds(candidate.panels.T0.timestamp),b=seconds(candidate.panels.T2.timestamp);return a===null||b===null||b<a||candidate.panels.T0.period!==candidate.panels.T2.period?null:b-a;}
function matchClock(ref){
 if(ref?.period===5&&/^Shootout \d+:\d{2}$/.test(ref.clock?.label||''))return ref.clock.label;
 const bounds=matchPeriods[ref?.period];
 if(!bounds)return null;
 const [start,end]=bounds;
 const source=ref.clock;
 if(typeof source?.label==='string'&&/^\d+\+\d+:\d{2}$/.test(source.label))return source.label;
 const recorded=typeof source?.label==='string'?source.label.match(/^(\d+):([0-5]\d)$/):null;
 const elapsed=seconds(ref.timestamp);
 let time=null;
 if(Number.isInteger(source?.minute)&&source.minute>=start&&Number.isInteger(source.second)&&source.second>=0&&source.second<60){
  time=source.minute*60+source.second;
 }else if(recorded&&Number(recorded[1])>=start){
  time=Number(recorded[1])*60+Number(recorded[2]);
 }else if(elapsed!==null){
  time=start*60+Math.floor(elapsed);
 }
 if(time===null)return null;
 const minute=Math.floor(time/60),second=time%60;
 const label=time>end*60?`${end}+${minute-end}`:String(minute).padStart(2,'0');
 return label+':'+String(second).padStart(2,'0');
}
function eventClock(ref){return matchClock(ref)??clock(ref?.timestamp);}
function timeLabel(ref){
 const match=matchClock(ref),elapsed=clock(ref?.timestamp);
 if(ref.period===5&&match)return match;
 return period(ref.period)+' · '+(match?match+' match clock':elapsed+(elapsed==='Time unavailable'?'':' into this period'));
}
function words(key){
 const label=String(key??'').replaceAll('_',' ').trim().replace(/\s+/g,' ');
 return label?label[0].toUpperCase()+label.slice(1):'Measurement';
}
function metricLabel(key){
 const radius=/^observed_defenders_within_(\d+(?:[._]\d+)?)_units$/.exec(key)?.[1];
 if(radius)return `Visible defenders within ${radius.replace('_','.')} pitch-map units of the action`;
 return Object.hasOwn(metricLabels,key)?metricLabels[key]:words(key);
}
function metricUnit(key,unit){
 if(/^observed_defenders_within_/.test(key)||key==='observed_defenders_near_recorded_pass_segment')return 'defenders';
 return Object.hasOwn(metricUnits,unit)?metricUnits[unit]:unit||'';
}
function reportedMinute(ref){const c=ref?.clock;if(!c?.label||ref.period===5)return null;const end={1:45,2:90,3:105,4:120}[ref.period],n=c.minute+1;return end&&n>end?end+'+'+(n-end)+'′':n+'′';}
function incidentLabel(m){const min=reportedMinute(m);return min?`${min} · ${period(m.period)}`:`${eventClock(m)} · ${period(m.period)}`;}
function broadcastClock(start,end,clip){
 const label=ref=>ref.matchClock||clock(ref.timestamp)+' · '+period(ref.period);
 if(end)return label(start)+' – '+label(end);
 return label(start)+(clip?' · 5 s before to 7 s after':'');
}
function sequence(candidate,index){const p=candidate.panels;return `Sequence ${index+1} · ${period(p.T0.period)}, ${eventClock(p.T0)}–${eventClock(p.T2)}`;}
function pressure(code){return ({RECORDED_TRUE:'Marked as under pressure in the data',RECORDED_FALSE:'Not marked as under pressure. This does not prove there was no pressure.',NOT_RECORDED:'Pressure was not recorded. We do not know from this field.'})[code]||'Pressure information is unavailable.';}
function action(value){return ({Pass:'Pass',Carry:'Moving with the ball','Ball Receipt*':'Receiving the ball','Ball Recovery':'Recovering the ball',Interception:'Interception',Shot:'Shot',Duel:'Duel','50/50':'Contested ball'})[value]||value||'Action unavailable';}
function intent(value){return ({shape:'visible defenders and spacing',pressure:'recorded pressure information',defender_motion:'limits on player movement',carry:'recorded ball-carry actions',pass_travel:'recorded pass travel',pass_geometry:'observed passing geometry',shot:'recorded shots and outcomes',result:'recorded actions and outcomes',factors:'possible tactical factors',refuse:'unsupported certainty',outside:'outside football scope',abstain:'unclear request'})[value]||'unavailable focus';}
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
const questionStarters={
 fullMatch:[
  ['⏱️','What happened around minute 46:20?'],
  ['👥','Which players were involved in fouls, free kicks, or corners?'],
  ['📋','Summarize the goals, cards, offsides, and set pieces in this match.'],
  ['⚡','How did both teams create attacking chances in the second half?'],
  ['🚩','Which players were caught offside, and when did those moments happen?'],
  ['🎯','Who produced the key shots, free kicks, and set-piece deliveries?'],
  ['🛡️','How did defensive shape and transitions shift before major chances?'],
  ['⏳','What were the decisive moments in stoppage time or extra time?']
 ],
 sequence:[
  ['🧭','Walk through how this attacking transition unfolded from Start to End.'],
  ['🛡️','How did defensive compactness and spacing change across the sequence?'],
  ['🏃','How much space and nearby pressure did the ball carrier face?'],
  ['🎯','Which passing lanes opened up during the key progression moment?'],
  ['📊','What do the spatial measurements and football research suggest here?'],
  ['🔄','Compare the visible team shape at the start versus the end snapshot.']
 ]
};
const analysisCopy=Object.freeze({
 fullMatch:Object.freeze({cta:'Analyze full match',placeholder:'Ask about 90 or 120 minutes, including stoppage time (46:20 or 45+2)…'}),
 sequence:Object.freeze({cta:'Analyze selected sequence',placeholder:'Ask about the Start, Middle or End of this sequence…'})
});
const answerCopy=Object.freeze({
 online:'The local Qwen model uses match evidence and available research.',
 offline:'The local AI is offline. Answers will use the recorded match evidence.',
 grounded:'EVIDENCE-GROUNDED',
 fallback:'VERIFIED SUMMARY'
});
const playerQuestions=Object.freeze({
 GK:'saves, distribution, and key goalkeeping moments',
 DEF:'defensive actions, passing, and key moments',
 MID:'passing, assists, chance creation, and key moments',
 FWD:'goals, assists, shots, and key moments'
});
function playerQuestion(player){
 return player.used?"Analyze "+player.full_name+"'s "+(playerQuestions[player.role_group]||playerQuestions.FWD)+" in this match.":
  "Did "+player.full_name+" play in this match?";
}
function layerLabel(index){return 'Layer '+(index+1);}
const api=Object.freeze({questionStarters,analysisCopy,answerCopy,playerQuestion,layerLabel,panel,period,clock,matchClock,eventClock,timeLabel,reportedMinute,incidentLabel,broadcastClock,duration,sequence,pressure,action,intent,plainDraft,metricLabel,metricUnit});
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.FootballLanguage=api;
})(typeof window==='undefined'?globalThis:window);
