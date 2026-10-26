"""Gold-free draft interface. Trusted geometry and VLM proposals stay distinct."""
import json
from . import ministral_visual_intelligence as vision


def describe(image,profile,predict):
 """An owned local runtime supplies predict(png, profile); no path or gold input."""
 parts=[];lineage=[]
 for png,binding in vision.views(image,profile):
  result=predict(png,profile)
  if isinstance(result,str):
   try:result=vision.parse(result)
   except(ValueError,TypeError):result=None
  parts.append(result);lineage.append(binding)
 return {'status':'DRAFT_VISUAL_REVIEW_REQUIRED','proposal':vision.merge(parts),
  'parent_image_sha256':json.loads(image.metadata)['image_sha256'],'views':lineage,
  'numeric_authority':False,'source_authority':False,'publication_authorized':False,
  'human_review':'PENDING','production_authorized':False,'gold_accessed':False}


def authenticated_geometry_fallback(bundle,visual_draft=None):
 """Only the original trusted adapter can provide facts; VLM output cannot."""
 from tacticscopilot.integration.football_evidence_adapter import AuthenticatedFootballRegistry
 if type(bundle)is not AuthenticatedFootballRegistry:raise ValueError('ORIGINAL_AUTHENTICATED_FOOTBALL_REGISTRY_REQUIRED')
 records=bundle.records();visual=next((r for r in records if r['category']=='VISUAL'),None)
 if visual_draft is not None:
  if visual is None or visual_draft.get('parent_image_sha256')!=visual['payload']['image_sha256']:
   raise ValueError('VISUAL_AND_SOURCE_IMAGE_MISBOUND')
 summary=bundle.safe_summary()
 if not all(c['validation']['status']=='VERIFIED_DETERMINISTIC_FACT'for c in summary['numeric_claims']):
  raise ValueError('ORIGINAL_NUMERIC_VERIFICATION_REQUIRED')
 return {'origin':'ORIGINAL_AUTHENTICATED_HOST_NOT_MODEL_PERCEPTION','measurements':summary['numeric_claims'],
  'visual_draft':visual_draft,'visual_draft_is_source_evidence':False,
  'warnings':summary['warnings'],'limitations':summary['limitations'],'human_review':'PENDING',
  'benchmark':'NOT_ASSESSED','external_ai_transmission':'NOT_AUTHORIZED','production_authorized':False}
