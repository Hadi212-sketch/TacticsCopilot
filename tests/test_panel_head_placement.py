"""Small independent hook/byte checks; CUDA equivalence is a separate probe."""
from hashlib import sha256
import struct
from types import SimpleNamespace
from contextlib import nullcontext

import numpy as np
import pytest

from run_panel_reasoning_repair import place_fp32_head_on_cuda


class Tensor:
    def __init__(self):
        self.values = np.array([[1., 2.], [3., 4.]], dtype=np.float32)
        self.device = SimpleNamespace(type='cpu')
        self.dtype = 'FP32'
        self.requires_grad = False

    def detach(self): return self
    def cpu(self): return self
    def contiguous(self): return self
    def numpy(self): return self.values
    def numel(self): return 4
    def element_size(self): return 4


class Head:
    def __init__(self):
        self.weight = Tensor()
        def cpu_head_input(*args): pass
        self._forward_pre_hooks = {10: cpu_head_input}
        self.moved = False

    def to(self, *, device, dtype):
        assert device == 'cuda' and dtype == 'FP32'
        self.weight.device = SimpleNamespace(type='cuda')
        self.moved = True
        return self

    def register_forward_pre_hook(self, hook):
        self._forward_pre_hooks[20] = hook

    def forward(self, value): return value


def setup():
    head, embedding = Head(), Tensor()
    model = SimpleNamespace(get_output_embeddings=lambda: head,
                            get_input_embeddings=lambda: SimpleNamespace(weight=embedding))
    precision = {'value': 'highest'}
    torch = SimpleNamespace(float32='FP32',
        autocast=lambda device, enabled: nullcontext(),
        set_float32_matmul_precision=lambda value: precision.update(value=value),
        get_float32_matmul_precision=lambda: precision['value'])
    return head, embedding, model, torch


def test_transfer_preserves_known_bytes_dtype_and_the_cpu_embedding():
    head, embedding, model, torch = setup()
    result = place_fp32_head_on_cuda(model, torch)
    assert result['weight_sha256'] == sha256(struct.pack('<ffff', 1., 2., 3., 4.)).hexdigest()
    assert result['parameters'] == 4 and result['bytes'] == 16
    assert result['dtype'] == 'float32' and result['unchanged_weight_bytes']
    assert embedding.device.type == 'cpu' and not embedding.requires_grad
    assert list(head._forward_pre_hooks) == [20]
    assert head._forward_pre_hooks[20].__name__ == 'cuda_head_input'
    assert result['head_autocast'] == 'DISABLED_LOCALLY'
    assert head.forward('independent-input') == 'independent-input'


@pytest.mark.parametrize('problem', ['tied', 'trainable', 'not_cpu', 'not_fp32', 'unknown_hook'])
def test_unexpected_heads_are_refused_before_moving_any_weight(problem):
    head, embedding, model, torch = setup()
    if problem == 'tied': model.get_input_embeddings = lambda: SimpleNamespace(weight=head.weight)
    if problem == 'trainable': head.weight.requires_grad = True
    if problem == 'not_cpu': head.weight.device.type = 'cuda'
    if problem == 'not_fp32': head.weight.dtype = 'BF16'
    if problem == 'unknown_hook': head._forward_pre_hooks[11] = lambda *args: None
    with pytest.raises(RuntimeError, match='UNEXPECTED_OUTPUT_HEAD_OR_HOOK'):
        place_fp32_head_on_cuda(model, torch)
    assert not head.moved and embedding.device.type == 'cpu'


def test_transfer_that_alters_values_is_never_accepted():
    head, _, model, torch = setup()
    move = head.to
    def corrupt(**kwargs):
        move(**kwargs)
        head.weight.values[0, 0] = 9.
    head.to = corrupt
    with pytest.raises(RuntimeError, match='TRANSFER_CHANGED_WEIGHTS'):
        place_fp32_head_on_cuda(model, torch)


def test_precision_requirement_cannot_silently_fall_back_to_lower_precision():
    head, _, model, torch = setup()
    torch.get_float32_matmul_precision = lambda: 'medium'
    with pytest.raises(RuntimeError, match='IEEE_FP32_HEAD_REQUIRED'):
        place_fp32_head_on_cuda(model, torch)
    assert not head.moved and list(head._forward_pre_hooks) == [10]


def test_known_tied_embedding_keeps_its_alias_when_transfer_replaces_the_parameter():
    head, _, model, torch = setup()
    original_weight = head.weight
    embedding = Head()
    embedding.weight = original_weight
    def cpu_indices(*args): pass
    def gpu_embeddings(*args): pass
    embedding._forward_pre_hooks = {5: cpu_indices}
    embedding._forward_hooks = {6: gpu_embeddings}
    model.get_input_embeddings = lambda: embedding
    def replace(**kwargs):
        head.weight = Tensor()
        head.weight.device.type = 'cuda'
    head.to = replace
    result = place_fp32_head_on_cuda(model, torch)
    assert head.weight is embedding.weight and head.weight is not original_weight
    assert result['shared_embedding_head'] and result['original_tie_preserved']
    assert not result['cpu_embedding_preserved']
    assert next(iter(embedding._forward_pre_hooks.values())).__name__ == 'cuda_indices'
    assert list(embedding._forward_hooks.values()) == [gpu_embeddings]


def test_unknown_tied_embedding_post_hook_is_not_silently_removed():
    head, _, model, torch = setup()
    embedding = Head()
    embedding.weight = head.weight
    def cpu_indices(*args): pass
    embedding._forward_pre_hooks = {5: cpu_indices}
    embedding._forward_hooks = {6: lambda *args: None}
    model.get_input_embeddings = lambda: embedding
    with pytest.raises(RuntimeError, match='UNEXPECTED_OUTPUT_HEAD_OR_HOOK'):
        place_fp32_head_on_cuda(model, torch)
    assert not head.moved
