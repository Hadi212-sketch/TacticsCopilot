"""Local-only prompt projection of a sealed case; provenance stays on the host.

This is not a source authenticator, retrieval service or model-generated trust
receipt. The existing case factory and numeric kernel retain those duties.
"""
from copy import deepcopy
from dataclasses import dataclass
import json

from tacticscopilot import metrics
from .case_evidence import AuthenticatedCase
from .document_extraction import config_hash
from .evidence_binding import BindingSpec
from .evidence_contracts import canonical, evidence_reference
from .literature_evidence_adapter import TrustedLiteratureCorpus
from .tactical_geometry import require

VERSION = 'compact-authenticated-evidence-v1'
METRICS = ('observed_defending_outfield_count', 'nearest_observed_defender_distance',
           'observed_defending_cohort_hull_area')
TASKS = {'all': METRICS, 'pressure': METRICS[:2], 'shape': (METRICS[0], METRICS[2]),
         'movement': (), 'outcome': (), 'passing': (METRICS[1],)}
_TOKEN = object()


@dataclass(frozen=True, init=False, repr=False)
class CompactEvidence:
    _model: bytes
    _host: bytes
    packet_id: str

    def __init__(self, model, host, *, _token=None):
        require(_token is _TOKEN, 'AUTHENTICATED_PACKET_FACTORY_REQUIRED')
        object.__setattr__(self, '_model', canonical(model))
        object.__setattr__(self, '_host', canonical(host))
        object.__setattr__(self, 'packet_id', config_hash({'model': model, 'host': host}))

    def _checked(self):
        model, host = json.loads(self._model), json.loads(self._host)
        require(config_hash({'model': model, 'host': host}) == self.packet_id, 'PACKET_CHANGED')
        return model, host

    def model_input(self):
        """Copy for owned local inference only; this does not grant export rights."""
        return self._checked()[0]

    def host_references(self):
        return self._checked()[1]


