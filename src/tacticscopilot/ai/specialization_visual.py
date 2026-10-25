"""Project-owned visual-data protocol; no VLM, source images or model labels.

Rendering recipes and proposed labels are storage-side only. A future model
receives pixels plus a question, never coordinates/counts or the answer key.
"""
from io import BytesIO

from .tactical_geometry import require

VERSION = 'specialization-visual-candidates-v1'


def validate_trial(trial):
    require(type(trial) is dict and set(trial) == {'id', 'version', 'origin', 'recipe', 'question',
            'target', 'label_state', 'partition', 'rights'}, 'INVALID_VISUAL_CANDIDATE')
    require(trial['version'] == VERSION and trial['origin'] == 'PROJECT_OWNED_SYNTHETIC'
            and trial['rights'] == 'PROJECT_OWNED' and trial['label_state'] == 'REVIEW_REQUIRED',
            'INVALID_VISUAL_PROVENANCE')
    require(trial['partition'] in ('train', 'development', 'heldout_candidate'), 'INVALID_VISUAL_PARTITION')
    require(type(trial['question']) is str and 1 <= len(trial['question']) <= 500, 'INVALID_VISUAL_QUESTION')
    r = trial['recipe']
    require(type(r) is dict and set(r) == {'football', 'label', 'defenders', 'actor', 'camera', 'occluded'},
            'INVALID_RENDER_RECIPE')
    require(type(r['football']) is bool and type(r['occluded']) is bool and type(r['camera']) is bool
            and type(r['label']) is str and len(r['label']) <= 12, 'INVALID_RENDER_FLAGS')
    require(type(r['defenders']) is list and len(r['defenders']) <= 10, 'INVALID_SYNTHETIC_MARKERS')
    for p in r['defenders'] + ([r['actor']] if r['actor'] is not None else []):
        require(type(p) is list and len(p) == 2 and all(type(x) in (int, float) and 0 <= x <= 100 for x in p),
                'INVALID_SYNTHETIC_POSITION')
    t = trial['target']
    require(type(t) is dict and set(t) == {'scene', 'readable_label', 'defender_count', 'camera_region', 'tracking'},
            'INVALID_VISUAL_TARGET')
    require(t['scene'] in ('FOOTBALL_DIAGRAM', 'NON_FOOTBALL') and
            type(t['readable_label']) is str and 1 <= len(t['readable_label']) <= 20 and
            (type(t['defender_count']) is int and 0 <= t['defender_count'] <= 10 or t['defender_count'] == 'UNKNOWN')
            and t['tracking'] == 'NOT_IDENTIFIABLE' and t['camera_region'] in ('PRESENT', 'ABSENT', 'UNKNOWN'),
            'INVALID_VISUAL_TARGET_VALUE')
    return True


def render_project_owned(trial):
    validate_trial(trial)
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.patches import Rectangle, Polygon
    r = trial['recipe']; fig = Figure(figsize=(5, 3), dpi=120); FigureCanvasAgg(fig)
    ax = fig.add_subplot(111); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis('off')
    if r['football']:
        ax.set_facecolor('#e8f1e6'); ax.add_patch(Rectangle((1, 1), 98, 98, fill=False, color='gray'))
        ax.plot([50, 50], [1, 99], color='gray')
        if r['camera']: ax.add_patch(Polygon([(8, 10), (92, 15), (80, 90), (12, 85)], color='#f6cb70', alpha=.3))
        if r['defenders']:
            ax.scatter(*zip(*r['defenders']), color='#2255cc', s=110, marker='o')
        if r['actor'] is not None: ax.scatter(*r['actor'], color='#dd6622', s=130, marker='*')
        if r['occluded']: ax.add_patch(Rectangle((20, 15), 65, 60, color='#bbbbbb', zorder=10))
    else:
        ax.plot([12, 80, 55], [25, 40, 85], color='purple'); ax.text(15, 10, 'NON-FOOTBALL CONTROL')
    ax.set_title(r['label']); output = BytesIO(); fig.savefig(output, format='png', metadata={'Software': VERSION})
    return output.getvalue()


def model_input(trial, authenticated_image_id):
    validate_trial(trial)
    require(type(authenticated_image_id) is str and len(authenticated_image_id) == 64
            and all(c in '0123456789abcdef' for c in authenticated_image_id), 'INVALID_IMAGE_BINDING')
    return {'question': trial['question'], 'image_sha256': authenticated_image_id,
            'status': 'TRAINING_CANDIDATE_NOT_APPROVED'}
