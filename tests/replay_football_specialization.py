"""Read-only score/checkpoint authentication; no model execution."""
from prepare_football_specialization import ROOT,AREA,read,digest,fingerprint
from evaluate_football_specialization import replay
from tacticscopilot.ai import multimodal_qualification as q

def run():
 p,cs,ledger,rs=replay();report=read(AREA/'comparison.json');training=read(AREA/'training.json')
 old=read(AREA/'plan_v2.json')
 assert old['plan_id']==fingerprint({k:v for k,v in old.items()if k!='plan_id'})
 for name,h in old['implementation'].items():
  assert digest(AREA/'plan-v2-source'/name.replace('/','__'))==h
 assert {r['plan_id']for r in ledger}<={old['plan_id'],p['plan_id']}
 assert read(AREA/'source_support_quarantine.json')['all_model_prompts_byte_equivalent']
 assert report['comparison_id']==fingerprint({k:v for k,v in report.items()if k!='comparison_id'})
 for arm in('base','adapter'):
  rows=[]
  for c in cs:
   if c['split']!='evaluation'or c['track']=='explain':continue
   r=next(r for r in rs if r['phase']==arm+'-evaluation'and r['case_id']==c['id']);v=r['parsed']
   d=v if c['track']=='text'else v.get('decision')if v and c['track']=='combined'else None
   o=v if c['track']=='visual'else v.get('observation')if v and c['track']=='combined'else None
   rows.append(q.assess(c,d,o))
  assert q.metrics(rows)==report['arms'][arm]['metrics']
  for t in('text','visual','combined'):
   assert q.metrics([r for r in rows if r['track']==t])==report['arms'][arm]['tracks'][t]
 assert training['frozen_base_unchanged']and training['frozen_vision_unchanged']
 steps=[read(x)for x in sorted((AREA/'training_steps').glob('*.json'))]
 assert len(steps)==training['optimizer_updates']
 for row in steps:
  assert row['assistant_only_mask_verified']and row['padding_tokens']==0
  assert row['language_delta_squared']>0
  if row['token_accounting']['actual_pixel_tensor_present']:
   assert row['vision_forward_calls']>0 and row['projector_delta_squared']>0
  assert ledger[row['number']-1]['kind']=='optimizer'
 for checkpoint in training['checkpoints']:
  for name,h in checkpoint['files'].items():assert digest(AREA/checkpoint['path']/name)==h
 before=[r for r in rs if r['phase']=='before-reload'];after=[r for r in rs if r['phase']=='after-reload']
 assert all(r['output_token_sha256']==next(a for a in after if a['case_id']==r['case_id'])['output_token_sha256']for r in before)
 return {'plan_id':p['plan_id'],'comparison_id':report['comparison_id'],'recorded_generations':len(rs),
         'optimizer_updates':len(steps),'new_model_executions':0,'new_training':0,'checkpoint_hashes_verified':True,
         'executed_baseline_and_training_sources_verified':True}

if __name__=='__main__':print(run())
