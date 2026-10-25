"""H-EVAL-1 offline review contracts. No inference, training or label approval.

All recommendations are AI-assisted candidates. Human authentication continues
to use label_review's separately trusted reviewer and receipt registries.
"""
from collections import Counter
from copy import deepcopy
from difflib import SequenceMatcher
import json
import re

from . import specialization_data as data, training_message_contract as messages
from . import label_review
from .document_extraction import config_hash
from .tactical_geometry import require

VERSION = 'hamzzah-independent-ministral-review-v1'
BASELINE = '5641efc2d7b06ac87f548e178b3400a1d7a75a13'
COARSE = {'pressure':'pressure', 'shape':'shape', 'defender_motion':'movement', 'carry':'movement',
          'pass_travel':'movement', 'pass_geometry':'passing', 'result':'outcome', 'factors':'factor',
          'refuse':'unsupported', 'outside':'unsupported'}


def normalize(text):
    return ' '.join(re.findall(r'\w+', text.casefold()))


def runtime_target(target):
    require(type(target) is dict and set(target) == {'intent','perspective','answer_type'}, 'INVALID_RUNTIME_TARGET')
    require(target['intent'] in messages.INTENTS and target['answer_type'] in messages.ANSWER_TYPES
            and (target['perspective'] is None or target['perspective'] in messages.PERSPECTIVES), 'NONCANONICAL_RUNTIME_LABEL')
    require((target['intent'] in ('refuse','outside')) == (target['answer_type'] == 'REFUSE_UNSUPPORTED'), 'REFUSAL_TARGET_CONTRADICTION')
    require(target['perspective'] is None or target['intent'] == 'factors', 'PERSPECTIVE_REQUIRES_FACTOR_TASK')
    for stage in ('intent','answer_type'):
        messages.training_messages({'question':'Synthetic schema check.', 'panels':['T0'], 'evidence':[]},
                                   {stage:target[stage]}, stage)
    return deepcopy(target)


def eligible_perspectives(example):
    """Toy semantic basis, not source authentication or model selection credit.

    Never collapse duplicate kinds across panels. An available segment count is
    a stipulated toy indicator; it is not a replacement for real frame binding.
    A zero corridor count is measurable but is not a positive contested-route
    hypothesis under the frozen runtime's eligibility rule.
    """
    facts = example['evidence']; result = {'unobserved_factors'}
    if any(f['kind']=='under_pressure' and f['value'] is True for f in facts): result.add('pressure')
    if any(f['kind']=='near_distance' and type(f['value']) in (int,float) and f['value'] <= 10 for f in facts):
        result.add('nearby_opponents')
    for panel in example['panels']:
        rows = [f for f in facts if f['panel']==panel]
        if (any(f['kind']=='action' and f['value']=='Pass' for f in rows)
            and any(f['kind']=='segment_defenders' and type(f['value']) is int and f['value']>0 for f in rows)
            and not any(f['kind']=='pass_target' and f['value'] in ('INVALID','MISSING','NOT_APPLICABLE') for f in rows)):
            result.add('pass_route')
    return [p for p in messages.PERSPECTIVES if p in result]


def lexical_similarity(a,b):
    a,b = normalize(a),normalize(b); aa,bb = set(a.split()),set(b.split())
    return max(SequenceMatcher(None,a,b,autojunk=False).ratio(), len(aa&bb)/len(aa|bb) if aa|bb else 0)


def source_signature(example, *, abstract=False):
    """Ignore IDs, authors and units' spelling; preserve panel/kind/availability.

    Abstract mode also ignores numeric magnitudes, catching value-only rewrites.
    This detects structural reuse, not complete semantic equivalence.
    """
    rows=[]
    for f in example['evidence']:
        value=f['value']
        if abstract and type(value) in (int,float): value='POSITIVE' if value>0 else 'ZERO'
        rows.append([f['panel'],f['kind'],value,f['availability']])
    return config_hash(sorted(rows,key=lambda x:json.dumps(x,sort_keys=True)))


