"""Readable browser-only snapshots; the canonical research storyboard is unchanged.

No movement, interpolation, coordinate conversion, metric computation or model
export. Reuses the verified renderer's validation and exact observed-point plot.
"""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from . import storyboard

VERSION='browser-snapshots-v1'
TITLES=('Start','Middle','End')
PERIODS={1:'First half',2:'Second half',3:'Extra time, first half',4:'Extra time, second half'}


@dataclass(frozen=True)
class SnapshotPresentation:
    images:tuple[bytes,...]
    panels:tuple[dict,...]


def _figure(view,title):
    figure=Figure(figsize=(10,8),dpi=150,facecolor='#f8faf5')
    FigureCanvasAgg(figure)
    ax=figure.add_axes((.075,.25,.865,.62))
    storyboard._plot_panel(ax,view)
    ax.set_xlabel('Pitch-map width: 0 to 120',fontsize=12,labelpad=10)
    ax.set_ylabel('Pitch-map height: 0 to 80',fontsize=12,labelpad=10)
    ax.tick_params(labelsize=11)
    for dot in ax.collections:
        dot.set_sizes([350 if dot.get_gid().startswith('actor_ring:') else 105])
    hour,minute,second=view.timestamp.split(':')
    stamp=f'{int(hour)*60+int(minute):02d}:{second[:2]}'
    figure.text(.075,.94,title,fontsize=25,weight='bold',color='#203a30')
    figure.text(.075,.895,PERIODS.get(view.period,'Period '+str(view.period))+' | '+stamp,
                fontsize=15,color='#526b55')
    handles=[Line2D([],[],marker='o',linestyle='none',color=storyboard.TEAM_COLOURS[True],label='Team making the action'),
             Line2D([],[],marker='o',linestyle='none',color=storyboard.TEAM_COLOURS[False],label='Opponents'),
             Line2D([],[],marker='s',linestyle='none',color='#555555',label='Goalkeeper'),
             Line2D([],[],marker='o',linestyle='none',markerfacecolor='none',markeredgecolor='#b78000',label='Player making the action')]
    figure.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.10),ncol=2,frameon=False,fontsize=12)
    figure.text(.075,.068,'Dashed green boundary = area visible to the camera. Only observed players are drawn.',fontsize=11,color='#526b55')
    figure.text(.075,.036,'Separate recorded moment, not tracking. Pitch-map units are not metres. StatsBomb Open Data.',fontsize=10,color='#526b55')
    if view.issues or view.excluded_rows:
        figure.text(.94,.94,'PARTIAL VIEW',ha='right',fontsize=12,weight='bold',color='#986135')
    return figure


def render_snapshots(views,metrics,*,context=None,match_clocks=None):
    from .selection import TYPES
    storyboard._validate(views,metrics,context)
    images=[];panels=[]
    with mpl.rc_context(rc=mpl.rcParamsDefault):
        mpl.rcParams.update({'font.family':'DejaVu Sans','text.usetex':False})
        for i,(view,title) in enumerate(zip(views,TITLES)):
            figure=_figure(view,title)
            clock=(match_clocks or {}).get(view.event_uuid)
            if clock and clock['label']:
                figure.texts[1].set_text(clock['period_label']+' | '+clock['label']+' match clock')
            else:
                figure.texts[1].set_text(figure.texts[1].get_text()+' into this period')
            try:
                output=BytesIO();figure.canvas.print_png(output,metadata={'Software':VERSION})
                image=output.getvalue()
            finally:figure.clear()
            images.append(image)
            panels.append(dict(label=storyboard.LABELS[i],title=title,action=TYPES.get(view.event_type_id,'Recorded action'),source=dict(match_id=view.match_id,
                event_uuid=view.event_uuid,index=view.index,period=view.period,timestamp=view.timestamp),
                sha256=sha256(image).hexdigest(),renderer_version=VERSION,dimensions=[1500,1200],
                source_issue_codes=[issue.code for issue in view.issues],excluded_rows=len(view.excluded_rows),
                observed_rows=len(view.observed_players),coordinate_transform='none',
                spatial_view=view.to_observed_payload(),
                export='LOCAL_BROWSER_ONLY',metric_or_benchmark_approval=False))
    return SnapshotPresentation(tuple(images),tuple(panels))


def render_event_snapshot(view,*,match_clock=None):
    """Render one authentic event-associated frame for local incident inspection."""
    from .evidence_view import EvidenceView
    if type(view) is not EvidenceView:
        raise ValueError('INVALID_EVENT_SNAPSHOT_VIEW')
    with mpl.rc_context(rc=mpl.rcParamsDefault):
        mpl.rcParams.update({'font.family':'DejaVu Sans','text.usetex':False})
        figure=_figure(view,'Recorded match moment')
        if match_clock and match_clock.get('label'):
            if match_clock.get('basis') == 'PERIOD_LOCAL_TIMESTAMP':
                figure.texts[1].set_text(match_clock['label'])
            else:
                figure.texts[1].set_text(match_clock['period_label']+' | '+match_clock['label']+' match clock')
        try:
            output=BytesIO();figure.canvas.print_png(output,metadata={'Software':VERSION})
            image=output.getvalue()
        finally:figure.clear()
    return image,dict(version=VERSION,source=dict(match_id=view.match_id,event_uuid=view.event_uuid,
        index=view.index,period=view.period,timestamp=view.timestamp),dimensions=[1500,1200],
        observed_rows=len(view.observed_players),excluded_rows=len(view.excluded_rows),
        source_issue_codes=[issue.code for issue in view.issues],coordinate_transform='none',
        export='LOCAL_BROWSER_ONLY_SINGLE_AUTHENTIC_FRAME_NOT_VIDEO')


def render_match_storyboard(panels):
    """Render one to three independent event views, including across periods."""
    if not 1 <= len(panels) <= 3:
        raise ValueError('INVALID_MATCH_STORYBOARD')
    with mpl.rc_context(rc=mpl.rcParamsDefault):
        mpl.rcParams.update({'font.family': 'DejaVu Sans', 'text.usetex': False})
        figure = Figure(figsize=(5 * len(panels), 4.3), dpi=100, facecolor='#f8faf5')
        FigureCanvasAgg(figure)
        figure.text(.04, .94, 'Recorded match moments', fontsize=17, weight='bold')
        for i, (view, event) in enumerate(panels):
            ax = figure.add_axes(((i + .08) / len(panels), .20, .84 / len(panels), .57))
            storyboard._plot_panel(ax, view)
            ax.set_title(f"{event['clock']['label']} · {event['action']}\n{event['team']}", fontsize=11)
        figure.text(.04, .04, 'StatsBomb Open Data · Anonymous camera-visible players · Separate events, no tracking', fontsize=8)
        try:
            output = BytesIO()
            figure.canvas.print_png(output, metadata={'Software': VERSION})
            return output.getvalue()
        finally:
            figure.clear()
