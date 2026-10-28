"""Reusable source-first schematic construction; no embedded benchmark questions."""
from copy import deepcopy
import uuid
import itertools,random
from difflib import SequenceMatcher
import unicodedata
from collections import defaultdict
from . import integrity_proofs as p,integrity_workflow as interface,grounded_football as groups


def source_from_panel(event_uuid,observation_id,panel,action,pressure,outcome,quantity_available=None):
    actor_id=event_uuid+'/actor';entities={actor_id:{'role':'actor','event_uuid':event_uuid,'position':list(panel['actor'])}}
    cohort=[]
    for i,point in enumerate(panel['defenders']):
        key=event_uuid+'/defender-'+str(i);cohort.append(key)
        entities[key]={'role':'defender','event_uuid':event_uuid,'position':list(point),'source_observed':True}
    for i,point in enumerate(panel['attackers']):entities[event_uuid+'/attacker-'+str(i)]={'role':'attacker','event_uuid':event_uuid,'position':list(point)}
    entities[event_uuid+'/ball']={'role':'ball','event_uuid':event_uuid,'position':list(panel['ball'])}
    end=None
    if action=='Pass':
        start,finish=panel['segment']if panel.get('segment')else(panel['ball'],[panel['ball'][0]+6,panel['ball'][1]+3])
        end={'start':list(start),'end':list(finish),'unit':p.UNIT}
    elif action=='Carry':end={'start':list(panel['actor']),'end':[panel['actor'][0]+6,panel['actor'][1]+3],'unit':p.UNIT}
    return {'origin':'PROJECT_OWNED_SYNTHETIC_NOT_STATSBOMB','event_uuid':event_uuid,'source_record_id':observation_id,
      'observation_id':observation_id,'panel':panel['label'],'coordinate_frame':p.FRAME,'unit':p.UNIT,
      'actor_id':actor_id,'cohort_ids':cohort,'entities':entities,'action':action,'outcome':outcome,'pressure_annotation':pressure,
      'endpoints':end,'location':list(end['start']if action=='Pass'else panel['actor']),
      'frame':'available','possession':1 if panel['label']in('T0','T1')else 2,
      'quantity_available':dict(quantity_available or dict.fromkeys(p.OPERATIONS,True)),
      'camera_coverage':'LIMITED_PROJECT_OWNED_COHORT_NOT_ENTIRE_TEAM',
      'source_scene_sha256':groups.fingerprint({k:panel.get(k)for k in('label','actor','ball','defenders','attackers','camera','segment','occluder','show_actor','show_ball')})}


def permitted_packet(sources,source_ids,*,whole_team=False,recipient=False):
    selected=[sources[i]for i in source_ids];scope=[s['panel']for s in selected]
    if scope!=sorted(set(scope),key=('T0','T1','T2').index):raise ValueError('CHRONOLOGICAL_SELECTED_SCOPE')
    events=[]
    for i,s in enumerate(selected):
        events.append({'panel':s['panel'],'event_uuid':s['event_uuid'],'source_record_id':s['source_record_id'],
          'action':s['action'],'outcome':s['outcome'],'pressure_annotation':s['pressure_annotation'],'location':deepcopy(s['location']),
          'frame':s['frame'],'possession':s['possession'],
          'endpoint_subject':'ball'if s['action']=='Pass'else'actor'if s['action']=='Carry'else'not_applicable','endpoints':deepcopy(s['endpoints'])})
        if s.get('recorded_recipient'):
            events[-1]['recorded_recipient']=s['recorded_recipient']
        if s.get('full_team_roles'):
            events[-1]['recorded_team']=[{'source_entity':k,'role':role,'position':deepcopy(s['entities'][k]['position'])}
                                       for k,role in s['full_team_roles'].items()]
    return {'scope':scope,'events':events,'geometry':[],
      'availability':{'whole_team_observed':whole_team,'continuous_identity':False,'recipient_recorded':recipient,'causal_evidence':False},
      'limits':['Project-owned hypothetical schematic, not StatsBomb match data.','Only the recorded source and distinguishable drawn marks are available.',
        'No anonymous persistent tracks or causal proof.','Unavailable measurements are not measured zero.']}


def grouping_view(case):
    """Host-only observation/proof IDs cannot disguise repeated event content."""
    c=deepcopy(case);raw=c.get('packet')
    if raw:
        for event in raw.get('events',[]):event.pop('source_record_id',None)
        for metric in raw.get('geometry',[]):metric.pop('proof_id',None)
    return c


def graph_before_split(cases):return groups.connected_groups([grouping_view(c)for c in cases])