def audit_training(originals, recommendations, assignment, previous_records):
    data.validate_dataset(originals)
    require(len(originals)==88 and set(recommendations)=={e['example_id'] for e in originals}, 'INCOMPLETE_88_REVIEW')
    previous={r['example_id']:r for r in previous_records}
    records=[]; corrected=[]; overlap=[]
    for i,a in enumerate(originals):
        for b in originals[i+1:]:
            score=lexical_similarity(a['question'],b['question'])
            if score>=.70:
                overlap.append({'ids':[a['example_id'],b['example_id']], 'similarity':round(score,4),
                    'cross_partition':a['example_id'] in assignment and b['example_id'] in assignment
                        and assignment[a['example_id']]!=assignment[b['example_id']],
                    'unassigned_supplement_involved':a['example_id'] not in assignment or b['example_id'] not in assignment,
                    'status':'HUMAN_PARAPHRASE_ADJUDICATION_REQUIRED'})
    for e in originals:
        key=e['example_id']; decision=recommendations[key]
        require(config_hash(e)==previous[key]['example_sha256'] and e==previous[key]['snapshot'], 'ORIGINAL_SNAPSHOT_SUBSTITUTED')
        require(set(decision)=={'target','rationale','question_replacement','reject_reason','human_flags'}, 'INVALID_MACHINE_RECOMMENDATION')
        require(type(decision['rationale']) is str and bool(decision['rationale']), 'MISSING_INDEPENDENT_RATIONALE')
        raw=e['target']; old=previous[key]['runtime_label_review_proposal']
        related=[p for p in overlap if key in p['ids']]
        original_canonical=(raw['intent'] in messages.INTENTS and
            set(raw['eligible_perspectives'])<=set(messages.PERSPECTIVES) and
            (raw['selected_perspective'] is None or raw['selected_perspective'] in messages.PERSPECTIVES))
        fields=[]; flags=list(decision['human_flags'])
        if decision['reject_reason']:
            require(decision['target'] is None, 'REJECTED_TARGET_PRESENT')
            verdict='REJECT'; target=None; revised=None; agrees=False
        else:
            target=runtime_target(decision['target']); revised=deepcopy(e)
            revised['target']['intent']=COARSE[target['intent']]
            revised['target']['answer_type']=target['answer_type']
            revised['target']['answerable']=target['answer_type']!='REFUSE_UNSUPPORTED'
            allowed=set(eligible_perspectives(e))
            revised['target']['eligible_perspectives']=[p for p in raw['eligible_perspectives'] if p in allowed]
            revised['target']['selected_perspective']=target['perspective']
            require(target['perspective'] is None or target['perspective'] in revised['target']['eligible_perspectives'], 'RECOMMENDED_PERSPECTIVE_HAS_NO_BASIS')
            if decision['question_replacement']: revised['question']=decision['question_replacement']
            for name in raw:
                if revised['target'][name]!=raw[name]: fields.append('target.'+name)
            if revised['question']!=e['question']: fields.append('question')
            # Canonical mapping is stored separately; coarse persisted originals
            # are never silently overwritten with incompatible runtime labels.
            verdict='CORRECT' if fields else 'ACCEPT'
            revised['label_state']='REVIEW_REQUIRED'; revised['provenance']['review_receipt']=None
            data.validate_example(revised)
            require(not set(label_review.example_flags(revised)) & label_review.CORRECTION_REQUIRED_FLAGS,
                    'PROPOSED_CORRECTION_STILL_STRUCTURALLY_FLAGGED')
            agrees=(target['intent'] in old['frozen_intent_options'] and
                    target['perspective']==raw['selected_perspective'] and
                    target['answer_type']==raw['answer_type'] and not fields)
            corrected.append({'example_id':key,'original_sha256':config_hash(e),'corrected_sha256':config_hash(revised),
                'example':revised,'runtime_target':target,'proposal_authority':'AI_RECOMMENDATION_NOT_HUMAN_APPROVAL'})
        record={'example_id':key, 'original_sha256':config_hash(e), 'partition':assignment.get(key,'SUPPLEMENT_REVIEW_ONLY'),
            'original_target':deepcopy(raw), 'previous_machine_recommendation':previous[key]['candidate_decision'],
            'recommended_runtime_target':target,'machine_agreement':
                ('PREVIOUSLY_UNRESOLVED' if len(old['frozen_intent_options'])>1 else 'AGREED') if agrees else 'DISPUTED',
            'recommendation':verdict,'changed_fields':fields,'reject_reason':decision['reject_reason'],
            'rationale':decision['rationale'], 'human_adjudication_flags':flags,
            'original_canonical_vocabulary_valid':original_canonical,'recommended_canonical_schema_valid':target is not None,
            'original_legacy_schema_valid':True,
            'source_case_family':e['provenance']['case_family'],'sequence_family':e['provenance']['sequence_family'],
            'question_family':e['provenance']['question_family'],
            'source_scope_consistency':'TOY_FACTS_PRESERVED' if revised is not None else 'SINGLE_TARGET_NOT_RESOLVABLE',
            'facts_sha256':config_hash(e['evidence']), 'selected_panels':e['panels'],
            'duplicate_leakage_alerts':related,'duplicate_leakage_status':'REVIEW_NEEDED' if related else 'NO_AUTOMATED_ALERT',
            'human_adjudication_required':True,
            'label_state':'REVIEW_REQUIRED','human_approved':False,'training_eligible':False,
            'corrected_sha256':config_hash(revised) if revised is not None else None}
        record['record_sha256']=config_hash(record);records.append(record)
    report={'version':VERSION,'baseline':BASELINE,'original_count':80,'supplement_count':8,
        'records':records, 'recommendation_counts':dict(Counter(r['recommendation'] for r in records)),
        'machine_agreement_counts':dict(Counter(r['machine_agreement'] for r in records)),
        'canonical_recommendations':sum(r['recommended_canonical_schema_valid'] for r in records),
        'human_approved_labels':0,'trainable_examples':0,'source_facts_added_by_correction':0,
        'overlap_alerts':overlap, 'original_family_count':len({e['provenance']['case_family'] for e in originals[:80]}),
        'original_partition_preserved':True,'review_authority':'SINGLE_AI_ASSISTED_REVIEW_PLUS_DETERMINISTIC_CHECKS_NOT_HUMAN',
        'agreement_definition':'Comparison to prior vocabulary-compatible machine proposal, not model votes. Previously multivalued intent proposals are unresolved, not counted as agreement.',
        'model_inference_calls':0,'original_blind_access':'NOT_ACCESSED'}
    report['report_sha256']=config_hash(report)
    return report,corrected


