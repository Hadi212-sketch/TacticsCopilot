"""Local, observed-only T0/T1/T2 rendering. PNG output stays in memory.

StatsBomb Open Data attribution/terms apply. PNGs must remain local; external
inference/publication permissions are not granted by this component.
"""

from dataclasses import asdict, dataclass
from hashlib import sha256
from io import BytesIO
import json
import re
from textwrap import fill

import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Polygon, Rectangle

from tacticscopilot.evidence_view import EvidenceView
from tacticscopilot.metrics import compute_panel_metrics

VERSION = "0.1-storyboard.1"
LABELS = ("T0", "T1", "T2")
TEAM_COLOURS = {True:"#0072b2", False:"#d55e00"}
GENERAL_WARNINGS = (
    "Separate anonymous snapshots; no tracking or shared player identities.",
    "Unobserved/excluded players are not absent; no pressure, lane or causal conclusion.",
    "Benchmark eligibility NOT_ASSESSED; source flags/calibration not independently verified.",
)


class StoryboardInputError(ValueError):
    """No image is produced for missing, malformed or mismatched required inputs."""


@dataclass(frozen=True)
class SequenceContext:
    """Caller-supplied prior diagnostics, displayed verbatim as prior results.

    No status is inferred by the renderer. Missing context is explicitly unknown.
    reason_codes must include existing semantic/strict/continuity warnings.
    """
    candidate_id: str
    dataset_revision: str
    strict_status: str
    panel_local_status: str
    reason_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class StoryboardResult:
    png: bytes
    provenance: dict
    warnings: tuple[str, ...]


def _json(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)


def _digest(value):
    return sha256(_json(value).encode("utf8")).hexdigest()


def _validate(views, metrics, context):
    if (not isinstance(views,(tuple,list)) or len(views) != 3
            or not isinstance(metrics,(tuple,list)) or len(metrics) != 3):
        raise StoryboardInputError("Exactly three ordered views and metric records required")
    for v,m in zip(views,metrics):
        if type(v) is not EvidenceView or type(m) is not dict:
            raise StoryboardInputError("Missing or malformed view/metrics")
        expected = compute_panel_metrics(v)
        if not all(x["checks"]["evidence_structure_valid"] for x in expected["metrics"].values()):
            raise StoryboardInputError("Invalid EvidenceView")
        if (v.actor_observation is None or not v.actor_correspondence
                or "POSSIBLE_ORIENTATION" in expected["source_issue_codes"]):
            raise StoryboardInputError("Required actor/orientation context is contradictory or unavailable")
        try:
            if _json(m) != _json(expected):
                raise StoryboardInputError("Metric-to-panel contents/reference mismatch")
        except (TypeError,ValueError,OverflowError) as exc:
            raise StoryboardInputError("Malformed or mismatched metric record") from exc
    if (len({v.match_id for v in views}) != 1 or len({v.period for v in views}) != 1
            or len({v.actor_team_id for v in views}) != 1 or len({v.event_uuid for v in views}) != 3):
        raise StoryboardInputError("Panels need one match/period/actor-team and distinct UUIDs")
    if not all(a.index < b.index and a.timestamp < b.timestamp for a,b in zip(views,views[1:])):
        raise StoryboardInputError("T0/T1/T2 indices and period-local timestamps must strictly increase")
    if context is not None:
        if (type(context) is not SequenceContext
                or context.candidate_id != f"{views[0].match_id}:{views[0].period}:{views[0].event_uuid}"
                or not isinstance(context.dataset_revision,str)
                or re.fullmatch(r"[0-9a-f]{40}",context.dataset_revision) is None
                or context.strict_status not in ("PASS_SCREEN","REJECT","REVIEW")
                or context.panel_local_status not in ("PL_PASS","PL_REJECT","PL_REVIEW","NOT_SUPPLIED")
                or not isinstance(context.reason_codes,tuple)
                or any(not isinstance(c,str) or re.fullmatch(r"[A-Z][A-Z0-9_]*",c) is None
                       for c in context.reason_codes)):
            raise StoryboardInputError("Invalid sequence context/reference")