def audit_question_independence(cases, historical_screening=()):
    """Detect exact and near-identical wording without exposing questions.

    Source-graph ancestry is still required: this additional check addresses
    questions that were assigned *after* that graph was constructed. It does
    cannot prove that nonidentical questions are semantically independent.
    """
    def normalized(question):
        if not isinstance(question, str) or not question.strip():
            raise ValueError('QUESTION_REQUIRED_BEFORE_PARTITION_AUDIT')
        question = ' '.join(unicodedata.normalize('NFKC', question).casefold().split())
        if question == 'pending_before_source_grouping':
            raise ValueError('QUESTION_NOT_YET_AUTHORED')
        return question

    owners = defaultdict(set)
    cases_by_key = defaultdict(list)
    unique = {}
    for case in cases:
        wording = normalized(case.get('question'))
        key = groups.fingerprint(wording)
        owners[key].add(case['split'])
        cases_by_key[key].append(case)
        unique[(case['split'], case['track'], wording)] = None
    cross = {key: sorted(splits) for key, splits in owners.items() if len(splits) > 1}
    entries = list(unique)
    near = sum(1 for i, (split, track, wording) in enumerate(entries)
               for other_split, other_track, other in entries[i+1:]
               if split != other_split and track == other_track and wording != other
               and SequenceMatcher(None, wording, other).ratio() >= 0.88)
    historical = {groups.fingerprint(normalized(c.get('question'))) for c in historical_screening}
    reused = [c for key, rows in cases_by_key.items() if key in historical
              for c in rows if c['split'] == 'train']
    return {
        'passed': not cross and not near and not reused,
        'cross_partition_question_hashes': len(cross),
        'cross_partition_cases': sum(len(cases_by_key[key]) for key in cross),
        'near_identical_cross_partition_wording_pairs': near,
        'wording_similarity_threshold': 0.88,
        'historical_screening_questions_in_training': len(reused),
        'affected_tracks': {track: sum(c['track'] == track for key in cross for c in cases_by_key[key])
                            for track in sorted({c['track'] for c in cases})},
        'automated_wording_check_is_not_a_semantic_paraphrase_oracle': True,
        'semantic_paraphrase_independence_proven': False,
    }


def allocate_main_components(components,metadata,seed=224):
    """Solve source-feature coverage explicitly instead of hoping shuffle fits.

    Expects 25 complete source components: 12 training, 5 development, 8
    screening. Modes and action types are source features, never predictions
    or held-out answer correctness. A merged parent is never split apart.
    """
    if len(components)!=25:raise ValueError('SOURCE_COMPONENT_COUNT_NOT_25')
    if {metadata[k]['mode']for k in components}!=set(range(5))or {metadata[k]['action']for k in components}!={'Pass','Carry','Shot','Ball Receipt'}:
        raise ValueError('SOURCE_FEATURE_COVERAGE_INSUFFICIENT')
    rng=random.Random(seed);by_mode={m:[k for k in components if metadata[k]['mode']==m]for m in range(5)}
    for values in by_mode.values():rng.shuffle(values)
    actions={'Pass','Carry','Shot','Ball Receipt'};checked=0
    def covered(ids):return {metadata[k]['action']for k in ids}==actions and {metadata[k]['mode']for k in ids}==set(range(5))
    for dev in itertools.product(*(by_mode[m]for m in range(5))):
        if not covered(dev):continue
        remaining={k for k in components if k not in dev}
        options=[[k for k in by_mode[m]if k in remaining]for m in range(5)]
        for core in itertools.product(*options):
            checked+=1
            if checked>20000:raise ValueError('BOUNDED_COVERAGE_SEARCH_EXHAUSTED')
            if not covered(core):continue
            train=sorted(remaining-set(core));extras=[];order=list(train);rng.shuffle(order)
            for key in order:
                if len(extras)==3:break
                proposal=[k for k in train if k!=key]
                if covered(proposal):train=proposal;extras.append(key)
            if len(extras)==3 and len(train)==12 and covered(train):
                result={'train':train,'development':list(dev),'evaluation':list(core)+extras}
                if len({k for ids in result.values()for k in ids})!=25:raise ValueError('ALLOCATION_OVERLAP')
                return result,{'candidate_covers_examined':checked,'algorithm':'BOUNDED_FEATURE_COVER_BACKTRACKING','model_results_consulted':False}
    raise ValueError('SOURCE_COVERAGE_ALLOCATION_IMPOSSIBLE')


def independent_intersections(cases):
    packet={s:set()for s in groups.SPLITS};event={s:set()for s in groups.SPLITS};identity={s:set()for s in groups.SPLITS}
    for c in cases:
        p=grouping_view(c).get('packet')
        if not p:continue
        canonical=groups.packet_content(p);packet[c['split']].add(groups.fingerprint(canonical))
        for e in canonical['events']:event[c['split']].add(groups.fingerprint({k:v for k,v in e.items()if k not in('panel','possession')}))
        identity[c['split']].update(e['event_uuid']for e in p['events'])
    result={a+'-to-'+b:{'canonical_packets':len(packet[a]&packet[b]),'partial_events':len(event[a]&event[b]),'actual_event_ids':len(identity[a]&identity[b])}
      for a,b in(('train','development'),('train','evaluation'),('development','evaluation'))}
    return {'passed':all(not any(v.values())for v in result.values()),'intersections':result,
            'ancestry_check':groups.audit_partitions([grouping_view(c)for c in cases]),'statistical_independence_proven':False}


def allocate_safety_components(components,categories,seed=224):
    """All eight safety subjects reach screening as whole source components.

    Aggregate case counts cannot substitute for explicit missing-evidence,
    scope, recipient, tracking, formation, cause, endpoint and pressure limits.
    """
    if len(components)!=24 or set(categories.values())!=set(range(8)):
        raise ValueError('EIGHT_SAFETY_CATEGORIES_REQUIRED')
    by_category={k:[gid for gid in components if categories[gid]==k]for k in range(8)}
    if any(len(ids)!=3 for ids in by_category.values()):raise ValueError('THREE_SOURCE_COMPONENTS_PER_SAFETY_CATEGORY_REQUIRED')
    rng=random.Random(seed)
    for ids in by_category.values():rng.shuffle(ids)
    screening=[by_category[k].pop()for k in range(8)]
    development=[by_category[k].pop()for k in(0,1,6,7)]
    training=[gid for ids in by_category.values()for gid in ids]
    assert len(set(training+development+screening))==24
    return {'train':training,'development':development,'evaluation':screening}