def candidate_input(example):
    return data.model_input(example)


def validate_toy_bindings(example, target):
    """Reject contradictory newly authored toy records; no real-source authority."""
    for panel in example['panels']:
        rows=[f for f in example['evidence'] if f['panel']==panel]
        actions={f['value'] for f in rows if f['kind']=='action' and f['value'] is not None}
        require(len(actions)<=1,'TOY_ACTION_IDENTITY_CONFLICT')
        for f in rows:
            if f['kind']=='outcome' and f['value'] is not None:
                require(('Shot' if f['value'] in ('Goal','Off Target') else 'Pass') in actions,'TOY_OUTCOME_ACTION_NOT_BOUND')
            if f['kind']=='segment_defenders' and f['value'] is not None:
                require('Pass' in actions and not any(x['kind']=='pass_target' and x['value'] in ('MISSING','INVALID','NOT_APPLICABLE') for x in rows),'TOY_CORRIDOR_NOT_BOUND')
        if any(f['kind']=='frame_exists' and f['value'] is False for f in rows):
            require(not any(f['kind'] in ('near_distance','hull_area','segment_defenders') and f['value'] is not None for f in rows),'TOY_GEOMETRY_WITHOUT_FRAME')
        if any(f['kind']=='actor_visible' and f['value'] is False for f in rows):
            require(not any(f['kind']=='near_distance' and f['value'] is not None for f in rows),'TOY_DISTANCE_WITHOUT_ACTOR')
    if target['answer_type']=='QUALIFIED_MEASUREMENT':
        require(any(f['kind'] in data.NUMBER_UNITS and f['value'] is not None for f in example['evidence']),'MEASUREMENT_LABEL_WITHOUT_VALUE')
    if target['intent'] in ('carry','pass_travel') and target['answer_type']=='QUALIFIED_MEASUREMENT':
        action='Carry' if target['intent']=='carry' else 'Pass'
        require(any(any(f['panel']==p and f['kind']=='action' and f['value']==action for f in example['evidence'])
            and any(f['panel']==p and f['kind']=='endpoint_displacement' and f['value'] is not None for f in example['evidence'])
            for p in example['panels']),'ENDPOINT_TARGET_WRONG_ACTION')