def _pitch(ax):
    ax.set(xlim=(0,120),ylim=(80,0),aspect="equal",facecolor="#e5e8e8")
    ax.set_xticks((0,30,60,90,120)); ax.set_yticks((0,20,40,60,80))
    ax.tick_params(labelsize=8)
    ax.set_xlabel("Source x (units)",fontsize=9)
    ax.set_ylabel("Source y (increases down)",fontsize=9)
    for x,w,y,h in ((0,120,0,80),(0,18,18,44),(102,18,18,44),
                    (0,6,30,20),(114,6,30,20)):
        ax.add_patch(Rectangle((x,y),w,h,fill=False,edgecolor="#4c5558",linewidth=0.8,zorder=2))
    ax.plot([60,60],[0,80],color="#4c5558",linewidth=0.8,zorder=2)
    ax.add_patch(Circle((60,40),10,fill=False,edgecolor="#4c5558",linewidth=0.8,zorder=2))


def _plot_panel(ax, view):
    """All player locations come exclusively from observed_players, unchanged."""
    _pitch(ax)
    camera = Polygon(view.camera_polygon,closed=True,facecolor="#f5fbf7",
                     edgecolor="#23765a",linewidth=1.5,linestyle="--",zorder=1)
    camera.set_gid("camera_polygon"); ax.add_patch(camera)
    for p in view.observed_players:
        colour = TEAM_COLOURS[p.teammate]
        dot = ax.scatter([p.location[0]],[p.location[1]],marker="s" if p.keeper else "o",
                         s=90 if p.actor else 48,c=colour,edgecolors="#15191b",
                         linewidths=0.7,zorder=5)
        dot.set_gid(f"player:{p.source_row_index}")
        if p.actor:
            ring = ax.scatter([p.location[0]],[p.location[1]],s=220,marker="o",
                              facecolors="none",edgecolors="#e6ab02",linewidths=2,zorder=6)
            ring.set_gid(f"actor_ring:{p.source_row_index}")


def _metric_lines(record):
    labels = (("observed_defending_outfield_count","Observed defenders","rows"),
              ("nearest_observed_defender_distance","Nearest observed defender","source units"),
              ("observed_defending_cohort_hull_area","Observed cohort hull area","source units^2"))
    lines = []
    for key,label,unit in labels:
        m = record["metrics"][key]
        value = f"{m['value']:.3f}" if m["status"] == "AVAILABLE" else "UNAVAILABLE"
        if key == "observed_defending_outfield_count" and m["status"] == "AVAILABLE":
            value = str(m["value"])
        lines.append(f"{label}: {value} [{unit}]")
        if m["status"] != "AVAILABLE":
            lines += fill("Reason: "+", ".join(r["code"] for r in m["unavailable_reasons"]),63).splitlines()
    return lines


