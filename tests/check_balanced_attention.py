"""One tiny numerical/gradient control, not model inference or training."""
import inspect
import json
import torch
from torch.nn.attention import sdpa_kernel,SDPBackend
from prepare_balanced_multimodal import AREA,seal,fingerprint,digest
from run_balanced_multimodal import check,reserve,efficient_windows_sdpa


def run():
    plan,_=check()
    spec={'shape_q':[1,8,32,32],'shape_kv':[1,2,32,32],'seed':220,'atol':.02,'rtol':.02,
          'optimizer_updates':0,'foundation_generations':0}
    entry=reserve(plan,'shared','kernel_validation','SMALL_GQA',fingerprint(spec),'kernel_validation')
    torch.manual_seed(220)
    q=torch.randn(spec['shape_q'],device='cuda',dtype=torch.bfloat16,requires_grad=True)
    k=torch.randn(spec['shape_kv'],device='cuda',dtype=torch.bfloat16,requires_grad=True)
    v=torch.randn_like(k,requires_grad=True)
    with torch.no_grad(),sdpa_kernel([SDPBackend.MATH]):
        reference=torch.nn.functional.scaled_dot_product_attention(q,k,v,is_causal=True,enable_gqa=True)
    efficient_windows_sdpa()
    from transformers.integrations.sdpa_attention import sdpa_attention_forward
    class Module:
        num_key_value_groups=4
        is_causal=True
    with torch.profiler.profile(activities=[torch.profiler.ProfilerActivity.CPU]) as profile:
        result,_=sdpa_attention_forward(Module(),q,k,v,None,is_causal=True)
        result=result.transpose(1,2)
        torch.testing.assert_close(result,reference,atol=.02,rtol=.02)
        result.float().square().mean().backward()
    operations=sorted({r.key for r in profile.key_averages() if 'scaled_dot_product' in r.key})
    assert any('efficient_attention' in op for op in operations),'NOT_MEMORY_EFFICIENT_KERNEL'
    assert all(x.grad is not None and torch.isfinite(x.grad).all() and bool(x.grad.count_nonzero()) for x in (q,k,v))
    report=seal(AREA/'attention_equivalence.json',{
        **entry,'specification':spec,'status':'PASS','max_absolute_error':float((result-reference).abs().max()),
        'nonzero_input_gradients':3,'operations':operations,
        'peak_allocated':torch.cuda.max_memory_allocated(),'peak_reserved':torch.cuda.max_memory_reserved(),
        'transformers_sdpa_source_sha256':digest(inspect.getfile(sdpa_attention_forward)),
        'script_sha256':digest(__file__),'optimizer_updates':0,'model_generations':0},'equivalence_id')
    print(json.dumps({k:report[k] for k in ('status','max_absolute_error','nonzero_input_gradients','operations','equivalence_id')}))


if __name__=='__main__':run()