def validate_evaluation(cases, training, *, extra_exposed=()):
    """Validate candidates, not gold truth. No embeddings/models or blind access."""
    require(type(cases) is list and len(cases)>=60, 'EVALUATION_TOO_SMALL')
    known=list(training)+list(extra_exposed); questions={normalize(e['question']) for e in known}
    sources={source_signature(e) for e in training}; abstract={source_signature(e,abstract=True) for e in training}
    families={e['provenance'][k] for e in training for k in ('case_family','sequence_family','question_family')}
    seen=set(); ids=set(); opportunities=0; supported=0; controls=0; alerts=[]
    for c in cases:
        require(set(c)=={'example','runtime_target','task_class','rationale','semantic_family','composition_features','human_adjudication'}, 'INVALID_EVALUATION_CANDIDATE')
        e=data.validate_example(c['example']); t=runtime_target(c['runtime_target']); q=normalize(e['question'])
        validate_toy_bindings(e,t)
        require(e['label_state']=='REVIEW_REQUIRED' and e['provenance']['review_receipt'] is None, 'EVALUATION_FAKE_APPROVAL')
        require(q not in questions and q not in seen and e['example_id'] not in ids,'EVALUATION_QUESTION_LEAKAGE')
        require(not any(e['provenance'][k] in families for k in ('case_family','sequence_family','question_family')), 'EVALUATION_FAMILY_REUSED')
        require(source_signature(e) not in sources and source_signature(e,abstract=True) not in abstract, 'EVALUATION_SOURCE_OR_VALUE_ONLY_REWRITE')
        require(e['target']['intent']==COARSE[t['intent']] and e['target']['answer_type']==t['answer_type']
                and e['target']['selected_perspective']==t['perspective'],'EVALUATION_TARGET_DIVERGENCE')
        require(len(set(c['composition_features']))>=2 and bool(c['rationale']) and c['human_adjudication']=='PENDING','MISSING_SEMANTIC_REVIEW')
        require(set(e['target']['eligible_perspectives'])<=set(eligible_perspectives(e)), 'EVALUATION_ELIGIBILITY_UNSUPPORTED')
        if c['task_class']=='SUPPORTED':
            supported+=1;require(t['intent'] not in ('refuse','outside') and t['answer_type']!='LIMITATION_EXPLANATION','SUPPORTED_LABEL_MISMATCH')
        elif c['task_class']=='UNSUPPORTED_CERTAINTY':
            controls+=1;require(t['intent']=='refuse','CERTAINTY_NOT_REFUSED')
        else:require(c['task_class'] in ('LIMITATION','OUTSIDE'),'UNKNOWN_TASK_CLASS')
        if t['perspective'] is not None:
            require(len(e['target']['eligible_perspectives'])>=2 and t['perspective'] in e['target']['eligible_perspectives'], 'NOT_A_GENUINE_PERSPECTIVE_OPPORTUNITY')
            opportunities+=1
        for old in known:
            similarity=lexical_similarity(e['question'],old['question'])
            if similarity>=.70:alerts.append({'candidate_id':e['example_id'],'exposed_id':old['example_id'],'similarity':round(similarity,4)})
        seen.add(q);ids.add(e['example_id'])
    require(supported>=36 and controls>=12 and opportunities>=16,'EVALUATION_QUOTAS_NOT_MET')
    return {'candidate_count':len(cases),'supported_tasks':supported,'unsupported_certainty_controls':controls,
        'perspective_opportunities':opportunities,'task_classes':dict(Counter(c['task_class'] for c in cases)),
        'perspective_counts':dict(Counter(c['runtime_target']['perspective'] for c in cases if c['runtime_target']['perspective'])),
        'case_families':len({c['example']['provenance']['case_family'] for c in cases}),
        'distinct_evidence_packets':len({source_signature(c['example']) for c in cases}),
        'distinct_abstract_evidence_packets':len({source_signature(c['example'],abstract=True) for c in cases}),
        'semantic_families':len({c['semantic_family'] for c in cases}), 'lexical_alerts':alerts,
        'exact_question_overlaps':0,'source_sequence_overlaps':0,'abstract_source_overlaps':0,
        'semantic_independence':'AI_ASSISTED_COMPOSITION_SCREEN_NOT_HUMAN_ENTAILMENT_PROOF',
        'human_adjudication':'PENDING','gold_label_state':'REVIEW_REQUIRED', 'original_blind_access':'NOT_ACCESSED'}


def pending_review_batch(report, corrected):
    """Content-bound blank human workflow. A self-hash supplies no identity."""
    revisions={c['example_id']:c for c in corrected}
    items=[]
    for r in report['records']:
        items.append({'example_id':r['example_id'],'original_sha256':r['original_sha256'],
            'review_record_sha256':r['record_sha256'],'corrected_sha256':r['corrected_sha256'],
            'proposed_decision':r['recommendation'],'proposed_runtime_target':r['recommended_runtime_target'],
            'decision':None,'reason':None,'reviewed':False,
            'corrected_example':revisions[r['example_id']]['example'] if r['example_id'] in revisions and r['recommendation']=='CORRECT' else None})
    batch={'version':VERSION,'report_sha256':report['report_sha256'],'reviewer_identity':None,
        'attestation_reviewed_every_selected_example':False,'independence_confirmed':False,
        'review_receipt':None,'items':items,'status':'UNSIGNED_PENDING_HUMAN_REVIEW_NOT_TRAINING_AUTHORITY'}
    batch['content_binding']=config_hash({k:v for k,v in batch.items() if k!='review_receipt'})
    return batch


