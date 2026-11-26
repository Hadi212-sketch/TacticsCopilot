/* Local, observed-only D3 sequence explorer. D3 itself is pinned in d3.min.js. */
(function(root){
'use strict';
const d3=root.d3,L=root.FootballLanguage;
const labels=['Start','Middle','End'];
const colours=['var(--chart-a)','var(--chart-b)','var(--chart-c)'];
let config={onSelect:()=>{},clockForSource:source=>L.eventClock(source),matchClockForSource:source=>L.matchClock(source)};
let model=[];
let fullMatch=false;
let chartMetrics=[];
let chartResizeObserver=null;
let yaw=-.38,tilt=.72,zoom=1,lassoEnabled=false,selectedRows=new Set(),drag=null,dragFrame=0,activeIndex=0;
let activeBrush=null;

function reduced(){return root.matchMedia?.('(prefers-reduced-motion: reduce)').matches||false;}
function transition(selection){return reduced()?selection:selection.transition('evidence').duration(270).ease(d3.easeCubicOut);}
function numberText(value){return typeof value==='number'&&Number.isFinite(value)?new Intl.NumberFormat('en',{maximumFractionDigits:2}).format(value):'Unavailable';}
function sourceName(index){return L?.panel?.(['T0','T1','T2'][index])||labels[index];}
function layerName(index){return fullMatch?L.layerLabel(index):sourceName(index);}
function validView(presentation,panel){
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
  const unit=L.metricUnit(key,exemplar.unit);
  const kind=unit==='%'?'gauge':unit==='defenders'||unit==='players'?'bar':'dot';
  addMetric(key,L.metricLabel(key),unit,values,exemplar.definition||'Experimental single-view geometry.',exemplar.limitation||'Interpret as a panel-local observation only.',kind);
 }
 const spanRows=panels.map(panel=>supplemental.find(x=>x.source?.event_uuid===panel.source?.event_uuid));
 const spanValue=(row,key)=>{const m=(row?.measurements||[]).find(x=>x.key===key);return m?.status==='AVAILABLE'&&typeof m.value==='number'&&Number.isFinite(m.value)?m.value:null;};
 const footprint=spanRows.map(row=>({x:spanValue(row,'observed_defending_x_span'),y:spanValue(row,'observed_defending_y_span')}));
 if(footprint.some(p=>typeof p.x==='number'&&typeof p.y==='number'))
  addMetric('observed_group_footprint','Visible group footprint','pitch-map units',footprint,'One point per panel: horizontal visible-group span on x and vertical span on y. This is a bounding-box description of visible rows, not team shape.','Points are separate panel summaries; no line or player tracking connects them.','scatter');
 const radii=[...extraKeys].map(key=>{const match=key.match(/^observed_defenders_within_(.+)_units$/);return match?{key,radius:Number(match[1].replace('_','.'))}:null;}).filter(x=>x&&Number.isFinite(x.radius)).sort((a,b)=>a.radius-b.radius);
 if(radii.length){
  const values=panels.map(panel=>{const row=supplemental.find(x=>x.source?.event_uuid===panel.source?.event_uuid);return radii.map(r=>{const m=(row?.measurements||[]).find(x=>x.key===r.key);return m?.status==='AVAILABLE'&&typeof m.value==='number'&&Number.isFinite(m.value)?m.value:null;});});
  if(values.some(panel=>panel.some(v=>typeof v==='number'))){addMetric('local_defenders_by_radius','Visible defenders by distance','defenders',values,'Heatmap of camera-observed opposing outfield rows within each listed pitch-map radius of the event actor.','Distance bands describe location only; they do not establish pressure. Each row is one snapshot.','heatmap');chartMetrics.at(-1).radiusLabels=radii.map(r=>String(r.radius));}
 }
 return views;
}
function project(x,y,index){
 const dx=x-60,dy=y-40,c=Math.cos(yaw),s=Math.sin(yaw),rx=dx*c-dy*s,ry=dx*s+dy*c;
 const depth=(index-(fullMatch?(model.length-1)/2:1))*117,foreshortening=Math.sin(tilt),height=Math.cos(tilt);
 return [430+(rx*3.75+depth*.82)*zoom,263+(ry*2.65*foreshortening-depth*height*.74)*zoom];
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
 if(status)status.textContent=count?`${count} anonymous row${count===1?'':'s'} highlighted in ${layerName(activeIndex)}. Selection is limited to this snapshot.`:lassoEnabled?'Drag a rectangle over the active snapshot to highlight visible rows.':'Lasso off · drag the diagram to rotate it.';
}
function renderStack(){
 const node=document.getElementById('spatial-scene');if(!node)return;
 if(!d3){node.textContent='Interactive diagram unavailable.';return;}
 const svg=d3.select(node);
 const data=model.map((item,index)=>({index,panel:item.panel,view:item.view})).filter(d=>d.view);
 svg.attr('class',lassoEnabled?'lasso-enabled':'rotate-enabled')
  .attr('aria-label',data.length+' recorded pitch '+(data.length===1?'snapshot.':'snapshots, stacked as layers.'));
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
  const labelPoint=project(0,0,d.index),moment=layerName(d.index),clock=config.clockForSource(d.panel.source);
  const pressure=pressureLabel(d.panel.pressure);
  const issues=(view.source_issues||[]).map(x=>x.code);
  layer.classed('is-focused',d.index===activeIndex).classed('has-source-issues',issues.length>0)
    .attr('data-period',d.panel.source.period).attr('data-timestamp',d.panel.source.timestamp)
    .attr('data-match-id',d.panel.source.match_id).attr('data-match-clock',config.matchClockForSource(d.panel.source)??'')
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
   transition(mark).attr('cx',xy[0]).attr('cy',xy[1]).attr('r',p.player.actor?10:7.5).attr('opacity',1);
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
  .text('StatsBomb x 0–120 · y 0–80 · Layer height is illustrative.');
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
 const metricSymbols={bar:'▥',dot:'↔',bubble:'◉',scatter:'⊞',donut:'◔',heatmap:'▦',gauge:'◴'};
 for(const metric of chartMetrics){const option=document.createElement('option');option.value=metric.key;option.textContent=`${metricSymbols[metric.kind]||'◇'}  ${metric.label}`;option.setAttribute('aria-label',metric.label);picker.append(option);}
 const chosen=chartMetrics.some(m=>m.key===previous)?previous:chartMetrics[0]?.key||'';picker.value=chosen;
 const metric=chartMetrics.find(m=>m.key===chosen);svg.selectAll('*').remove();
 const readout=document.getElementById('metric-readout');
 if(readout){
  readout.replaceChildren();readout.hidden=!metric||!metric.values.every(value=>value===null||typeof value==='number');
  if(!readout.hidden)labels.forEach((label,i)=>{
   const pair=document.createElement('div'),term=document.createElement('dt'),value=document.createElement('dd');
   term.textContent=label;
   const n=metric.values[i];value.textContent=Number.isFinite(n)?`${numberText(n)} ${metric.unit}`:'Unavailable';
   pair.append(term,value);readout.append(pair);
  });
 }
 if(!metric){svg.append('text').attr('x',430).attr('y',160).attr('text-anchor','middle').text('No verified measurement is available for this result.');definition.textContent='Unavailable values are left blank; no estimates are inserted.';return;}
 definition.textContent=metric.definition+' '+metric.limitation;
 const responsive=['bubble','gauge','heatmap'].includes(metric.kind);
 const W=responsive?Math.min(860,Math.max(280,node.getBoundingClientRect().width||860)):860,H=responsive&&W<440?280:330;
 const margin=responsive?{top:48,right:12,bottom:53,left:12}:{top:48,right:46,bottom:63,left:92},bottom=H-margin.bottom;
 svg.attr('viewBox',`0 0 ${W} ${H}`).classed('metric-compact-chart',responsive);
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
  const lighting=svg.append('defs');
  colours.forEach((colour,index)=>{
   const tone=lighting.append('linearGradient').attr('id','metric-bar-tone-'+index).attr('x1','0%').attr('x2','100%').attr('y2','0%');
   tone.append('stop').attr('offset','0%').attr('stop-color','color-mix(in srgb,'+colour+' 78%,white)');
   tone.append('stop').attr('offset','78%').attr('stop-color',colour);
   tone.append('stop').attr('offset','100%').attr('stop-color','color-mix(in srgb,'+colour+' 80%,black)');
  });
  const bars=svg.selectAll('.metric-bar').data(rows,d=>d.index).join('rect').attr('class','metric-bar').attr('x',d=>x(d.label)).attr('width',x.bandwidth()).attr('y',y(0)).attr('height',0).attr('fill',d=>'url(#metric-bar-tone-'+d.index+')').attr('rx',10).attr('tabindex',0).attr('role','button').attr('aria-label',d=>`${d.label}: ${numberText(d.value)} ${metric.unit}. Select this snapshot.`).on('click keydown',function(event,d){if(event.type==='keydown'&&!['Enter',' '].includes(event.key))return;if(event.type==='keydown')event.preventDefault();selectRow(d);});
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
  const max=d3.max(numeric,d=>d.value)||0,maxRadius=Math.min(55,(W-margin.left-margin.right)/3*.32),radius=d3.scaleSqrt().domain([0,max||1]).range([0,maxRadius]),x=d3.scalePoint().domain(labels).range([margin.left,W-margin.right]).padding(.5),cy=H*.49;
  svg.append('text').attr('class','metric-axis-title metric-shared-unit').attr('x',W/2).attr('y',H-20).attr('text-anchor','middle').text(`Circle area · ${metric.unit}`);
  const bubbles=svg.selectAll('.metric-bubble').data(rows,d=>d.index).join('circle').attr('class','metric-bubble').attr('cx',d=>x(d.label)).attr('cy',cy).attr('r',d=>typeof d.value==='number'?Math.max(3,radius(d.value)):0).attr('fill',d=>colours[d.index]).attr('fill-opacity',.76).attr('stroke','#eaf4e7').attr('stroke-opacity',.45).attr('stroke-width',1.5).attr('tabindex',d=>typeof d.value==='number'?0:-1).attr('role','button').attr('aria-label',d=>`${d.label}: ${numberText(d.value)} ${metric.unit} of visible defender hull area. Select this snapshot.`).on('click',(_,d)=>selectRow(d)).on('keydown',(event,d)=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(d);}});
  bubbles.append('title').text(d=>`${d.label}: ${numberText(d.value)} ${metric.unit} · visible cohort only`);
  svg.selectAll('.metric-bubble-label').data(rows).join('text').attr('class','metric-value metric-bubble-label').attr('x',d=>x(d.label)).attr('y',cy+maxRadius+34).attr('text-anchor','middle').text(d=>typeof d.value==='number'?numberText(d.value):'—');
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
  const group=svg.append('g').attr('transform',`translate(${cx},${cy})`),slices=group.selectAll('.metric-slice').data(pie(row.value)).join('path').attr('class','metric-slice').attr('d',arc).attr('fill',(d,i)=>palette[i]).attr('stroke','var(--surface)').attr('stroke-width',2).attr('tabindex',0).attr('role','button').attr('aria-label',d=>`${row.label}: ${d.data.value} visible ${d.data.name.toLowerCase()} markers. Select this snapshot.`).on('click',()=>selectRow(row)).on('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(row);}});
   slices.append('title').text(d=>`${row.label}: ${d.data.value} visible ${d.data.name.toLowerCase()} markers`);group.append('text').attr('class','metric-value').attr('text-anchor','middle').attr('dy','4').text(total);group.append('text').attr('class','metric-center-label').attr('text-anchor','middle').attr('y',62).text('rows');
  });
  [['Action team',palette[0]],['Opponents',palette[1]],['Goalkeepers',palette[2]]].forEach((d,i)=>{const x=280+i*130;svg.append('circle').attr('cx',x).attr('cy',255).attr('r',5).attr('fill',d[1]);svg.append('text').attr('class','metric-legend-label').attr('x',x+10).attr('y',259).text(d[0]);});
 }else if(metric.kind==='heatmap'){
  const cols=d3.range(metric.radiusLabels?.length||0),radiusLabels=metric.radiusLabels||[],x=d3.scaleBand().domain(cols).range([margin.left+52,W-margin.right]).padding(.08),y=d3.scaleBand().domain(labels).range([margin.top+42,bottom-12]).padding(.12),nums=metric.values.flat().filter(v=>typeof v==='number'&&Number.isFinite(v)),max=d3.max(nums)||0,color=d3.scaleSequential(d3.interpolateViridis).domain([0,max||1]);
  // Choose the higher-contrast ink for each actual cell colour, including zero/missing cells.
  const cellColour=d=>typeof d.value==='number'?color(d.value):'#25332d';
  const cellInk=d=>{const rgb=d3.rgb(cellColour(d)),linear=[rgb.r,rgb.g,rgb.b].map(v=>{const c=v/255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4;}),luminance=linear[0]*.2126+linear[1]*.7152+linear[2]*.0722;return luminance>.179?'#000000':'#ffffff';};
  svg.append('g').attr('class','metric-axis').attr('transform',`translate(0,${bottom-8})`).call(d3.axisBottom(x).tickFormat(i=>`${radiusLabels[i]} units`));
  svg.selectAll('.heatmap-row-label').data(labels).join('text').attr('class','metric-axis-title').attr('x',margin.left+44).attr('y',d=>y(d)+y.bandwidth()/2+4).attr('text-anchor','end').text(d=>d);
  const cells=labels.flatMap((label,i)=>(metric.values[i]||[]).map((value,j)=>({label,index:i,value,j})));svg.selectAll('.metric-heat-cell').data(cells).join('rect').attr('class','metric-heat-cell').attr('x',d=>x(d.j)).attr('y',d=>y(d.label)).attr('width',x.bandwidth()).attr('height',y.bandwidth()).attr('rx',7).attr('fill',d=>typeof d.value==='number'?color(d.value):'#25332d').attr('tabindex',d=>typeof d.value==='number'?0:-1).attr('role','button').attr('aria-label',d=>`${d.label}, within ${radiusLabels[d.j]} units: ${numberText(d.value)} visible defenders. Select this snapshot.`).on('click',(_,d)=>selectRow(d)).on('keydown',(event,d)=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(d);}});
  svg.selectAll('.metric-heat-value').data(cells).join('text').attr('class','metric-heat-value').style('fill',cellInk).attr('x',d=>x(d.j)+x.bandwidth()/2).attr('y',d=>y(d.label)+y.bandwidth()/2+4).attr('text-anchor','middle').attr('pointer-events','none').text(d=>typeof d.value==='number'?d.value:'—');
 }else if(metric.kind==='gauge'){
  const radius=Math.min(62,(W-margin.left-margin.right)/3*.38),background=d3.arc().innerRadius(radius*.76).outerRadius(radius).startAngle(-Math.PI*.75).endAngle(Math.PI*.75),meter=d3.arc().innerRadius(radius*.76).outerRadius(radius).startAngle(-Math.PI*.75),x=d3.scalePoint().domain(labels).range([margin.left,W-margin.right]).padding(.5);
  rows.forEach(row=>{const cx=x(row.label),cy=H*.49,value=typeof row.value==='number'?Math.max(0,Math.min(100,row.value)):null;svg.append('text').attr('class','metric-panel-label').attr('x',cx).attr('y',58).attr('text-anchor','middle').text(row.label);const group=svg.append('g').attr('class','metric-gauge').attr('transform',`translate(${cx},${cy})`);group.append('rect').attr('class','metric-gauge-target').attr('x',-radius).attr('y',-radius).attr('width',radius*2).attr('height',radius*2+38).attr('rx',12).attr('fill','transparent').attr('aria-hidden','true');group.append('path').attr('d',background()).attr('fill','var(--control-line)');if(value!==null)group.append('path').attr('d',meter.endAngle(-Math.PI*.75+Math.PI*1.5*value/100)()).attr('fill',colours[row.index]);group.append('text').attr('class','metric-gauge-value').attr('text-anchor','middle').attr('y',radius+31).text(value===null?'—':`${numberText(value)}%`);group.attr('tabindex',value===null?-1:0).attr('role','button').attr('aria-label',`${row.label}: ${numberText(row.value)} percent camera coverage. Select this snapshot.`).on('click',()=>selectRow(row)).on('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();selectRow(row);}});});
 }
}function bind(options){config={...config,...options};
 const chart=document.getElementById('metric-chart');
 if(chart&&!chartResizeObserver&&typeof ResizeObserver!=='undefined'){
  let lastWidth=0;
  chartResizeObserver=new ResizeObserver(()=>{const width=chart.getBoundingClientRect().width;if(Math.abs(width-lastWidth)>1){lastWidth=width;if(chartMetrics.length)renderMetricChart();}});
  chartResizeObserver.observe(chart);
 }
 const scene=d3?.select('#spatial-scene');
 if(scene){scene.on('keydown.focus',event=>{if(event.target!==scene.node()||!model.length)return;if(event.key==='ArrowLeft'){event.preventDefault();config.onSelect(Math.max(0,activeIndex-1));}else if(event.key==='ArrowRight'){event.preventDefault();config.onSelect(Math.min(model.length-1,activeIndex+1));}});}
}
function render(result,presentation,active,options={}){
 const matchScope=Boolean(options.fullMatch);
 if(active!==activeIndex||fullMatch!==matchScope||
    model[active]?.panel.source?.event_uuid!==presentation[active]?.source?.event_uuid)selectedRows.clear();
 fullMatch=matchScope;
 activeIndex=active;
 const panels=fullMatch?result.layers:result?.panels||presentation.map(view=>({...view,panel:view.label}));
 model=panels.map((panel,index)=>({panel,view:validView(presentation?.[index],panel)}));
 document.querySelectorAll('[data-spatial-panel]').forEach(button=>{
  const i=Number(button.dataset.spatialPanel),selected=i===activeIndex;
  button.textContent=layerName(i);
  button.hidden=fullMatch&&i>=model.length;
  button.setAttribute('aria-pressed',String(selected));
  button.classList.toggle('selected',selected);
 });
 renderStack();
 if(!fullMatch){metricData(result,presentation,panels);renderMetricChart();}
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


// The landing-page playbook is a scripted illustration with its own clock and camera.
(function(){
'use strict';
if(typeof document==='undefined')return;
const canvas=document.getElementById('touchline-pitch');
if(!canvas)return;
const ctx=canvas.getContext('2d');
if(!ctx)return;

const phase=document.getElementById('demo-phase');
const width=canvas.width,height=canvas.height,duration=9,startTime=.65;
const boardCentreX=width*.52;
const startedAt=performance.now();
const reducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)');
const defaultYaw=-.04, defaultTilt=.72, defaultMagnification=1.17;
let yaw=defaultYaw, tilt=defaultTilt, magnification=defaultMagnification, time=startTime;
let visible=true, frame=0, drag=null, lastDraw=0;
let coach=null;
let axisColor=getComputedStyle(canvas).color;

const blueStart=[[9,34],[23,12],[24,28],[24,46],[23,58],[39,17],[36,44],[47,48],[58,12],[60,31],[59,58]];
const redStart=[[99,34],[83,12],[83,27],[84,43],[84,57],[72,16],[68,31],[70,49],[56,17],[53,35],[55,56]];
const blueAdvance=[[2,0],[7,3],[8,1],[7,-1],[9,-2],[11,0],[11,-6],[14,-2],[16,3],[20,0],[14,-6]];
const redAdvance=[[1,-1],[4,4],[5,-1],[6,-5],[5,-8],[9,5],[10,-4],[9,-8],[10,-2],[12,-4],[10,-10]];
const blueKit={face:'#368de9',light:'#a5dbff',edge:'#12426e',ring:'#bde8ff'};
const redKit={face:'#ea5b55',light:'#ffc0ae',edge:'#742724',ring:'#ffd9c9'};
const steps=[
 {start:0,label:'01 / Build-up'},
 {start:2.7,label:'02 / Switch play'},
 {start:6.65,label:'03 / Finish'},
];
const clamp=(value,low,high)=>Math.min(high,Math.max(low,value));
const ease=value=>{const x=clamp(value,0,1);return x*x*(3-2*x);};
const mix=(a,b,t)=>a+(b-a)*t;
const sample=(a,b,t)=>[mix(a[0],b[0],t),mix(a[1],b[1],t)];
const field=(x,y,w,h)=>[[x,y],[x+w,y],[x+w,y+h],[x,y+h]];
const outline=(x,y,w,h)=>[...field(x,y,w,h),[x,y]];
const arc=(x,y,r,start,end)=>Array.from({length:25},(_,i)=>{
 const angle=mix(start,end,i/24);
 return [x+r*Math.cos(angle),y+r*Math.sin(angle)];
});
const goalLeft=[[0,29],[-3,29],[-3,39],[0,39]];
const goalRight=[[108,29],[111,29],[111,39],[108,39]];
const markings=[
 outline(0,0,108,68), [[54,0],[54,68]],
 outline(0,13,17,42),outline(91,13,17,42),outline(0,24,6,20),outline(102,24,6,20),
 arc(54,34,9.2,0,Math.PI*2),arc(11,34,9.2,-.86,.86),arc(97,34,9.2,Math.PI-.86,Math.PI+.86),
 arc(0,0,1.7,0,Math.PI/2),arc(108,0,1.7,Math.PI/2,Math.PI),
 arc(108,68,1.7,Math.PI,Math.PI*1.5),arc(0,68,1.7,Math.PI*1.5,Math.PI*2),
];
const turf=field(-4,-4,116,76);
const stripes=Array.from({length:9},(_,i)=>field(i*12,0,12,68));
const blueAt=(index,t)=>sample(blueStart[index],blueStart[index].map((n,i)=>n+blueAdvance[index][i]),ease(t/(index===6?2.7:7.4)));
const redAt=(index,t)=>sample(redStart[index],redStart[index].map((n,i)=>n+redAdvance[index][i]),ease(t/7.6));

function camera(){
 const cy=Math.cos(yaw),sy=Math.sin(yaw),ct=Math.cos(tilt),st=Math.sin(tilt);
 const plane=([x,y,z=0])=>{
  const u=(x-54)*cy+(y-34)*sy,v=(y-34)*cy-(x-54)*sy;
  const depth=158/(158-v*ct+z*st);
  return [u*depth,(v*st-z*ct)*depth,depth];
 };
 const bounds=[...turf,...turf.map(([x,y])=>[x,y,-3.3]),[3,76],[13,76]].map(plane);
 const xs=bounds.map(point=>point[0]),ys=bounds.map(point=>point[1]);
 const left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
 const zoom=Math.min(2.92*magnification,(width-44)/(right-left),(height-154)/(bottom-top));
 const boardCentreY=Math.min(height*.748,height-22-(bottom-top)*zoom/2);
 const centreX=boardCentreX-(left+right)*zoom/2,centreY=boardCentreY-(top+bottom)*zoom/2;
 return point=>{
  const [x,y,depth]=plane(point);
  return [centreX+x*zoom,centreY+y*zoom,depth*zoom];
 };
}
let project=camera();
function trace(points,closed=false){
 ctx.beginPath();
 ctx.moveTo(points[0][0],points[0][1]);
 for(const point of points.slice(1))ctx.lineTo(point[0],point[1]);
 if(closed)ctx.closePath();
}
function fill(points,colour){
 trace(points,true);ctx.fillStyle=colour;ctx.fill();
}
function line(points,colour,size=1){
 trace(points);ctx.strokeStyle=colour;ctx.lineWidth=size;ctx.stroke();
}
function oval(x,y,rx,ry,colour){
 ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.fillStyle=colour;ctx.fill();
}
function label(text,x,y,colour){
 ctx.fillStyle=colour;ctx.font='650 11px system-ui,sans-serif';ctx.fillText(text,x,y);
}
function arrow(path,colour,size,dashed=false){
 ctx.setLineDash(dashed?[4,6]:[]);line(path,colour,size);ctx.setLineDash([]);
 const [x,y]=path.at(-1),[px,py]=path.at(-2),a=Math.atan2(y-py,x-px),length=size*4.2;
 line([[x-Math.cos(a-.54)*length,y-Math.sin(a-.54)*length],[x,y],[x-Math.cos(a+.54)*length,y-Math.sin(a+.54)*length]],colour,size);
}
function drawPitch(project){
 ctx.clearRect(0,0,width,height);
 if(coach){
  const coachWidth=418,coachHeight=coach.height*coachWidth/coach.width;
  // Account for transparent padding when centering the visible torso.
  ctx.drawImage(coach,boardCentreX-coachWidth*.495,12,coachWidth,coachHeight);
 }
 ctx.lineCap='round';ctx.lineJoin='round';

 // The tabletop and board share one camera and touch at the board's underside.
 // A photographic foreground table cannot stay aligned during rotation or zoom.
 const table=field(-6.5,-6.5,121,81),tableTop=table.map(([x,y])=>project([x,y,-3.35])),tableEdge=table.map(([x,y])=>project([x,y,-5.5]));
 fill(tableEdge.map(([x,y])=>[x+2,y+6]),'#17201d38');
 for(let i=0;i<4;i++){const j=(i+1)%4;fill([tableTop[i],tableTop[j],tableEdge[j],tableEdge[i]],i===2?'#626866':'#777e7a');}
 const tableTone=ctx.createLinearGradient(0,tableTop[0][1],0,tableTop[2][1]);
 tableTone.addColorStop(0,'#b7bcb8');tableTone.addColorStop(1,'#949c96');
 fill(tableTop,tableTone);line([...tableTop,tableTop[0]],'#d7dcd080',.7);
 const upper=turf.map(project),lower=turf.map(([x,y])=>project([x,y,-3.3]));
 fill(lower.map(([x,y])=>[x,y+2]),'#142d2240');
 for(let i=0;i<4;i++){
  const j=(i+1)%4;
  fill([upper[i],upper[j],lower[j],lower[i]],i===2?'#174236':'#103328');
 }
 fill(upper,'#235547');
 stripes.forEach((stripe,index)=>fill(stripe.map(project),index%2?'#246550':'#205c49'));
 ctx.globalAlpha=.78;
 for(const mark of markings)line(mark.map(project),'#bfdac3',1.15);
 for(const [x,y] of [[11,34],[54,34],[97,34]]){
  const [px,py]=project([x,y]);
  oval(px,py,1.6,1.3,'#dfebe0');
 }
 ctx.globalAlpha=1;
 for(const goal of [goalLeft,goalRight]){
  const base=goal.map(project),net=goal.map(([x,y])=>project([x,y,2.7]));
  fill(net,'#dee9dd24');line(net,'#d6ece0',1.25);line(base,'#a7c7b4',1);
  goal.forEach((point,index)=>line([base[index],net[index]],'#b8dac9',.8));
 }
 const origin=project([3,76]),xAxis=project([13,76]),yAxis=project([3,69]);
 arrow([origin,xAxis],axisColor,1);arrow([origin,yAxis],axisColor,1);
 label('X',xAxis[0]+5,xAxis[1]+3,axisColor);label('Y',yAxis[0]-3,yAxis[1]-5,axisColor);
}

function curve(from,to,bend,t){
 const x=mix(from[0],to[0],t),y=mix(from[1],to[1],t)+4*bend*t*(1-t);
 return [x,y];
}
function route(project,from,to,bend,colour,dashed){
 const path=Array.from({length:21},(_,i)=>project(curve(from,to,bend,i/20)));
 arrow(path,colour,1.8,dashed);
}
function drawToken(project,position,kit,active){
 const [x,y,scale]=project(position);
 const [px,py]=project([...position,1.05]);
 const rx=2.01*scale,ry=rx*Math.sin(tilt);
 oval(x+1.6,y+2,rx*1.24,ry*1.18,'#00130e76');
 oval(x,y,rx,ry,kit.edge);
 const fillColour=ctx.createLinearGradient(px,py-ry,px,py+ry);
 fillColour.addColorStop(0,kit.light);fillColour.addColorStop(.48,kit.face);fillColour.addColorStop(1,kit.edge);
 oval(px,py,rx,ry,fillColour);
 ctx.beginPath();ctx.ellipse(px,py,rx*.94,ry*.94,0,0,Math.PI*2);ctx.lineWidth=.9;ctx.strokeStyle=kit.ring;ctx.stroke();
 if(active){
  ctx.beginPath();ctx.ellipse(px,py,rx+3,ry+2.4,0,0,Math.PI*2);ctx.lineWidth=1.2;ctx.strokeStyle='#f3f99c';ctx.stroke();
 }
}
function drawBall(project,point,lift){
 const [x,y,scale]=project(point),[px,py]=project([...point,.75+lift]);
 oval(x+1,y+1,scale*.74,scale*.51,'#06160c7d');
 const r=scale*.69;
 oval(px,py,r,r,'#f5f9e9');oval(px+.16*r,py+.23*r,r*.34,r*.33,'#435750');
}
function drawPlay(project,t){
 const buildStart=blueAt(6,0),switchFrom=blueAt(6,2.7),switchTo=blueAt(8,4.65);
 const finalTo=blueAt(9,6.65),finish=[108.9,34];
 let ball, lift=0, active=-1;
 if(t<2.7){
  ball=blueAt(6,t).map((n,i)=>n+(i===0?2.4:1.1));active=6;
  route(project,buildStart,switchFrom,0,'#9ed8ff',true);
 }else if(t<4.65){
  const progress=ease((t-2.7)/1.95);
  ball=curve(switchFrom,switchTo,-8,progress);lift=5*Math.sin(Math.PI*progress);
  route(project,switchFrom,switchTo,-8,'#dceefe',true);
 }else if(t<6.65){
  const progress=ease((t-4.65)/2);
  ball=curve(switchTo,finalTo,-3.5,progress);lift=2.8*Math.sin(Math.PI*progress);
  route(project,switchFrom,switchTo,-8,'#9ed8ff78',true);
  route(project,switchTo,finalTo,-3.5,'#dceefe',true);
 }else{
  const progress=clamp((t-6.65)/1.65,0,1);
  ball=curve(finalTo,finish,-2.4,progress);lift=2.1*Math.sin(Math.PI*progress);active=9;
  route(project,switchTo,finalTo,-3.5,'#9ed8ff78',true);
  route(project,finalTo,finish,-2.4,'#f0f58e',false);
 }
 const players=blueStart.map((_,i)=>({position:blueAt(i,t),kit:blueKit,active:i===active}))
  .concat(redStart.map((_,i)=>({position:redAt(i,t),kit:redKit,active:false})));
 players.sort((a,b)=>project(a.position)[1]-project(b.position)[1]);
 for(const player of players)drawToken(project,player.position,player.kit,player.active);
 drawBall(project,ball,lift);
}
function draw(){
 drawPitch(project);
 ctx.globalAlpha=reducedMotion.matches?1:.22+.78*Math.min(1,time/.35,(duration-time)/.52);
 drawPlay(project,time);
 ctx.globalAlpha=1;
 const current=steps.findLast(step=>time>=step.start);
 if(phase.textContent!==current.label)phase.textContent=current.label;
}
function advance(now){
 frame=0;
 if(!visible||document.hidden)return;
 if(!reducedMotion.matches||now-lastDraw>=125){
  time=(startTime+Math.max(0,now-startedAt)/1000)%duration;
  draw();
  lastDraw=now;
 }
 frame=requestAnimationFrame(advance);
}
function schedule(){
 if(frame)cancelAnimationFrame(frame);
 frame=visible&&!document.hidden?requestAnimationFrame(advance):0;
}
function turn(dx,dy){
 yaw=clamp(yaw+dx,-.56,.56);tilt=clamp(tilt+dy,.57,1.06);project=camera();draw();
}
canvas.addEventListener('pointerdown',event=>{
 if(!event.isPrimary||event.button!==0)return;
 drag={x:event.clientX,y:event.clientY};canvas.setPointerCapture(event.pointerId);
});
canvas.addEventListener('pointermove',event=>{
 if(!drag||!canvas.hasPointerCapture(event.pointerId))return;
 turn((event.clientX-drag.x)*.006,(drag.y-event.clientY)*.004);
 drag={x:event.clientX,y:event.clientY};
});
canvas.addEventListener('lostpointercapture',()=>{drag=null;});
function zoomBy(delta){
 magnification=clamp(magnification+delta,.75,1.3);
 project=camera();draw();
}
canvas.addEventListener('wheel',event=>{
 if(!event.ctrlKey)return;
 event.preventDefault();zoomBy(event.deltaY<0?.08:-.08);
},{passive:false});
canvas.addEventListener('keydown',event=>{
 if(event.key==='Home'){
  event.preventDefault();yaw=defaultYaw;tilt=defaultTilt;magnification=defaultMagnification;project=camera();draw();return;
 }
 if(['+','=','-'].includes(event.key)){
  event.preventDefault();zoomBy(event.key==='-'?-.08:.08);return;
 }
 const offsets={ArrowLeft:[-.13,0],ArrowRight:[.13,0],ArrowUp:[0,.08],ArrowDown:[0,-.08]};
 const offset=offsets[event.key];
 if(!offset)return;
 event.preventDefault();turn(...offset);
});
document.addEventListener('visibilitychange',schedule);
reducedMotion.addEventListener('change',schedule);
new MutationObserver(()=>{
 axisColor=getComputedStyle(canvas).color;
 draw();
}).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
if('IntersectionObserver' in window){
 new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;schedule();}).observe(canvas);
}
const coachArt=document.getElementById('demo-coach-art')?.textContent;
if(coachArt&&typeof createImageBitmap==='function'){
 const bytes=Uint8Array.from(atob(coachArt),character=>character.charCodeAt(0));
 createImageBitmap(new Blob([bytes],{type:'image/webp'})).then(bitmap=>{coach=bitmap;draw();}).catch(()=>{});
}
draw();schedule();
})();