def build_packet(case, panels, *, task='all', literature=None, chunk_ids=()):
    require(type(case) is AuthenticatedCase, 'TRUSTED_CASE_REQUIRED')
    BindingSpec(panels)
    require(type(task) is str and task in TASKS, 'UNSUPPORTED_PACKET_TASK')
    require(type(chunk_ids) is tuple and len(chunk_ids) <= 5
            and len(set(chunk_ids)) == len(chunk_ids), 'INVALID_CITATION_SELECTION')
    require((not chunk_ids and literature is None) or
            (bool(chunk_ids) and type(literature) is TrustedLiteratureCorpus), 'TRUSTED_CORPUS_REQUIRED')
    summary = case.summary()
    selected = [p for p in summary['panels'] if p['panel'] in panels]
    require(tuple(p['panel'] for p in selected) == panels, 'SELECTED_PANEL_UNAVAILABLE')
    # safe_summary reruns the unchanged original typed numeric validator.
    numeric = case.bundle.safe_summary()['numeric_claims']
    require(numeric == summary['numeric_claims'], 'CASE_NUMERIC_FACTS_CHANGED')
    records = case.bundle.records()
    data = {r['payload']['source']['event_uuid']: r for r in records if r['category'] == 'DATA'}
    model = {'version': VERSION, 'match_id': summary['match_id'], 'panels': [], 'measurements': [],
             'citations': [], 'warnings': sorted(set(summary['warnings'])), 'metric_definitions': {},
             'validation_limitations': [], 'validation_warnings': [],
             'restrictions': {'human_review': summary['human_review'],
                              'external_ai_transmission': summary['external_ai_transmission'],
                              'benchmark': summary['benchmark'],
                              'observations': 'CAMERA_OBSERVED_COHORT_NOT_WHOLE_TEAM',
                              'movement': 'ANONYMOUS_ROWS_NOT_TRACKING',
                              'proximity': 'GEOMETRIC_PROXY_NOT_PHYSICAL_PRESSURE',
                              'interpretation': 'NOT_VERIFIED_BY_NUMERIC_OR_CITATION_MATCH'},
             'screening': {k: deepcopy(summary['screening'][k]) for k in
                           ('strict_status', 'strict_reasons', 'semantic_reasons', 'hypothetical_panel_local', 'benchmark')}}
    host = {'version': VERSION, 'case_id': case.case_id, 'task': task, 'panels': list(panels),
            'source_revision': summary['source_revision'], 'events_sha256': summary['events_sha256'],
            'frames_sha256': summary['frames_sha256'], 'screening': deepcopy(summary['screening']),
            'records_sha256': summary['records_sha256'], 'authentication_sha256': summary['authentication_sha256'],
            'references': {}, 'all_selected_numeric_claims': [], 'original_warnings': deepcopy(summary['warnings'])}
    aliases = {p['source']['event_uuid']: 'E' + str(i) for i, p in enumerate(selected)}
    for p in selected:
        uid = p['source']['event_uuid']; alias = aliases[uid]
        require(uid in data, 'EVENT_DATA_NOT_AUTHENTICATED')
        host['references'][alias] = {'kind': 'SOURCE_EVENT', 'source': deepcopy(p['source']),
            'event_sha256': p['event_sha256'], 'geometry_sha256': p['geometry_sha256'],
            'reference': evidence_reference(data[uid]), 'original_panel': deepcopy(p)}
        model['panels'].append({'panel': p['panel'], 'event_ref': alias, 'action': p['action'],
            'recorded_outcome': p['outcome'], 'pressure_annotation': p['pressure'],
            'possession_id': p['possession'], 'related_event_refs': [aliases[x] for x in p['related'] if x in aliases],
            'related_events_outside_selection': sum(x not in aliases for x in p['related']),
            'availability': deepcopy(p['availability']), 'nearby_observed_opponents_proxy': p['nearby'],
            'recorded_pass_corridor_proxy': p['corridor'], 'endpoint_kind': p['endpoint']})
    for fact in numeric:
        uid = fact['source']['event_uuid']
        if uid not in aliases:
            continue
        host['all_selected_numeric_claims'].append(deepcopy(fact))
        for key in ('limitations', 'warnings'):
            model['validation_' + key] = sorted(set(model['validation_' + key]) |
                set((fact.get('validation') or {}).get(key, [])))
        if fact['metric_key'] not in TASKS[task]:
            continue
        if fact['availability'] == 'AVAILABLE':
            require(fact['validation']['status'] == 'VERIFIED_DETERMINISTIC_FACT', 'NUMERIC_VERIFICATION_FAILED')
        alias = 'M' + str(len(model['measurements']))
        host['references'][alias] = {'kind': 'ORIGINAL_NUMERIC_CLAIM', 'claim': deepcopy(fact)}
        definition, unit, limitation = metrics.DEFINITIONS[fact['metric_key']]
        require(fact['unit'] == unit, 'METRIC_DEFINITION_UNIT_CHANGED')
        model['metric_definitions'][fact['metric_key']] = {'definition': definition, 'unit': unit, 'limitation': limitation}
        model['measurements'].append({'ref': alias, 'event_ref': aliases[uid], 'metric': fact['metric_key'],
            'value': fact['value'], 'unit': fact['unit'], 'availability': fact['availability'],
            'unavailable_reasons': deepcopy(fact['unavailable_reasons'])})
    for i, chunk in enumerate(chunk_ids):
        record = literature.evidence(chunk)  # reauthenticates original corpus; no excerpt
        p = record['payload']; alias = 'L' + str(i)
        require(p['content_kind'] == 'ORIGINAL_CHUNK' and p['scientific_status'] == 'REVIEW_REQUIRED',
                'INELIGIBLE_LITERATURE')
        host['references'][alias] = {'kind': 'ORIGINAL_LITERATURE', 'record': record,
                                    'references': [evidence_reference(record, x) for x in p['locators']]}
        model['citations'].append({'ref': alias, 'source_id': p['bibliography']['source_id'],
            'title': p['bibliography']['title'], 'doi': p['bibliography']['doi'],
            'status': 'TRACEABLE_SEMANTIC_REVIEW_REQUIRED', 'rights': deepcopy(p['rights']),
            'warnings': deepcopy(record['warnings']),
            'omitted_mathematical_paragraphs': p['omitted_mathematical_paragraphs']})
    return CompactEvidence(model, host, _token=_TOKEN)


def reauthenticate(packet, case, *, literature=None):
    require(type(packet) is CompactEvidence, 'SEALED_PACKET_REQUIRED')
    host = packet.host_references()
    chunks = tuple(r['record']['payload']['chunk_id'] for r in host['references'].values()
                   if r['kind'] == 'ORIGINAL_LITERATURE')
    rebuilt = build_packet(case, tuple(host['panels']), task=host['task'], literature=literature, chunk_ids=chunks)
    require(rebuilt.packet_id == packet.packet_id, 'PACKET_SOURCE_CHANGED')
    return True


def resolve_reference(packet, alias):
    require(type(packet) is CompactEvidence and type(alias) is str, 'INVALID_PACKET_REFERENCE')
    refs = packet.host_references()['references']
    require(alias in refs, 'UNKNOWN_PACKET_REFERENCE')
    return deepcopy(refs[alias])


def fit_context(packet, question, count_tokens, *, context=4096, output_reserve=768, margin=128):
    """Caller supplies an authenticated local tokenizer; never truncate evidence."""
    require(type(packet) is CompactEvidence and type(question) is str and 1 <= len(question) <= 2000,
            'INVALID_LOCAL_REQUEST')
    require(type(context) is int and type(output_reserve) is int and type(margin) is int
            and context > output_reserve > 0 and margin >= 0, 'INVALID_CONTEXT_BUDGET')
    content = canonical({'question': question, 'evidence': packet.model_input()}).decode()
    tokens = count_tokens(content)
    require(type(tokens) is int and tokens >= 0 and tokens + output_reserve + margin <= context,
            'EVIDENCE_CONTEXT_EXCEEDED_NO_TRUNCATION')
    return content, tokens
