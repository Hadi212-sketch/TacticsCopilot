"""At most one image-conditioned engineering update, never a visual quality run.

No downloads, fallback processor, adapter save or semantic training approval.
Executed only after the locked text comparison has completed.
"""
import json
import os
import socket
import threading
import time
from pathlib import Path

import run_ministral_recovery as r


def run():
    plan,_=r.check();final=r.read(r.AREA/'final_summary.json');r.pin(final,'summary_id')
    assert final['all_runs_finished']
    directory=r.AREA/'multimodal_probe';directory.mkdir(exist_ok=False)
    visual=r.read(r.AREA/'visual_dataset_v2.json');r.pin(visual,'visual_dataset_id')
    control=next(t for t in visual['trials']if t['id']=='VD1')
    path=r.AREA/'visual_images/VD1.png';assert r.prior.digest(path)==control['image_sha256']
    spec=r.save('multimodal_probe/plan.json',{'text_final_summary':final['summary_id'],'control':'VD1',
        'image_sha256':control['image_sha256'],'target':'KNOWN_RENDERED_PANEL_T0_ENGINEERING_CONTROL',
        'maximum_optimizer_steps':1,'maximum_actual_tokens':512,'maximum_seconds':180,
        'frozen_vision_and_projector':True,'adapter_saved':False,'downloads':0,
        'no_visual_accuracy_or_training_quality_claim':True,'implementation_sha256':r.prior.digest(__file__)},'probe_plan_id')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    original=socket.socket.connect
    def deny(*a,**k):raise RuntimeError('NO_NETWORK_OR_PROCESSOR_DOWNLOAD')
    socket.socket.connect=deny
    result={'probe_plan_id':spec['probe_plan_id'],'status':'BLOCKED','optimizer_updates':0,
            'adapter_saved':False,'new_generation_requests':0,'human_approvals':0}
    runtime=None
    try:
        from transformers import AutoProcessor
        import torch
        processor=AutoProcessor.from_pretrained(r.prior.CHECKPOINT,local_files_only=True,trust_remote_code=False)
        result['processor_class']=type(processor).__name__
        messages=[{'role':'user','content':[{'type':'image','url':str(path)},
           {'type':'text','text':'Read only the panel label. Return JSON with key panel.'}]}]
        complete=messages+[{'role':'assistant','content':'{"panel":"T0"}'}]
        prefix=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt')
        full=processor.apply_chat_template(complete,tokenize=True,add_generation_prompt=False,return_dict=True,return_tensors='pt')
        ids=full['input_ids'];pre=prefix['input_ids'].shape[1];length=ids.shape[1]
        result.update(actual_tokens=length,assistant_tokens=length-pre,padding_tokens=int((full['attention_mask']==0).sum()))
        assert torch.equal(ids[:,:pre],prefix['input_ids'])and 0<pre<length<=512,'IMAGE_SEQUENCE_OR_MASK_OUTSIDE_VALIDATED_BOUND'
        assert 'pixel_values'in full,'NO_ACTUAL_IMAGE_PIXELS_IN_MODEL_INPUT'
        runtime=r.Runtime(plan);runtime.load();runtime.use('base',train=True)
        language=[p for n,p in runtime.model.named_parameters()if p.requires_grad]
        assert language and all('lora_'in n and'language_model'in n for n,p in runtime.model.named_parameters()if p.requires_grad)
        r.write(directory/'attempt.json',{'reserved_before_forward_backward_and_optimizer':True,'maximum_updates':1})
        start=time.monotonic();stop=threading.Event()
        def limit():
            if not stop.wait(180):
                r.write(directory/'timeout.json',{'status':'OWNED_PROBE_TIMEOUT'});os._exit(79)
        threading.Thread(target=limit,daemon=True).start()
        batch={k:v.to('cuda')if k in ('input_ids','attention_mask')else v for k,v in full.items()}
        labels=batch['input_ids'].clone();labels[:,:pre]=-100;batch['labels']=labels
        before=sum(float(p.detach().float().square().sum().cpu())for p in language)
        optimizer=torch.optim.AdamW(language,lr=.00002);runtime.model.train();torch.cuda.reset_peak_memory_stats()
        loss=runtime.model(**batch,use_cache=False).loss;assert torch.isfinite(loss)
        loss.backward();assert all(p.grad is None or torch.isfinite(p.grad).all()for p in language)
        norm=torch.nn.utils.clip_grad_norm_(language,1.);assert torch.isfinite(norm);optimizer.step();optimizer.zero_grad(set_to_none=True)
        after=sum(float(p.detach().float().square().sum().cpu())for p in language)
        assert before!=after
        stop.set();result.update(status='FUNCTIONAL_IMAGE_CONDITIONED_LANGUAGE_LORA_MICROPROBE_ONLY',optimizer_updates=1,
          loss=float(loss),gradient_norm=float(norm),seconds=time.monotonic()-start,
          peak_cuda_allocated=torch.cuda.max_memory_allocated(),peak_cuda_reserved=torch.cuda.max_memory_reserved(),
          resources=r.prior.samples(),actual_adapter_update=True,visual_quality_improvement='NOT_EVALUATED')
    except Exception as error:
        result.update(error_type=type(error).__name__,reason=str(error)[:300],visual_training_feasibility='NOT_VALIDATED')
    finally:
        socket.socket.connect=original
        if runtime is not None:runtime.stop.set()
    result=r.save('multimodal_probe/result.json',result,'probe_result_id')
    print(json.dumps({k:v for k,v in result.items()if k!='reason'}))


if __name__=='__main__':run()
