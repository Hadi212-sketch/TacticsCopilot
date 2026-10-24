"""Offline request/validation adapter for an explicitly pinned qualified winner.

No runtime starts here. A future authorized host supplies an authenticated case
and independently pinned selection-manifest ID. A failed study cannot enable it.
"""
import json,re
from . import model_championship as study,championship_runtime as rt
from . import tactical_semantics as frozen,evidence_binding as old,semantic_integration as r3
from .case_evidence import AuthenticatedCase
from .document_extraction import config_hash
from .local_llm_context import PINS
from .tactical_geometry import require,TacticalError

VERSION='qualified-championship-text-adapter-v1'


class SelectedController:
    def __init__(self,manifest,*,trusted_manifest_id):
        require(type(manifest) is dict and type(trusted_manifest_id) is str and re.fullmatch('[0-9a-f]{64}',trusted_manifest_id),
                'TRUSTED_MANIFEST_PIN_REQUIRED')
        require(manifest.get('configuration_id')==trusted_manifest_id==config_hash({k:v for k,v in manifest.items() if k!='configuration_id'}),
                'SELECTION_MANIFEST_CHANGED')
        require(manifest.get('restricted_adoption_allowed') is True and manifest.get('semantic_status')=='PASS',
                'NO_QUALIFIED_CHAMPIONSHIP_WINNER')
        row=manifest['selected_text'];key=row['id']
        require(key in rt.TAGS and row['tag']==rt.TAGS[key],'UNREVIEWED_SELECTED_MODEL')
        require(manifest['runtime_sha256']==PINS['runtime_executable_sha256'] and manifest['runtime_version']=='0.40.8'
                and manifest['text_options']==study.TEXT_OPTIONS,'SELECTED_CONFIGURATION_CHANGED')
        self.key=key;self.identity=json.loads(json.dumps(row));self.thinking=manifest['thinking_disabled'][key]
        self.configuration_id=trusted_manifest_id

    def _events(self,case,panels):
        require(type(case) is AuthenticatedCase,'TRUSTED_CASE_REQUIRED')
        old.BindingSpec(panels)
        events=case.summary()['panels']
        require(set(panels)<={e['panel'] for e in events},'SELECTED_PANEL_UNAVAILABLE')
        return events

    def intent_request(self,case,question,panels):
        self._events(case,panels)
        return study.text_request(self.key,question,panels,'intent',thinking=self.thinking)

    def perspective_request(self,case,question,panels,raw_intent,*,target,relation='EVENT_LOCAL'):
        events=self._events(case,panels);decision=frozen.parse(raw_intent,'intent')
        require(decision['intent']=='factors','PERSPECTIVE_ON_WRONG_INTENT')
        result=study.host(question,events,panels,decision,target=target,relation=relation)
        require(result['status']=='PERSPECTIVE_SELECTION_REQUIRED','NO_ELIGIBLE_PERSPECTIVE_REQUEST')
        candidates=result['analysis']['candidates'];require(len(candidates)>=2,'NO_MEANINGFUL_MODEL_CHOICE')
        return study.text_request(self.key,question,panels,'perspective',candidates,
                                  [e for e in events if e['panel'] in panels],self.thinking)

    def render(self,case,question,panels,raw_intent,raw_perspective=None,*,target='recorded_outcome',relation='EVENT_LOCAL'):
        events=self._events(case,panels)
        try:
            decision=frozen.parse(raw_intent,'intent');pre=study.host(question,events,panels,decision,target=target,relation=relation)
            perspective=None
            if raw_perspective is not None:
                choices=pre['analysis']['candidates'] if pre['analysis'] else []
                perspective=frozen.parse(raw_perspective,'perspective',choices)['perspective']
            if pre['status']=='UNSUPPORTED_SCOPE':
                return {'status':'UNSUPPORTED_SCOPE','results':[],'model_decision_corrected_by_host':False}
            return r3.answer(case,question,{'intent':decision['intent'],'scope':'UNSPECIFIED'},perspective,
                             explicit_panels=panels,outcome_target=target,relationship=relation)
        except (TacticalError,KeyError,TypeError,ValueError):
            return {'status':'INVALID_MODEL_OUTPUT_OR_UNAVAILABLE_EVIDENCE','results':[],
                    'model_decision_corrected_by_host':False,'external_ai_transmission':'NOT_AUTHORIZED'}
