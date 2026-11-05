"""Versioned multi-case host adapter. No new selector, metric or trust authority.

Only the existing pinned provider may construct a case. Summaries omit source
coordinates; original arrays remain in the provider's private local cache.
"""
from copy import deepcopy
from dataclasses import dataclass
import json

from tacticscopilot import demo_selection, mcp_tools, selection, spatial
from tacticscopilot.evidence_view import build_evidence_view
from tacticscopilot.integration.football_evidence_adapter import TrustedFootballArtifacts
from . import evidence_binding as old
from .document_extraction import config_hash
from .evidence_contracts import canonical, evidence_reference
from .tactical_event_context import event_context, require
from .tactical_geometry import derive_geometry

VERSION = 'authenticated-multi-case-v1'
_TOKEN = object()


@dataclass(frozen=True, init=False, repr=False)
class AuthenticatedCase:
    _content: bytes
    case_id: str
    bundle: object

    def __init__(self, content, bundle, *, _token=None):
        require(_token is _TOKEN, 'TRUSTED_CASE_FACTORY_REQUIRED')
        object.__setattr__(self, '_content', canonical(content))
        object.__setattr__(self, 'case_id', config_hash(content))
        object.__setattr__(self, 'bundle', bundle)

    def summary(self):
        content = json.loads(self._content)
        require(config_hash(content) == self.case_id, 'CASE_CHANGED')
        require(config_hash(self.bundle.records()) == content['records_sha256']
                and config_hash(self.bundle.authentication_metadata()) == content['authentication_sha256'],
                'CASE_REGISTRY_CHANGED')
        return content


def authenticate_case(provider, match_id, *, candidate_id=None, event_uuids=None, include_visual=False):
    """Explicit source I/O; caller supplies IDs, never records, outcomes or hashes."""
    require(type(provider) is TrustedFootballArtifacts, 'TRUSTED_PROVIDER_REQUIRED')
    bundle = provider.build(match_id, candidate_id=candidate_id, event_uuids=event_uuids,
                            include_visual=include_visual)
    artifacts = provider._football.authenticated_local_artifacts(
        match_id, candidate_id=candidate_id, event_uuids=event_uuids)
    auth = bundle.authentication_metadata()
    require(auth['dataset_revision'] == artifacts.dataset_revision
            and auth['candidate_id'] == candidate_id, 'CASE_SOURCE_MISMATCH')
    # The preceding provider calls reauthenticate full arrays against pinned JSON.
    entry = provider._football._load(match_id)
    require(mcp_tools.canonical_source_sha256([{k:v for k,v in e.items() if k != 'match_id'} for e in entry['events']])
            == artifacts.events_sha256, 'CASE_EVENT_ARRAY_CHANGED')
    require(mcp_tools.canonical_source_sha256([{k:v for k,v in e.items() if k != 'match_id'} for e in entry['frames']])
            == artifacts.frames_sha256, 'CASE_FRAME_ARRAY_CHANGED')
    known = {e['id']:e for e in entry['events']}
    screening = {'version':'case-screening-binding-v1', 'match_id':match_id, 'candidate_id':candidate_id,
                 'dataset_revision':artifacts.dataset_revision, 'events_sha256':artifacts.events_sha256,
                 'frames_sha256':artifacts.frames_sha256,
                 'event_uuids':[e['id'] for e in artifacts.events],
                 'strict_status':'UNAVAILABLE', 'strict_reasons':[], 'semantic_reasons':[],
                 'catalogue_scope':'EXPANDED_DEMO_NOT_BENCHMARK' if getattr(provider._football,'expanded_demo_catalogue',False) else 'APPROVED_WC_KNOCKOUT',
                 'protocol':{'selector_version':selection.VERSION, 'spatial_version':spatial.VERSION,
                             'spatial_parameters_sha256':config_hash(spatial.PARAMETERS)},
                 'hypothetical_panel_local':'NOT_EVALUATED', 'benchmark':'NOT_ASSESSED'}
    if candidate_id is not None:
        discovery=(demo_selection.discover_demo_candidates(provider._football._match(match_id),entry['events'])
                   if getattr(provider._football,'expanded_demo_catalogue',False) else
                   selection.discover_semantic_candidates(provider._football._match(match_id),entry['events']))
        ledger = discovery['ledger']
        candidate = next((c for c in ledger if c['candidate_id'] == candidate_id
                          and c['semantic_status'] == 'SEMANTIC_CANDIDATE'), None)
        require(candidate is not None, 'CANDIDATE_NOT_FOUND')
        strict = spatial.screen_spatial_candidate(match_id, candidate, entry['events'], entry['frames'])
        require(strict['status'] in ('PASS_SCREEN','REVIEW','REJECT')
                and strict['status'] == auth['prior_strict_status']
                and [candidate[p]['id'] for p in old.PANELS] == screening['event_uuids'], 'SCREEN_BINDING_MISMATCH')
        screening.update(strict_status=strict['status'], strict_reasons=deepcopy(strict['reasons']),
                         semantic_reasons=deepcopy(candidate['reasons']), original_screen_sha256=config_hash(strict))
    screening['screening_id'] = config_hash(screening)
    records = bundle.records()
    data = {r['payload']['source']['event_uuid']:r['payload'] for r in records if r['category']=='DATA'}
    panels = []
    for label, event, frame, metadata in zip(old.PANELS, artifacts.events, artifacts.frames, auth['panels']):
        require(known[event['id']] == event, 'SOURCE_EVENT_SUBSTITUTED')
        context = event_context(event, known)
        d = data[event['id']]
        require(all(d['source'][k] == v for k,v in context['source'].items())
                and metadata['event_record_sha256'] == context['event_sha256'], 'EVENT_DATA_MISMATCH')
        geometry = derive_geometry(build_evidence_view(match_id,event,frame),event) if frame is not None else None
        indicators = geometry['indicators'] or {} if geometry else {}
        segment = indicators.get('recorded_pass_segment',{})
        action = context['action_type']['name']
        endpoint = context['endpoint_displacement']
        # Do not turn a missing or malformed target into an absent passing lane.
        from .tactical_event_context import point
        target = ('NOT_APPLICABLE' if action!='Pass' else 'MISSING' if 'end_location' not in event.get('pass',{})
                  else 'VALID' if point(event['pass']['end_location']) else 'INVALID')
        count = len(d['defending_outfield_rows']) if frame is not None else None
        available = {'event_exists':True, 'frame_exists':frame is not None,
                     'camera_observations':'UNAVAILABLE' if frame is None else 'AVAILABLE' if d['observed_source_rows'] else 'EMPTY',
                     'observed_defenders':count, 'actor_visible':d['actor_source_row'] is not None,
                     'actor_correspondence':d['actor_correspondence'],
                     'geometry':geometry['status'] if geometry else 'UNAVAILABLE',
                     'hull_sufficient':bool(geometry and geometry['original_metrics']['observed_defending_cohort_hull_area']['status']=='AVAILABLE'),
                     'corridor_sufficient':segment.get('status')=='AVAILABLE', 'pass_target':target}
        near = bool(geometry and geometry['status']=='AVAILABLE' and any(
            x['radius']<=5 and x['inclusive_count']>0 for x in indicators.get('observed_defenders_within_radii',[])))
        panels.append({'panel':label, 'source':deepcopy(d['source']), 'event_sha256':context['event_sha256'],
                       'geometry_sha256':config_hash(geometry) if geometry else None,
                       'action':action, 'pressure':context['under_pressure'],
                       'outcome':context['outcome']['name'] if context['outcome'] else None,
                       'possession':context['possession_id'],
                       'related':[r['event_uuid'] for r in context['related_events'] if r['status']=='RESOLVED'],
                       'availability':available, 'nearby':near,
                       'corridor':segment.get('interior_corridor_observed_defenders',0)>0,
                       'endpoint':'NONE' if not endpoint else 'CARRY' if action=='Carry' else 'PASS'})
    old.validate_events(panels, old.BindingSpec(tuple(p['panel'] for p in panels)))
    safe = bundle.safe_summary()
    content = {'version':VERSION, 'origin':'AUTHENTICATED_LOCAL_PINNED_SOURCE', 'match_id':match_id,
               'candidate_id':candidate_id, 'source_revision':artifacts.dataset_revision,
               'events_sha256':artifacts.events_sha256, 'frames_sha256':artifacts.frames_sha256,
               'panels':panels, 'screening':screening, 'numeric_claims':safe['numeric_claims'],
               'visual':auth['visual'], 'records_sha256':config_hash(records),
               'authentication_sha256':config_hash(auth), 'warnings':safe['warnings']+safe['limitations'],
               'human_review':'PENDING', 'external_ai_transmission':'NOT_AUTHORIZED', 'benchmark':'NOT_ASSESSED'}
    return AuthenticatedCase(content,bundle,_token=_TOKEN)


