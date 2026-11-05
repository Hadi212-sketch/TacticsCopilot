/* Local, observed-only D3 sequence explorer. D3 itself is pinned in d3.min.js. */
(function(root){
'use strict';
const d3=root.d3,L=root.FootballLanguage;
const labels=['Start','Middle','End'];
const colours=['#81e8d5','#b9f36d','#ffc86b'];
const friendlyUnits={observed_rows:'players',StatsBomb_coordinate_units:'pitch-map units',
 StatsBomb_coordinate_units_squared:'squared pitch-map units',percent:'%'};
const supplementalLabels={
 observed_defending_y_span:'Visible group span · source y',
 observed_defending_x_span:'Visible group span · source x',
 camera_pitch_coverage_percent:'Camera coverage of pitch',
 local_window_camera_coverage_percent:'Camera coverage near action',
 recorded_pass_segment_length:'Recorded pass length',
 observed_defenders_near_recorded_pass_segment:'Visible defenders near pass path',
 nearest_observed_defender_to_recorded_pass_segment:'Nearest visible defender to pass path'
};
let config={onSelect:()=>{}};
let model=[];
let chartMetrics=[];
let yaw=-.38,tilt=.72,zoom=1,lassoEnabled=false,selectedRows=new Set(),drag=null,dragFrame=0,activeIndex=0;
let activeBrush=null;

function reduced(){return root.matchMedia?.('(prefers-reduced-motion: reduce)').matches||false;}
function transition(selection){return reduced()?selection:selection.transition('evidence').duration(270).ease(d3.easeCubicOut);}
function numberText(value){return typeof value==='number'&&Number.isFinite(value)?new Intl.NumberFormat('en',{maximumFractionDigits:2}).format(value):'Unavailable';}
function sourceName(index){return L?.panel?.(['T0','T1','T2'][index])||labels[index];}
function validView(presentation,panel,index){
 const view=presentation?.spatial_view,s=view?.source,v=view?.visibility;
 if(!view||s?.event_uuid!==panel?.source?.event_uuid||s?.match_id!==panel?.source?.match_id||!Array.isArray(view.observed_players)||!Array.isArray(v?.camera_polygon)||v.camera_polygon.length<4)return null;
 if(v.camera_polygon[0]?.[0]!==v.camera_polygon.at(-1)?.[0]||v.camera_polygon[0]?.[1]!==v.camera_polygon.at(-1)?.[1])return null;
 if(view.observed_players.some(p=>!Number.isInteger(p.source_row_index)||!Array.isArray(p.location)||p.location.length!==2||
   p.location.some(n=>typeof n!=='number'||!Number.isFinite(n))||p.location[0]<0||p.location[0]>120||p.location[1]<0||p.location[1]>80||['actor','teammate','keeper'].some(k=>typeof p[k]!=='boolean')))return null;
 if(v.camera_polygon.some(p=>!Array.isArray(p)||p.length!==2||p.some(n=>typeof n!=='number'||!Number.isFinite(n))))return null;
 return view;
}
function addMetric(key,label,unit,values,definition,limitation='Each value describes one saved observation only.',kind='dot'){
 if(!chartMetrics.some(m=>m.key===key))chartMetrics.push({key,label,unit,values,definition,limitation,kind});
}
function metricData(result,presentation,panels){
 chartMetrics=[];
 const claims=result?.numeric_claims||[];
 const core=[
  ['observed_defending_outfield_count','Visible defending outfield players','players','Camera-observed opposing outfield rows. This is not the complete defensive team.','bar'],
  ['nearest_observed_defender_distance','Nearest visible defender to the action player','pitch-map units','Distance to the nearest observed opposing outfield row; this is not necessarily the nearest defender on the pitch and is not metres.','dot'],
  ['observed_defending_cohort_hull_area','Area around the visible defending group','squared pitch-map units','Hull area of distinct observed opponent outfield locations; not whole-team compactness.','bubble']
 ];
 for(const [key,label,unit,definition,kind] of core){
  const values=panels.map(panel=>{const c=claims.find(x=>x.metric_key===key&&x.source?.event_uuid===panel.source?.event_uuid);return c?.availability==='AVAILABLE'&&typeof c.value==='number'&&Number.isFinite(c.value)?c.value:null;});
  addMetric(key,label,unit,values,definition,'Each value describes one saved observation only.',kind);
 }
 const views=panels.map((panel,i)=>validView(presentation?.[i],panel,i));
 const countValues=(selector)=>views.map(view=>view?view.observed_players.filter(selector).length:null);
 addMetric('camera_visible_total','All player markers visible','players',countValues(()=>true),'Camera-covered, on-pitch player rows in this one frame. Anonymous rows are not persistent player identities.','This is a camera-visible count, not a full-team total.','bar');
 addMetric('camera_visible_action_team','Visible markers · action team','players',countValues(p=>p.actor||p.teammate),'Event actor plus rows with teammate=true relative to this event.','This is a camera-visible count, not a full-team total.','bar');
 addMetric('camera_visible_opponents','Visible opposing outfield markers','players',countValues(p=>!p.actor&&!p.teammate&&!p.keeper),'Rows with teammate=false and keeper=false inside the observed camera view; a flagged event actor is not counted as an opponent.','This is a camera-visible count, not a full-team total.','bar');
 addMetric('camera_visible_goalkeepers','Visible goalkeeper markers','keepers',countValues(p=>p.keeper),'Goalkeeper-flagged rows inside the observed camera view; not goalkeeper presence on the full pitch.','This is a camera-visible count, not goalkeeper presence on the full pitch.','bar');
 const compositions=views.map(view=>view?[
  {name:'Action team',value:view.observed_players.filter(p=>!p.keeper&&(p.actor||p.teammate)).length},
  {name:'Opponents',value:view.observed_players.filter(p=>!p.keeper&&!p.actor&&!p.teammate).length},
  {name:'Goalkeepers',value:view.observed_players.filter(p=>p.keeper).length}
 ]:null);
 addMetric('camera_visible_composition','Visible marker mix','observed rows',compositions,'Each ring divides camera-observed rows into action-team markers, opposing markers and goalkeeper markers.','Composition is limited to rows inside that panel’s camera view. Anonymous rows are not identities.','donut');
 const supplemental=result?.supplemental_geometry||[];
 const extraKeys=new Set(supplemental.flatMap(row=>(row.measurements||[]).map(m=>m.key)));
 for(const key of extraKeys){
  const entries=panels.map(panel=>{
   const row=supplemental.find(x=>x.source?.event_uuid===panel.source?.event_uuid);
   return (row?.measurements||[]).find(m=>m.key===key);
  });
  const exemplar=entries.find(Boolean),values=entries.map(m=>m?.status==='AVAILABLE'&&typeof m.value==='number'&&Number.isFinite(m.value)?m.value:null);
  if(!exemplar)continue;
  const radius=key.match(/^observed_defenders_within_(.+)_units$/)?.[1];
  const label=radius?`Visible defenders within ${radius} pitch-map units of action`:supplementalLabels[key]||key.replaceAll('_',' ');
  const kind=key.includes('coverage_percent')?'gauge':/^observed_defenders_within_/.test(key)||key.includes('near_recorded_pass_segment')?'bar':'dot';
  addMetric(key,label,friendlyUnits[exemplar.unit]||exemplar.unit,values,exemplar.definition||'Experimental single-view geometry.',exemplar.limitation||'Interpret as a panel-local observation only.',kind);
 }
 const spanRows=panels.map(panel=>supplemental.find(x=>x.source?.event_uuid===panel.source?.event_uuid));
 const spanValue=(row,key)=>{const m=(row?.measurements||[]).find(x=>x.key===key);return m?.status==='AVAILABLE'&&typeof m.value==='number'&&Number.isFinite(m.value)?m.value:null;};
 const footprint=spanRows.map(row=>({x:spanValue(row,'observed_defending_x_span'),y:spanValue(row,'observed_defending_y_span')}));
 if(footprint.some(p=>typeof p.x==='number'&&typeof p.y==='number'))
  addMetric('observed_group_footprint','Visible group footprint','pitch-map units',footprint,'One point per panel: horizontal visible-group span on x and vertical span on y. This is a bounding-box description of visible rows, not team shape.','Points are separate panel summaries; no line or player tracking connects them.','scatter');
 const radii=[...extraKeys].map(key=>{const match=key.match(/^observed_defenders_within_(.+)_units$/);return match?{key,radius:Number(match[1].replace('_','.'))}:null;}).filter(x=>x&&Number.isFinite(x.radius)).sort((a,b)=>a.radius-b.radius);
 if(radii.length){
  const values=panels.map(panel=>{const row=supplemental.find(x=>x.source?.event_uuid===panel.source?.event_uuid);return radii.map(r=>{const m=(row?.measurements||[]).find(x=>x.key===r.key);return m?.status==='AVAILABLE'&&typeof m.value==='number'&&Number.isFinite(m.value)?m.value:null;});});
  if(values.some(panel=>panel.some(v=>typeof v==='number'))){addMetric('local_defenders_by_radius','Visible defenders by distance','players',values,'Heatmap of camera-observed opposing outfield rows within each listed pitch-map radius of the event actor.','Distance bands describe location only; they do not establish pressure. Each row is one snapshot.','heatmap');chartMetrics.at(-1).radiusLabels=radii.map(r=>String(r.radius));}
 }
 return views;
}
function project(x,y,index){
 const dx=x-60,dy=y-40,c=Math.cos(yaw),s=Math.sin(yaw),rx=dx*c-dy*s,ry=dx*s+dy*c;
 const depth=(index-1)*108,foreshortening=Math.sin(tilt),height=Math.cos(tilt);
 return [430+(rx*2.95+depth*.74)*zoom,263+(ry*1.9*foreshortening-depth*height*.68)*zoom];
}
function pathPoints(points,index,close=false){
 const coords=points.map(p=>project(p[0],p[1],index));
 if(close&&coords.length)coords.push(coords[0]);
 return d3.line().x(p=>p[0]).y(p=>p[1])(coords)||'';
}
function pressureLabel(code){return ({RECORDED_TRUE:'Pressure marked',RECORDED_FALSE:'Not marked under pressure',NOT_RECORDED:'No pressure marker recorded'})[code]||'Pressure unavailable';}
function updateSelectedStyle(){
 const svg=d3.select('#spatial-scene');
 svg.selectAll('.spatial-player').classed('lasso-selected',d=>selectedRows.has(`${d.panel}:${d.player.source_row_index}`));
 const count=selectedRows.size,button=document.getElementById('spatial-clear-selection');
 if(button)button.hidden=!count;
 const status=document.getElementById('lasso-status');
 if(status)status.textContent=count?`${count} anonymous row${count===1?'':'s'} highlighted in ${labels[activeIndex]}. Selection is limited to this snapshot.`:lassoEnabled?'Drag a rectangle over the active snapshot to highlight visible rows.':'Lasso off · drag the diagram to rotate it.';
}
function renderStack(){
 const node=document.getElementById('spatial-scene');if(!node)return;
 if(!d3){node.textContent='Interactive diagram unavailable.';return;}
 const svg=d3.select(node);
 const data=model.map((item,index)=>({index,panel:item.panel,view:item.view})).filter(d=>d.view);
 svg.attr('class',lassoEnabled?'lasso-enabled':'rotate-enabled').attr('aria-label','Three separate observed snapshots, stacked as layers. No player identity links or movement paths are shown.');
 const valid=data.length;
 const emptyBinding=svg.selectAll('.spatial-empty').data(valid?[]:[1]);
 emptyBinding.exit().remove();
 emptyBinding.enter().append('text').attr('class','spatial-empty').attr('x',430).attr('y',265).attr('text-anchor','middle')
  .merge(emptyBinding).text('The authenticated view coordinates are unavailable for this result.');
 const enter=group=>{
  group.append('polygon').attr('class','pitch-plane');
  group.append('path').attr('class','pitch-marking');
  group.append('path').attr('class','pitch-center-circle');
  group.append('path').attr('class','camera-boundary');
  group.append('text').attr('class','layer-label');
  group.append('text').attr('class','layer-subtitle');
  group.append('g').attr('class','players');
  return group;
 };
 // Layers have a stable T0/T1/T2 order. Use explicit enter/update/exit so the
 // scene never depends on selection.order()'s compareDocumentPosition call.
 const layerBinding=svg.selectAll('.spatial-layer').data(data,d=>d.index);
 layerBinding.exit().remove();
 const groups=layerBinding.enter().append('g').attr('class','spatial-layer').call(enter).merge(layerBinding);
 groups.each(function(d){
  const layer=d3.select(this),view=d.view,polygon=view.visibility.camera_polygon;
  const floor=[[0,0],[120,0],[120,80],[0,80]],mid=[[60,0],[60,80]],circle=[];
  for(let j=0;j<=48;j++){const a=2*Math.PI*j/48;circle.push([60+10*Math.cos(a),40+10*Math.sin(a)]);}
  const labelPoint=project(0,0,d.index),moment=L?.panel?.(d.panel.panel)||labels[d.index],clock=L?.eventClock?.(d.panel.source)||'time unavailable';
  const pressure=pressureLabel(d.panel.pressure);
  const issues=(view.source_issues||[]).map(x=>x.code);
  layer.classed('is-focused',d.index===activeIndex).classed('has-source-issues',issues.length>0)
    .attr('aria-label',`${moment}, ${d.panel.action}, ${clock}. ${view.observed_players.length} observed rows. ${issues.length?'Source review warning present.':'No source issue code.'}`);
  const [focusX,focusY]=project(60,40,d.index),scale=d.index===activeIndex?1.045:.985;
  transition(layer).attr('transform',`translate(${focusX*(1-scale)},${focusY*(1-scale)}) scale(${scale})`)
    .style('opacity',d.index===activeIndex?1:.56);
  transition(layer.select('.pitch-plane')).attr('points',floor.map(p=>project(p[0],p[1],d.index).join(',')).join(' '));
  transition(layer.select('.pitch-marking')).attr('d',pathPoints(mid,d.index,false));
  transition(layer.select('.pitch-center-circle')).attr('d',pathPoints(circle,d.index,true));
  transition(layer.select('.camera-boundary')).attr('d',pathPoints(polygon,d.index,true));
  transition(layer.select('.layer-label')).attr('x',labelPoint[0]-8).attr('y',labelPoint[1]-18).text(`${moment} · ${clock}`);
  transition(layer.select('.layer-subtitle')).attr('x',labelPoint[0]-8).attr('y',labelPoint[1]-2).text(`${d.panel.action} · ${pressure}${issues.length?' · REVIEW FLAG':''}`);
  const playerRows=view.observed_players.map(player=>({panel:d.index,player}));
  const markBinding=layer.select('.players').selectAll('.spatial-player').data(playerRows,p=>`${p.panel}:${p.player.source_row_index}`);
  markBinding.exit().remove();
  const marks=markBinding.enter().append('circle').attr('class','spatial-player')
   .attr('cx',p=>project(p.player.location[0],p.player.location[1],d.index)[0])
   .attr('cy',p=>project(p.player.location[0],p.player.location[1],d.index)[1]).attr('r',0).attr('opacity',0)
   .merge(markBinding);
  marks.each(function(p){
   const xy=project(p.player.location[0],p.player.location[1],d.index),role=p.player.actor?'Action player':p.player.keeper?'Goalkeeper marker':p.player.teammate?'Action-team marker':'Opposing outfield marker';
   const mark=d3.select(this).attr('data-panel',d.index).attr('data-row',p.player.source_row_index)
    .attr('aria-label',`${role}, visible in ${moment} only. Anonymous source row.`).attr('tabindex',0)
    .classed('is-actor',p.player.actor).classed('is-keeper',p.player.keeper)
    .classed('is-teammate',p.player.teammate).classed('is-opponent',!p.player.actor&&!p.player.teammate&&!p.player.keeper);
   transition(mark).attr('cx',xy[0]).attr('cy',xy[1]).attr('r',p.player.actor?8:6).attr('opacity',1);
   mark.on('click',()=>config.onSelect(p.panel)).on('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();config.onSelect(p.panel);}})
    .on('pointerenter.tooltip',event=>{const tip=document.getElementById('spatial-tooltip'),wrap=document.querySelector('.spatial-scene-wrap');if(!tip||!wrap)return;const rect=wrap.getBoundingClientRect();tip.textContent=`${role} · ${moment} snapshot · anonymous row ${p.player.source_row_index}; not matched across views.`;tip.hidden=false;tip.style.left=`${Math.max(8,Math.min(rect.width-270,event.clientX-rect.left+12))}px`;tip.style.top=`${Math.max(8,Math.min(rect.height-56,event.clientY-rect.top-6))}px`;})
    .on('pointerleave.tooltip',()=>{const tip=document.getElementById('spatial-tooltip');if(tip)tip.hidden=true;});
   const titleBinding=mark.selectAll('title').data([p]);
   titleBinding.exit().remove();
   titleBinding.enter().append('title').merge(titleBinding)
    .text(`${role} · ${moment} snapshot · anonymous row ${p.player.source_row_index}. This row is not matched across snapshots.`);
  });
 });
 svg.selectAll('.spatial-brush').remove();
 activeBrush=null;
 if(lassoEnabled&&valid){
  activeBrush=d3.brush().extent([[34,22],[826,513]]).on('end',event=>{
   if(!event.selection){selectedRows.clear();updateSelectedStyle();return;}
   const [[x0,y0],[x1,y1]]=event.selection,active=model[activeIndex];selectedRows.clear();
   if(active?.view)for(const player of active.view.observed_players){const xy=project(player.location[0],player.location[1],activeIndex);if(xy[0]>=x0&&xy[0]<=x1&&xy[1]>=y0&&xy[1]<=y1)selectedRows.add(`${activeIndex}:${player.source_row_index}`);}
   updateSelectedStyle();
  });
  svg.append('g').attr('class','spatial-brush').call(activeBrush);
 }
 const axisBinding=svg.selectAll('.scene-axis-note').data([1]);
 axisBinding.exit().remove();
 axisBinding.enter().append('text').attr('class','scene-axis-note').merge(axisBinding)
  .attr('x',27).attr('y',526)
  .text('StatsBomb x 0–120 · y 0–80. Depth is only the displayed Start/Middle/End layer; no 3D player position is measured.');
 svg.on('pointerdown.rotate',event=>{
  if(lassoEnabled||event.button!==0)return;
  if(event.target.closest?.('.spatial-player'))return;
  drag={x:event.clientX,y:event.clientY};svg.node().setPointerCapture?.(event.pointerId);svg.style('cursor','grabbing');
 }).on('pointermove.rotate',event=>{
  if(!drag||lassoEnabled)return;
  const dx=event.clientX-drag.x,dy=event.clientY-drag.y;drag={x:event.clientX,y:event.clientY};
  yaw+=dx*.009;tilt=Math.max(.35,Math.min(1.25,tilt+dy*.005));
  if(!dragFrame)dragFrame=requestAnimationFrame(()=>{dragFrame=0;renderStack();});
 }).on('pointerup.rotate pointercancel.rotate',()=>{drag=null;svg.style('cursor',lassoEnabled?'crosshair':'grab');});
 svg.on('wheel.zoom',event=>{if(lassoEnabled)return;event.preventDefault();zoom=Math.max(.78,Math.min(1.32,zoom*(event.deltaY<0?1.08:.92)));updateZoomLabel();renderStack();});
 svg.style('cursor',lassoEnabled?'crosshair':'grab');
 updateZoomLabel();
 svg.selectAll('.spatial-player').classed('lasso-selected',p=>selectedRows.has(`${p.panel}:${p.player.source_row_index}`));
 updateSelectedStyle();
}
function renderMetricChart(){
 const node=document.getElementById('metric-chart'),picker=document.getElementById('metric-picker'),definition=document.getElementById('metric-definition');
 if(!node||!picker)return;
 if(!d3){node.textContent='Interactive chart unavailable.';return;}
 const svg=d3.select(node),previous=picker.value;picker.replaceChildren();
 for(const metric of chartMetrics){const option=document.createElement('option');option.value=metric.key;option.textContent=metric.label;picker.append(option);}
 const chosen=chartMetrics.some(m=>m.key===previous)?previous:chartMetrics[0]?.key||'';picker.value=chosen;
 const metric=chartMetrics.find(m=>m.key===chosen);svg.selectAll('*').remove();
 if(!metric){svg.append('text').attr('x',430).attr('y',160).attr('text-anchor','middle').text('No verified measurement is available for this result.');definition.textContent='Unavailable values are left blank; no estimates are inserted.';return;}
 definition.textContent=metric.definition+' '+metric.limitation;
 const W=860,H=330,margin={top:48,right:46,bottom:63,left:92},bottom=H-margin.bottom;
 const rows=labels.map((label,i)=>({label,index:i,value:metric.values[i],panel:model[i]?.panel}));
 const selectRow=d=>config.onSelect(d.index),numeric=rows.filter(d=>typeof d.value==='number'&&Number.isFinite(d.value));
 const typeNames={bar:'BAR CHART',dot:'DOT PLOT',bubble:'AREA BUBBLES',scatter:'SCATTER PLOT',donut:'VISIBLE-ROW MIX',heatmap:'DISTANCE HEATMAP',gauge:'COVERAGE GAUGE'};
 svg.append('text').attr('class','metric-chart-type').attr('x',margin.left).attr('y',23).text(typeNames[metric.kind]||'PANEL COMPARISON');
 const unavailable=(x,y)=>svg.append('text').attr('class','metric-missing').attr('x',x).attr('y',y).attr('text-anchor','middle').text('Unavailable');
 if(metric.kind==='bar'){
  const max=d3.max(numeric,d=>d.value)||0,x=d3.scaleBand().domain(labels).range([margin.left,W-margin.right]).padding(.38),y=d3.scaleLinear().domain([0,max>0?max*1.18:1]).nice().range([bottom,margin.top+10]);
  svg.append('g').attr('class','metric-grid').attr('transform',`translate(${margin.left},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W-margin.left-margin.right)).tickFormat(d3.format('~g')));
  svg.append('g').attr('class','metric-axis').attr('transform',`translate(0,${bottom})`).call(d3.axisBottom(x));
  svg.append('text').attr('class','metric-axis-title').attr('x',margin.left).attr('y',margin.top-10).text(metric.unit);
  svg.append('rect').attr('class','metric-focus-band').attr('x',x(labels[activeIndex])).attr('y',margin.top).attr('width',x.bandwidth()).attr('height',bottom-margin.top).attr('rx',14);
  const bars=svg.selectAll('.metric-bar').data(rows,d=>d.index).join('rect').attr('class','metric-bar').attr('x',d=>x(d.label)).attr('width',x.bandwidth()).attr('y',y(0)).attr('height',0).attr('fill',d=>colours[d.index]).attr('rx',10).attr('tabindex',0).attr('role','button').attr('aria-label',d=>`${d.label}: ${numberText(d.value)} ${metric.unit}. Select this snapshot.`).on('click keydown',function(event,d){if(event.type==='keydown'&&!['Enter',' '].includes(event.key))return;if(event.type==='keydown')event.preventDefault();selectRow(d);});
  bars.selectAll('title').data(d=>[d]).join('title').text(d=>`${d.label}: ${numberText(d.value)} ${metric.unit}${d.panel?.source?.event_uuid?' · '+d.panel.source.event_uuid:''}`);
  transition(bars).attr('y',d=>typeof d.value==='number'?y(d.value):y(0)).attr('height',d=>typeof d.value==='number'?Math.max(0,y(0)-y(d.value)):0);
  svg.selectAll('.metric-value').data(rows,d=>d.index).join('text').attr('class','metric-value').attr('x',d=>x(d.label)+x.bandwidth()/2).attr('y',d=>typeof d.value==='number'?y(d.value)-10:y(0)-12).attr('text-anchor','middle').text(d=>typeof d.value==='number'?`${numberText(d.value)} ${metric.unit}`:'Unavailable');
  transition(svg.select('.metric-focus-band')).attr('x',x(labels[activeIndex]));
 }else if(metric.kind==='dot'){
  const max=d3.max(numeric,d=>d.value)||0,x=d3.scaleLinear().domain([0,max>0?max*1.2:1]).nice().range([margin.left,W-margin.right]),y=d3.scalePoint().domain(labels).range([margin.top+42,bottom-20]).padding(.5);
  svg.append('g').attr('class','metric-grid').attr('transform',`translate(0,${bottom})`).call(d3.axisBottom(x).ticks(5).tickSize(-(bottom-margin.top-30)).tickFormat(d3.format('~g')));
  svg.append('g').attr('class','metric-axis').attr('transform',`translate(${margin.left},0)`).call(d3.axisLeft(y));
  svg.append('text').attr('class','metric-axis-title').attr('x',margin.left).attr('y',margin.top+17).text(metric.unit);
  svg.selectAll('.metric-stem').data(numeric).join('line').attr('class','metric-stem').attr('x1',x(0)).attr('x2',d=>x(d.value)).attr('y1',d=>y(d.label)).attr('y2',d=>y(d.label)).attr('stroke',d=>colours[d.index]).attr('stroke-width',3).attr('stroke-linecap','round').attr('opacity',.52);
  const dots=svg.selectAll('.metric-dot').data(rows,d=>d.index).join('circle').attr('class','metric-dot').attr('cx',d=>typeof d.value==='number'?x(d.value):W-margin.right).attr('cy',d=>y(d.label)).attr('r',d=>typeof d.value==='number'?10:0).attr('fill',d=>colours[d.index]).attr('tabindex',d=>typeof d.value==='number'?0:-1).attr('role','button').attr('aria-label',d=>`${d.label}: ${numberText(d.value)} ${metric.unit}. Select this snapshot.`).on('click',(_,d)=>selectRow(d)).on('keydown',(event,d)=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(d);}});
  dots.append('title').text(d=>`${d.label}: ${numberText(d.value)} ${metric.unit}`);
  svg.selectAll('.metric-value').data(rows).join('text').attr('class','metric-value').attr('x',d=>typeof d.value==='number'?Math.min(W-margin.right,x(d.value)+15):W-margin.right).attr('y',d=>y(d.label)+4).attr('text-anchor',d=>typeof d.value==='number'?'start':'end').text(d=>typeof d.value==='number'?numberText(d.value):'Unavailable');
 }else if(metric.kind==='bubble'){
  const max=d3.max(numeric,d=>d.value)||0,radius=d3.scaleSqrt().domain([0,max||1]).range([0,55]),x=d3.scalePoint().domain(labels).range([margin.left+85,W-margin.right-85]).padding(.5),cy=170;
  svg.append('text').attr('class','metric-axis-title').attr('x',W/2).attr('y',H-23).attr('text-anchor','middle').text(`Circle area represents ${metric.unit}`);
  const bubbles=svg.selectAll('.metric-bubble').data(rows,d=>d.index).join('circle').attr('class','metric-bubble').attr('cx',d=>x(d.label)).attr('cy',cy).attr('r',d=>typeof d.value==='number'?Math.max(3,radius(d.value)):0).attr('fill',d=>colours[d.index]).attr('fill-opacity',.76).attr('stroke','#eaf4e7').attr('stroke-opacity',.45).attr('stroke-width',1.5).attr('tabindex',d=>typeof d.value==='number'?0:-1).attr('role','button').attr('aria-label',d=>`${d.label}: ${numberText(d.value)} ${metric.unit} of visible defender hull area. Select this snapshot.`).on('click',(_,d)=>selectRow(d)).on('keydown',(event,d)=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(d);}});
  bubbles.append('title').text(d=>`${d.label}: ${numberText(d.value)} ${metric.unit} · visible cohort only`);
  svg.selectAll('.metric-bubble-label').data(rows).join('text').attr('class','metric-value metric-bubble-label').attr('x',d=>x(d.label)).attr('y',cy+76).attr('text-anchor','middle').text(d=>typeof d.value==='number'?`${numberText(d.value)} ${metric.unit}`:'Unavailable');
  svg.selectAll('.metric-bubble-panel').data(rows).join('text').attr('class','metric-panel-label').attr('x',d=>x(d.label)).attr('y',58).attr('text-anchor','middle').text(d=>d.label);
 }else if(metric.kind==='scatter'){
  const points=rows.filter(d=>d.value&&Number.isFinite(d.value.x)&&Number.isFinite(d.value.y)),x=d3.scaleLinear().domain([0,120]).range([margin.left,W-margin.right]),y=d3.scaleLinear().domain([0,80]).range([bottom,margin.top+20]);
  svg.append('g').attr('class','metric-grid').attr('transform',`translate(${margin.left},0)`).call(d3.axisLeft(y).ticks(4).tickSize(-(W-margin.left-margin.right)));
  svg.append('g').attr('class','metric-axis').attr('transform',`translate(0,${bottom})`).call(d3.axisBottom(x).ticks(6));
  svg.append('text').attr('class','metric-axis-title').attr('x',(margin.left+W-margin.right)/2).attr('y',H-20).attr('text-anchor','middle').text('Visible horizontal span · source x units');
  svg.append('text').attr('class','metric-axis-title').attr('transform',`translate(23,${(margin.top+bottom)/2}) rotate(-90)`).attr('text-anchor','middle').text('Visible vertical span · source y units');
  const dots=svg.selectAll('.metric-dot').data(points).join('circle').attr('class','metric-dot').attr('cx',d=>x(d.value.x)).attr('cy',d=>y(d.value.y)).attr('r',12).attr('fill',d=>colours[d.index]).attr('tabindex',0).attr('role','button').attr('aria-label',d=>`${d.label}: visible group spans ${numberText(d.value.x)} x-units by ${numberText(d.value.y)} y-units. Select this snapshot.`).on('click',(_,d)=>selectRow(d)).on('keydown',(event,d)=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(d);}});
  dots.append('title').text(d=>`${d.label} · x span ${numberText(d.value.x)} · y span ${numberText(d.value.y)} · separate snapshot`);
  rows.filter(d=>!points.some(p=>p.index===d.index)).forEach(d=>unavailable(W-margin.right,margin.top+36+d.index*22));
 }else if(metric.kind==='donut'){
  const palette=['#70d6bd','#ff986f','#f4d477'],arc=d3.arc().innerRadius(25).outerRadius(49),pie=d3.pie().sort(null).value(d=>d.value);
  rows.forEach((row,index)=>{const cx=235+index*195,cy=150,total=Array.isArray(row.value)?row.value.reduce((sum,d)=>sum+d.value,0):0;svg.append('text').attr('class','metric-panel-label').attr('x',cx).attr('y',63).attr('text-anchor','middle').text(row.label);
   if(!Array.isArray(row.value)||!total){unavailable(cx,cy+5);return;}
   const group=svg.append('g').attr('transform',`translate(${cx},${cy})`),slices=group.selectAll('.metric-slice').data(pie(row.value)).join('path').attr('class','metric-slice').attr('d',arc).attr('fill',(d,i)=>palette[i]).attr('stroke','#0c1914').attr('stroke-width',2).attr('tabindex',0).attr('role','button').attr('aria-label',d=>`${row.label}: ${d.data.value} visible ${d.data.name.toLowerCase()} markers. Select this snapshot.`).on('click',()=>selectRow(row));
   slices.append('title').text(d=>`${row.label}: ${d.data.value} visible ${d.data.name.toLowerCase()} markers`);group.append('text').attr('class','metric-value').attr('text-anchor','middle').attr('dy','4').text(total);group.append('text').attr('class','metric-center-label').attr('text-anchor','middle').attr('y',62).text('rows');
  });
  [['Action team',palette[0]],['Opponents',palette[1]],['Goalkeepers',palette[2]]].forEach((d,i)=>{const x=280+i*130;svg.append('circle').attr('cx',x).attr('cy',255).attr('r',5).attr('fill',d[1]);svg.append('text').attr('class','metric-legend-label').attr('x',x+10).attr('y',259).text(d[0]);});
 }else if(metric.kind==='heatmap'){
  const cols=d3.range(metric.radiusLabels?.length||0),radiusLabels=metric.radiusLabels||[],x=d3.scaleBand().domain(cols).range([margin.left+112,W-margin.right]).padding(.08),y=d3.scaleBand().domain(labels).range([margin.top+42,bottom-12]).padding(.12),nums=metric.values.flat().filter(v=>typeof v==='number'&&Number.isFinite(v)),max=d3.max(nums)||0,color=d3.scaleSequential(d3.interpolateViridis).domain([0,max||1]);
  svg.append('g').attr('class','metric-axis').attr('transform',`translate(0,${bottom-8})`).call(d3.axisBottom(x).tickFormat(i=>`${radiusLabels[i]} units`));
  svg.selectAll('.heatmap-row-label').data(labels).join('text').attr('class','metric-axis-title').attr('x',margin.left+95).attr('y',d=>y(d)+y.bandwidth()/2+4).attr('text-anchor','end').text(d=>d);
  const cells=labels.flatMap((label,i)=>(metric.values[i]||[]).map((value,j)=>({label,index:i,value,j})));svg.selectAll('.metric-heat-cell').data(cells).join('rect').attr('class','metric-heat-cell').attr('x',d=>x(d.j)).attr('y',d=>y(d.label)).attr('width',x.bandwidth()).attr('height',y.bandwidth()).attr('rx',7).attr('fill',d=>typeof d.value==='number'?color(d.value):'#25332d').attr('tabindex',d=>typeof d.value==='number'?0:-1).attr('role','button').attr('aria-label',d=>`${d.label}, within ${radiusLabels[d.j]} units: ${numberText(d.value)} visible defenders. Select this snapshot.`).on('click',(_,d)=>selectRow(d)).on('keydown',(event,d)=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(d);}});
  svg.selectAll('.metric-heat-value').data(cells).join('text').attr('class','metric-heat-value').attr('x',d=>x(d.j)+x.bandwidth()/2).attr('y',d=>y(d.label)+y.bandwidth()/2+4).attr('text-anchor','middle').text(d=>typeof d.value==='number'?d.value:'—');
 }else if(metric.kind==='gauge'){
  const background=d3.arc().innerRadius(24).outerRadius(34).startAngle(-Math.PI*.75).endAngle(Math.PI*.75),meter=d3.arc().innerRadius(24).outerRadius(34).startAngle(-Math.PI*.75);
  rows.forEach(row=>{const cx=235+row.index*195,cy=168,value=typeof row.value==='number'?Math.max(0,Math.min(100,row.value)):null;svg.append('text').attr('class','metric-panel-label').attr('x',cx).attr('y',70).attr('text-anchor','middle').text(row.label);const group=svg.append('g').attr('transform',`translate(${cx},${cy})`);group.append('path').attr('d',background()).attr('fill','#25332d');if(value!==null)group.append('path').attr('d',meter.endAngle(-Math.PI*.75+Math.PI*1.5*value/100)()).attr('fill',colours[row.index]);group.append('text').attr('class','metric-gauge-value').attr('text-anchor','middle').attr('dy','6').text(value===null?'—':`${numberText(value)}%`);group.attr('tabindex',value===null?-1:0).attr('role','button').attr('aria-label',`${row.label}: ${numberText(row.value)} percent camera coverage. Select this snapshot.`).on('click',()=>selectRow(row)).on('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(row);}});});
 }
}function bind(options){config={...config,...options};
 const scene=d3?.select('#spatial-scene');
 if(scene){scene.on('keydown.focus',event=>{if(event.target!==scene.node())return;if(event.key==='ArrowLeft'){event.preventDefault();config.onSelect(Math.max(0,activeIndex-1));}else if(event.key==='ArrowRight'){event.preventDefault();config.onSelect(Math.min(2,activeIndex+1));}});}
}
function render(result,presentation,active){
 if(active!==activeIndex)selectedRows.clear();activeIndex=active;const panels=result?.panels||[];
 model=panels.map((panel,index)=>({panel,view:validView(presentation?.[index],panel,index)}));
 metricData(result,presentation,panels);
 document.querySelectorAll('[data-spatial-panel]').forEach(button=>{const i=Number(button.dataset.spatialPanel),selected=i===activeIndex;button.setAttribute('aria-pressed',String(selected));button.classList.toggle('selected',selected);});
 renderStack();renderMetricChart();
}
function setLasso(enabled){lassoEnabled=Boolean(enabled);selectedRows.clear();const button=document.getElementById('spatial-select-mode');if(button){button.setAttribute('aria-pressed',String(lassoEnabled));button.textContent=lassoEnabled?'Lasso is on · drag to highlight':'Highlight with lasso';}renderStack();}
function clearSelection(){selectedRows.clear();if(activeBrush&&d3)d3.select('.spatial-brush').call(activeBrush.move,null);updateSelectedStyle();}
function updateZoomLabel(){const label=document.getElementById('spatial-zoom-level');if(label)label.textContent=`${Math.round(zoom*100)}%`;}
function zoomBy(factor){zoom=Math.max(.78,Math.min(1.32,zoom*factor));updateZoomLabel();renderStack();}
function resetAngle(){yaw=-.38;tilt=.72;zoom=1;updateZoomLabel();renderStack();}
function selectMetric(key){const picker=document.getElementById('metric-picker');if(picker&&[...picker.options].some(o=>o.value===key)){picker.value=key;renderMetricChart();}}
const api=Object.freeze({bind,render,setLasso,clearSelection,resetAngle,zoomBy,selectMetric});
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.TacticsVisualizations=api;
})(typeof window==='undefined'?globalThis:window);