def _create_figure(views, metrics, context):
    """Internal builder exposed only for structural tests; public result is PNG."""
    figure = Figure(figsize=(18,10),dpi=120,facecolor="white")
    FigureCanvasAgg(figure)
    warnings = list(GENERAL_WARNINGS)
    context_lines = (["Prior sequence screening/continuity context NOT_SUPPLIED"] if context is None else
        [f"Prior strict: {context.strict_status} | hypothetical panel-local: {context.panel_local_status}",
         "Prior reasons: "+(", ".join(context.reason_codes) or "none recorded")])
    if context is None:
        warnings.append("Sequence screening/continuity context NOT_SUPPLIED")
    else:
        warnings.extend(context.reason_codes)
    figure.text(.04,.965,"TacticsCopilot | three separate event-associated snapshots",fontsize=17,weight="bold")
    figure.text(.04,.934,f"Match {views[0].match_id} | period {views[0].period} | actor team ID {views[0].actor_team_id} | raw source orientation",fontsize=10)
    panels = []
    for i,(label,v,m) in enumerate(zip(LABELS,views,metrics)):
        x = .045 + i*.325
        ax = figure.add_axes((x,.40,.285,.39))
        _plot_panel(ax,v)
        figure.text(x,.872,f"{label} | event {v.index} | {v.timestamp}",fontsize=12,weight="bold")
        figure.text(x,.848,v.event_uuid,fontsize=9,family="DejaVu Sans Mono")
        codes = list(m["source_issue_codes"])
        unavailable = any(a["status"] == "UNAVAILABLE" for a in m["metrics"].values())
        warning_lines = (["SOURCE UNCERTAIN: "+", ".join(codes)] if codes else ["Camera-limited evidence; source not independently verified"])
        warning_lines += [f"Excluded source rows: {len(v.excluded_rows)} (never drawn)"]
        if unavailable:
            warning_lines.append("METRIC INPUTS INCOMPLETE / UNAVAILABLE")
        caption = _metric_lines(m)+[""]+sum((fill(line,65).splitlines() for line in warning_lines),[])+[
            "", "Data: StatsBomb Open Data | statsbomb.com"]
        figure.text(x,.345,"\n".join(caption),fontsize=9,va="top",linespacing=1.35,
                    color="#8a4200" if codes or unavailable else "#252b30")
        warnings.extend(f"{label}:{c}" for c in codes)
        if unavailable:
            warnings.append(f"{label}:METRIC_UNAVAILABLE")
        panels.append({"label":label,"source":json.loads(_json(m["source"])),
            "observed_source_rows":[p.source_row_index for p in v.observed_players],
            "excluded_source_rows":[dict(source_row_index=p.source_row_index,reasons=list(p.reasons)) for p in v.excluded_rows],
            "view_sha256":_digest(asdict(v)),"metric_sha256":_digest(m),
            "camera_polygon_sha256":_digest(v.camera_polygon),"source_issue_codes":codes,
            "metric_results":json.loads(_json(m))})
    handles = [Line2D([],[],marker="o",linestyle="none",color=TEAM_COLOURS[True],label="Actor-team observation"),
               Line2D([],[],marker="o",linestyle="none",color=TEAM_COLOURS[False],label="Opponent observation"),
               Line2D([],[],marker="s",linestyle="none",color="#555555",label="Keeper (source flag)"),
               Line2D([],[],marker="o",linestyle="none",markerfacecolor="none",markeredgecolor="#b78000",label="Actor ring"),
               Line2D([],[],linestyle="--",color="#23765a",label="Camera boundary; light = observed region")]
    figure.legend(handles=handles,loc="upper center",bbox_to_anchor=(.5,.917),ncol=5,frameon=False,fontsize=9)
    footer = context_lines+list(GENERAL_WARNINGS)+["Source y=0 is at top; y=80 at bottom. No coordinate transformation. Local use only."]
    footer = "\n".join(fill(line,155) for line in footer)
    figure.text(.04,.145,footer,fontsize=9,va="top",linespacing=1.35)
    provenance = {"renderer_version":VERSION,"matplotlib_version":mpl.__version__,"backend":"FigureCanvasAgg",
        "canvas_pixels":[2160,1200],"coordinate_view":{"xlim":[0,120],"ylim":[80,0],"transform":"none"},
        "panels":panels,"sequence_context":json.loads(_json(asdict(context))) if context else None,
        "benchmark_eligibility":"NOT_ASSESSED","metric_display_decimals":3,
        "limitations":list(GENERAL_WARNINGS)}
    return figure,provenance,tuple(dict.fromkeys(warnings))


def render_storyboard(views, metric_results, *, context: SequenceContext | None = None) -> StoryboardResult:
    """Render exactly the supplied three panels; no endpoint selection or I/O.

    Same match/period/actor-team, distinct UUIDs, strictly increasing source index
    and timestamp are required. Supplied metrics must exactly match recomputation
    (including warnings/units/references). Source actor/orientation contradictions
    fail; placement issues remain visible. Context reports caller's prior results,
    never certifies them; missing context is visibly unknown. PNG bytes and audit
    metadata must remain local, not uploaded or committed as match-derived assets.
    """
    _validate(views,metric_results,context)
    # Isolate styles, bundled fonts and PNG metadata from user rc settings.
    with mpl.rc_context(rc=mpl.rcParamsDefault):
        mpl.rcParams.update({"font.family":"DejaVu Sans","text.usetex":False})
        figure,provenance,warnings = _create_figure(views,metric_results,context)
        try:
            figure.canvas.draw()
            renderer = figure.canvas.get_renderer()
            for text in figure.texts:
                bounds = text.get_window_extent(renderer)
                if bounds.x0 < 0 or bounds.y0 < 0 or bounds.x1 > 2160 or bounds.y1 > 1200:
                    raise StoryboardInputError("Captions exceed canvas; no truncated image returned")
            output = BytesIO()
            figure.canvas.print_png(output,metadata={"Software":"TacticsCopilot "+VERSION})
            png = output.getvalue()
        finally:
            figure.clear()
    provenance["png_sha256"] = sha256(png).hexdigest()
    return StoryboardResult(png,provenance,warnings)