// Decorative document marks are placed only in measured, unoccupied whitespace.
(function(){
'use strict';
if(typeof document==='undefined')return;
const art=document.getElementById('tactical-page-art'),marks=document.getElementById('tactical-page-marks'),main=document.querySelector('main');
if(!art||!marks||!main)return;
const ns='http://www.w3.org/2000/svg';
const protectedSelector='header,.hero-copy,.touchline-board,.pipeline,.workspace-heading,.fixture,.card,footer';
const kinds=['play','x','arrow','play-reverse','x','arrow','play','x','goal','arrow','x','play-reverse'];
let pending=0;
function render(){
 const origin=document.body.getBoundingClientRect(),width=document.documentElement.clientWidth;
 const height=Math.max(innerHeight,Math.ceil(main.getBoundingClientRect().bottom-origin.top+32));
 const box=rect=>({x:rect.left-origin.left,y:rect.top-origin.top,w:rect.width,h:rect.height});
 const visible=el=>el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden';
 const surfaces=[...document.querySelectorAll(protectedSelector)].filter(visible).map(el=>box(el.getBoundingClientRect()));
 const content=box(document.querySelector('.experience-hero').getBoundingClientRect());
 const contentTop=Math.min(...surfaces.filter(rect=>rect.y>=80).map(rect=>rect.y));
 const topLimit=contentTop-12;
 const contentBottom=main.getBoundingClientRect().bottom-origin.top-32;
 const protectedBoxes=[...surfaces];
 // Protect any loose text outside the main product panels as well.
 const walker=document.createTreeWalker(main,NodeFilter.SHOW_TEXT);
 let text;
 while((text=walker.nextNode())){
  const parent=text.parentElement;
  if(!text.textContent.trim()||parent.closest(protectedSelector+',script,style,svg'))continue;
  const range=document.createRange();range.selectNodeContents(text);
  for(const rect of range.getClientRects())if(rect.width&&rect.height)protectedBoxes.push(box(rect));
 }
 const overlaps=(a,b,pad=0)=>a.x<b.x+b.w+pad&&a.x+a.w>b.x-pad&&a.y<b.y+b.h+pad&&a.y+a.h>b.y-pad;
 const placed=[],fragment=document.createDocumentFragment();
 function place(x,y,size,kind,pad=8){
  const bounds={x:x-size/2,y:y-size/2,w:size,h:size};
  if(bounds.x<8||bounds.y<80||bounds.x+size>width-8||bounds.y+size>height-8)return;
  const topEdge=bounds.y+size<=topLimit;
  const sideEdge=bounds.x+size<=content.x-12||bounds.x>=content.x+content.w+12;
  if((!topEdge&&!sideEdge)||bounds.y+size>contentBottom-8)return;
  if(protectedBoxes.some(rect=>overlaps(bounds,rect,pad))||placed.some(rect=>overlaps(bounds,rect,104)))return;
  const mark=document.createElementNS(ns,'use');
  mark.setAttribute('href','#tactical-drawing-'+kind);
  mark.setAttribute('transform',`translate(${bounds.x} ${bounds.y}) scale(${size/80})`);
  mark.dataset.drawing=kind;mark.dataset.components=['play','play-reverse'].includes(kind)?'arrow x':kind;mark.dataset.bounds=JSON.stringify(bounds);
  fragment.append(mark);placed.push(bounds);return true;
 }
 // Only the top and outside margins are decorated; lower central whitespace stays clear.
 const topSize=Math.min(44,topLimit-88);
 if(topSize>=20){place(width*.28,(80+topLimit)/2,topSize,'x');place(width*.72,(80+topLimit)/2,topSize,'arrow');}
 let broadIndex=0;
 for(let row=0,y=142;y<height-30;row++,y+=340){
  for(const side of ['left','right']){
   const gutter=side==='left'?content.x:width-content.x-content.w;
   const kind=kinds[broadIndex%kinds.length],preferred=['play','play-reverse'].includes(kind)?88:kind==='arrow'?68:kind==='goal'?58:32,size=Math.min(preferred,gutter-32);
   const x=side==='left'?gutter/2:width-gutter/2;
   if(size>=20&&place(x,y+(side==='right'?120:0),size,kind))broadIndex++;
  }
 }
 art.setAttribute('width',width);art.setAttribute('height',height);art.setAttribute('viewBox',`0 0 ${width} ${height}`);
 marks.replaceChildren(fragment);
}
function schedule(){if(!pending)pending=requestAnimationFrame(()=>{pending=0;render();});}
if(typeof ResizeObserver!=='undefined'){
 const observer=new ResizeObserver(schedule);
 for(const el of [document.body,main,...document.querySelectorAll(protectedSelector)])observer.observe(el);
}
window.addEventListener('resize',schedule);
document.addEventListener('toggle',schedule,true);
document.fonts?.ready.then(schedule);
schedule();
})();