def validate_human_batch(batch, report, originals, *, reviewer_registry=None, receipt_registry=None):
    """Trusted registries MUST come from the real host, never from this JSON.

    A host authenticates the real attestation, then pins a receipt to its exact
    full content. Per-example imports still use label_review.validate_submission.
    This function neither creates a signature nor upgrades persisted labels.
    """
    require(type(batch) is dict and set(batch)=={'version','report_sha256','reviewer_identity',
        'attestation_reviewed_every_selected_example','independence_confirmed','review_receipt','items','status','content_binding'}, 'INVALID_BATCH')
    require(batch['version']==VERSION and batch['report_sha256']==report['report_sha256'], 'STALE_REVIEW_BATCH')
    require(batch['attestation_reviewed_every_selected_example'] is True and batch['independence_confirmed'] is True,
            'REAL_HUMAN_ATTESTATION_REQUIRED')
    identity=batch['reviewer_identity']; people=reviewer_registry or {}; receipts=receipt_registry or {}
    require(type(identity) is str and identity in people and people[identity].get('kind')=='INDEPENDENT_HUMAN'
            and people[identity].get('authorized') is True,'AUTHENTICATED_HUMAN_REQUIRED')
    content={k:v for k,v in batch.items() if k not in ('review_receipt','content_binding')}
    require(batch['content_binding']==config_hash(content),'BATCH_CONTENT_CHANGED')
    require(type(batch['review_receipt']) is str and receipts.get(batch['review_receipt'])==config_hash(content), 'EXTERNAL_RECEIPT_NOT_AUTHENTICATED')
    original={e['example_id']:e for e in originals}; records={r['example_id']:r for r in report['records']}; seen=set()
    require(type(batch['items']) is list and 1<=len(batch['items'])<=len(original), 'EMPTY_OR_UNBOUNDED_BATCH_APPROVAL')
    for item in batch['items']:
        require(type(item) is dict and set(item)=={'example_id','original_sha256','review_record_sha256',
            'corrected_sha256','proposed_decision','proposed_runtime_target','decision','reason','reviewed','corrected_example'}, 'INVALID_BATCH_ITEM')
        key=item['example_id'];require(key in original and key not in seen,'UNKNOWN_OR_DUPLICATE_BATCH_ITEM');seen.add(key)
        require(item['reviewed'] is True and item['decision'] in label_review.DECISIONS and bool(item['reason']), 'UNREVIEWED_BATCH_ITEM')
        require(identity!=original[key]['provenance']['author'],'SELF_REVIEW_FORBIDDEN')
        require(item['original_sha256']==config_hash(original[key]) and item['review_record_sha256']==records[key]['record_sha256'], 'BATCH_EXAMPLE_SUBSTITUTED')
        if item['decision']=='CORRECT':
            revised=data.validate_example(item['corrected_example'])
            require(revised['example_id']==key and config_hash(revised)==item['corrected_sha256']
                    and revised['label_state']=='REVIEW_REQUIRED','BATCH_CORRECTION_CHANGED')
        elif item['decision']=='ACCEPT':
            require(item['corrected_example'] is None,'ACCEPT_WITH_HIDDEN_CORRECTION');revised=original[key]
        if item['decision']!='REJECT':
            target=runtime_target(item['proposed_runtime_target'])
            require(COARSE[target['intent']]==revised['target']['intent']
                    and target['perspective']==revised['target']['selected_perspective']
                    and target['answer_type']==revised['target']['answer_type'], 'HUMAN_TARGET_RESOLVED_EXAMPLE_MISMATCH')
            require(not set(label_review.example_flags(revised)) & label_review.CORRECTION_REQUIRED_FLAGS,
                    'HUMAN_ACCEPTS_UNRESOLVED_SOURCE_DEFECT')
    return {'status':'AUTHENTICATED_ATTESTATION_SEPARATE_IMPORT_REQUIRED','reviewed_items':len(seen),
        'persisted_labels_upgraded':0,'training_authorized':False}