def attach_claims(case, analysis):
    """Recheck original typed metrics with the unchanged authenticated registry."""
    require(type(case) is AuthenticatedCase, 'TRUSTED_CASE_REQUIRED')
    summary = case.summary(); records = case.bundle.records()
    by_event = {r['payload']['source']['event_uuid']:r for r in records if r['category']=='DATA'}
    numeric = case.bundle.safe_summary()['numeric_claims']  # reruns the original kernel
    result = []
    for claim in analysis['claims']:
        attached = []
        for uid in claim['event_uuids']:
            data = by_event.get(uid); require(data is not None, 'CLAIM_EVENT_NOT_IN_CASE')
            panel = next(p for p in summary['panels'] if p['source']['event_uuid']==uid)
            for fact in numeric:
                if fact['source']['event_uuid']==uid and fact['metric_key'] in claim['metric_keys']:
                    if fact['availability']=='AVAILABLE':
                        require(fact['validation']['status']=='VERIFIED_DETERMINISTIC_FACT', 'NUMERIC_VERIFICATION_FAILED')
                    attached.append(deepcopy(fact))
            if claim['annotation_fields']:
                attached.append({'class':'SOURCE_RECORD_PROJECTION', 'source':deepcopy(data['payload']['source']),
                                 'data_reference':evidence_reference(data), 'event_sha256':panel['event_sha256'],
                                 'fields':{k:deepcopy(panel[k]) for k in claim['annotation_fields']},
                                 'scope':'SOURCE_ANNOTATION_NOT_PHYSICAL_OR_CAUSAL_PROOF'})
            if claim.get('geometry_sha256') is not None:
                require(claim['geometry_sha256']==panel['geometry_sha256'], 'CLAIM_GEOMETRY_SUBSTITUTED')
                attached.append({'class':'DEFINED_GEOMETRIC_PROXY', 'source':deepcopy(panel['source']),
                                 'geometry_sha256':panel['geometry_sha256'], 'scope':'OBSERVED_COHORT_ONLY_NOT_CAUSAL'})
        result.append({'claim_id':claim['claim_id'], 'evidence':attached,
                       'semantic_entailment':'NOT_EVALUATED'})
    return result