/* Match Hub charts use the original StatsBomb 120×80 event coordinate system. */
(function(root){
'use strict';
function svgNode(tag,attrs={},text){
 const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
 for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);
 if(text!==undefined)node.textContent=text;
 return node;
}
function ring(value,label,{max=100,display=value===null?'—':value+'%',highlight=false}={}){
 const svg=svgNode('svg',{viewBox:'0 0 88 88',class:'stats-ring',role:'img','aria-label':label+' '+display});
 const circle={cx:44,cy:44,r:35,pathLength:100};
 svg.append(svgNode('circle',{...circle,class:'stats-ring-track'}));
 if(value!==null&&value>0)svg.append(svgNode('circle',{...circle,
  class:highlight?'stats-ring-fill stats-ring-gold':'stats-ring-fill',
  transform:'rotate(-90 44 44)','stroke-dasharray':(100*value/max)+' 100'}));
 svg.append(svgNode('text',{x:44,y:44,class:'stats-ring-value'},display));
 return svg;
}
function comparison(values,teams){
 const svg=svgNode('svg',{viewBox:'0 0 200 8',preserveAspectRatio:'none',class:'stats-compare-plot','aria-hidden':'true'});
 svg.append(svgNode('rect',{x:0,y:1,width:98,height:6,rx:2,class:'stats-compare-track'}),
  svgNode('rect',{x:102,y:1,width:98,height:6,rx:2,class:'stats-compare-track'}));
 const total=(values[0]||0)+(values[1]||0);
 if(total)values.forEach((value,i)=>{
  if(!(value>0))return;
  const width=98*value/total;
  svg.append(svgNode('rect',{x:i===0?98-width:102,y:1,width,height:6,rx:2,
   class:'stats-compare-fill','data-kit':teams[i]}));
 });
 return svg;
}
function pitch(label,kind){
 const svg=svgNode('svg',{viewBox:'-3 -3 126 86',class:'stats-pitch '+kind,role:'group','aria-label':label});
 const marks=svgNode('g',{class:'stats-pitch-lines','aria-hidden':'true'});
 marks.append(svgNode('rect',{x:0,y:0,width:120,height:80,rx:1,class:'stats-pitch-turf'}),
  svgNode('path',{d:'M60 0V80 M0 18H18V62H0 M120 18H102V62H120 M0 30H6V50H0 M120 30H114V50H120 M0 36H-2V44H0 M120 36H122V44H120'}),
  svgNode('circle',{cx:60,cy:40,r:10}),
  svgNode('path',{d:'M18 32 A10 10 0 0 1 18 48 M102 32 A10 10 0 0 0 102 48'}));
 for(const cx of [12,60,108])marks.append(svgNode('circle',{cx,cy:40,r:.55,class:'stats-pitch-spot'}));
 svg.append(marks);
 return svg;
}
function interactive(mark,label,onDetail){
 mark.setAttribute('tabindex','0');
 mark.setAttribute('role','img');
 mark.setAttribute('aria-label',label);
 mark.append(svgNode('title',{},label));
 mark.addEventListener('pointerenter',()=>onDetail(label));
 mark.addEventListener('focus',()=>onDetail(label));
}
function shotMap(team,onDetail){
 const svg=pitch(team.name+' shot map','stats-shot-map');
 const shots=[...team.shot_map].sort((a,b)=>Number(a.is_goal)-Number(b.is_goal));
 for(const shot of shots){
  const label=[shot.player||team.name,shot.clock,shot.outcome,
   shot.xg===null?'xG unavailable':shot.xg.toFixed(2)+' xG',shot.body_part].filter(Boolean).join(' · ');
  const kind=shot.is_goal?'goal':shot.outcome?.startsWith('Saved')?'saved':'other';
  const mark=svgNode('circle',{cx:shot.x,cy:shot.y,r:1.35+3*Math.sqrt(shot.xg||0),
   class:'stats-shot-mark stats-shot-'+kind});
  interactive(mark,label,onDetail);
  svg.append(mark);
 }
 return svg;
}
function passNetwork(team,onDetail){
 const svg=pitch(team.name+' passing distribution','stats-pass-network');
 const nodes=new Map(team.pass_network.nodes.map(node=>[node.player_id,node]));
 for(const link of [...team.pass_network.links].reverse()){
  const source=nodes.get(link.source),target=nodes.get(link.target);
  const line=svgNode('line',{x1:source.avg_x,y1:source.avg_y,x2:target.avg_x,y2:target.avg_y,
   'stroke-width':.4+Math.sqrt(link.count)*.35,class:'stats-pass-link'});
  line.append(svgNode('title',{},source.short_name+' → '+target.short_name+' · '+link.count+' completed passes'));
  svg.append(line);
 }
 for(const node of nodes.values()){
  const mark=svgNode('g',{class:'stats-pass-node'});
  mark.append(svgNode('circle',{cx:node.avg_x,cy:node.avg_y,r:3.15}),
   svgNode('text',{x:node.avg_x,y:node.avg_y},node.jersey_number??''));
  interactive(mark,node.player+' · '+node.completed_passes+' completed passes from recorded locations',onDetail);
  svg.append(mark);
 }
 return svg;
}
function lineupPitch(){
 const svg=pitch('Starting formation','lineup-field-markings');
 svg.setAttribute('viewBox','0 0 80 120');
 svg.setAttribute('preserveAspectRatio','none');
 svg.setAttribute('aria-hidden','true');
 svg.firstElementChild.setAttribute('transform','translate(0 120) rotate(-90)');
 return svg;
}
function jersey(number){
 const svg=svgNode('svg',{viewBox:'0 0 52 48',class:'lineup-jersey','aria-hidden':'true'});
 svg.append(svgNode('path',{class:'lineup-shirt',d:'M18 5 5 10 1 22 11 27 15 21 15 44 37 44 37 21 41 27 51 22 47 10 34 5Q26 12 18 5Z'}),
  svgNode('path',{class:'lineup-shirt-stripe',d:'M21 10H31V43H21Z'}),
  svgNode('path',{class:'lineup-shirt-trim',d:'M18 6Q26 16 34 6M2 21l9 5m39-5-9 5M16 42h20'}),
  svgNode('text',{x:26,y:28},number??''));
 return svg;
}
function playerPitch(player,layer,onDetail){
 const svg=pitch(player.full_name+' player pitch map','lineup-action-pitch');
 const map=player.pitch_map;
 if(layer==='touches'){
  const grid=Array(24).fill(0);
  for(const [x,y] of map.touches)grid[Math.min(3,Math.floor(y/20))*6+Math.min(5,Math.floor(x/20))]++;
  const max=Math.max(...grid);
  grid.forEach((count,i)=>{
   if(!count)return;
   const mark=svgNode('rect',{x:(i%6)*20,y:Math.floor(i/6)*20,width:20,height:20,rx:1,
    class:'lineup-heat-zone','fill-opacity':.16+.73*count/max});
   interactive(mark,count+' recorded on-ball actions in this zone',onDetail);
   svg.append(mark);
  });
  return svg;
 }
 for(const event of map[layer]){
  const mark=svgNode('g',{class:'lineup-map-mark'});
  let detail=event.action_type;
  if(layer==='shots')detail=[event.outcome,event.xg==null?'xG unavailable':event.xg.toFixed(2)+' xG'].join(' · ');
  if(layer==='key_passes'){
   detail=(event.is_assist?'Assist':'Key pass')+(event.recipient?' to '+event.recipient:'');
   mark.append(svgNode('line',{x1:event.x,y1:event.y,x2:event.end_x,y2:event.end_y}),
    svgNode('circle',{cx:event.end_x,cy:event.end_y,r:1.4,class:'lineup-pass-end'}));
  }
  mark.append(svgNode('circle',{cx:event.x,cy:event.y,r:event.is_goal?2.5:1.8,
   class:event.is_goal?'lineup-map-goal':'lineup-map-point'}));
  interactive(mark,event.clock+' · '+detail,onDetail);
  svg.append(mark);
 }
 return svg;
}
root.MatchStatsCharts={ring,comparison,shotMap,passNetwork,lineupPitch,jersey,playerPitch};
})(typeof window!=='undefined'?window:globalThis);
