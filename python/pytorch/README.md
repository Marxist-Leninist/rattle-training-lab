# Rattle fused output head inside PyTorch eager autograd

This adapter exposes the same fixed-shape output head benchmarked in Rattle, not a new full model, CUDA backend for PyTorch, or language compiler. CPU C ABI code schedules checked-by-differential Rattle-source arithmetic that has been syntax-translated to C++; it is **not** the original Rattle CPU compiler binary inside libtorch. CUDA can use the existing translated scalar or 256-thread head libraries through their **host-pointer ABI**. No pointer to CUDA storage is given to that ABI. The ordinary Python API returns one scalar mean cross-entropy, with first-order autograd gradients for hidden values and weights.

## Install and use

Linux x86-64 tested with Python 3.12, GNU C++ 14.2 and PyTorch 2.7.1+cpu. To build the CPU reference shim, from this folder run:

```sh
./build_host.sh
python test_interop.py ./librattle_head_host.so
```

Use it where you would normally calculate an output-head loss:

```python
import torch
from rattle_head import HeadBackend, RattleHeadLoss

h = torch.randn(8, 4, dtype=torch.float64).mul(0.1).requires_grad_()
w = torch.nn.Parameter(torch.randn(4, 256, dtype=torch.float64) * 0.1)
y = torch.arange(8, dtype=torch.long)

with HeadBackend("./librattle_head_host.so") as backend:
    loss_fn = RattleHeadLoss(backend)
    (loss_fn(h, w, y) * 0.5).backward()
    print(w.grad.norm())
```

Accepts contiguous finite FP64 hidden/weight tensors with shapes (8,4) and (4,256), contiguous target (8,) torch.long or torch.uint8 in 0…255, one shared device, and no lazy conjugate/negative flags. A conservative logit bound `max_t Σ_i |H[t,i]| max_j |W[i,j]| ≤ 16` keeps inputs in the tested range for this implementation's polynomial/scaling-exp and logarithm. Outside it, use ordinary `torch.nn.functional.cross_entropy`. Inputs are rejected rather than silently made contiguous or recast. Only checked torch.long labels are explicitly converted to uint8 for the ABI. Native calls are serialized in the process, including library start/stop.

CUDA with CPU tensors requires explicitly using `kind="cuda"` and supplying the prebuilt, trusted existing CUDA shared library. To pass tensors already on visible CUDA device 0, also explicitly select `allow_cuda_staging=True`; it synchronizes and copies input tensors to CPU for the ABI and copies gradients back. Thus CPU PyTorch builds do not expose actual CUDA tensor integration, and this is not a fast, zero-copy GPU hook. No implicit CPU fallback. Optional test with installed CUDA-enabled PyTorch and known-good library: `python test_interop.py ./librattle_head_host.so --cuda-library /absolute/path/parallel.so`.

The adapter is not an implementation of a generic PyTorch op schema. No higher-order derivatives, autocast, torch.compile/export/TorchScript, vmap, distributed training, dynamic shape, arbitrary softmax kernel, ONNX, or CUDA Graph support is claimed. Do not load untrusted shared libraries. The kernel's supplied analytic adjoint uses softmax identities, not an exact symbolic derivative of the finite polynomial approximation; native/reference parity and PyTorch numerical gradcheck are separate reported tests. Returning the gradients saved during forward and applying `grad_output` implements a normal first-order autograd VJP for this head.

## Files
stages.rt is the actual Rattle arithmetic source; lower_head.py plus generate.py mechanically create translated_stages.inc. host_head.cpp is a no-CUDA local shim around the generated math. rattle_head.py is the user-facing PyTorch module. abi_test.py can compare a newly built shim to the original C ABI with 128 deterministic samples and all 135,424 output fields. Static/native source and local receipts are included. CUDA was previously verified at native C ABI level on RTX 2060 SUPER; the PyTorch CUDA staging path itself is not tested by the CPU-only receipt below.

## Verified receipt
PyTorch 2.7.1+cpu on Linux x86-64: loss exact against torch functional cross entropy for the fixture; maximum absolute scaled VJP differences 8.33e-17 (hidden) and 4.16e-17 (weight). Full finite-difference torch.autograd.gradcheck passed. Six genuine torch.optim.SGD updates moved loss 5.5619764 → 5.5167116. Eleven rejection/lifecycle tests passed. CUDA-tensor path not tested with this CPU-only Torch build. The stock-C versus Rattle-generated host C ABI experiment matched 135,424 values bit for bit before the framework test.
