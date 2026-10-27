"""Gold-free experimental request construction, not a new inference service.

The caller owns source authentication. File hash agreement binds supplied
bytes, not rights, scientific truth, or benchmark eligibility. Real numerical
claims still require the existing trusted evidence registry and verifier.
"""
from copy import deepcopy
from pathlib import Path
import hashlib
from .balanced_recovery import messages,previous


def request(*,track,question,selected_panels,permitted_packet,image_references):
    if track not in('text','visual','combined','explain'):raise ValueError('TRACK')
    if not isinstance(question,str)or not question.strip()or len(question)>4000:raise ValueError('QUESTION')
    if type(selected_panels)is not list or selected_panels!=sorted(set(selected_panels),key=('T0','T1','T2').index):raise ValueError('SCOPE')
    def reject_gold(value):
        if isinstance(value,dict):
            if set(value)&{'gold','target','expected','answer_key','label','hidden_geometry'}:raise ValueError('PRIVILEGED_LABEL')
            for item in value.values():reject_gold(item)
        if isinstance(value,list):
            for item in value:reject_gold(item)
    packet=deepcopy(permitted_packet);reject_gold(packet)
    if packet is not None:
        if packet.get('scope')!=selected_panels:raise ValueError('SCOPE_BINDING')
        if any(e.get('panel')not in selected_panels for e in packet.get('events',[])):raise ValueError('EVENT_BINDING')
    paths=[];hashes=[]
    for ref in image_references:
        path=Path(ref['path']).resolve()
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if digest!=ref['sha256']:raise ValueError('IMAGE_BINDING')
        paths.append(path);hashes.append(digest)
    output=messages({'track':track,'question':question,'packet':packet},paths)
    return {'messages':output,'input_content_sha256':previous.content_digest(output),'image_sha256':hashes,
            'selected_panels':list(selected_panels),'source_authentication':'CALLER_TRUST_BOUNDARY_NOT_ESTABLISHED_HERE',
            'model_output_status':'UNTRUSTED_DRAFT_REVIEW_REQUIRED','gold_received':False,'production_authorized':False}
