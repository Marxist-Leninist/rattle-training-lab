"""PyTorch eager autograd adapter for the fixed Rattle-derived output-head ABI."""
from __future__ import annotations

import ctypes as c
from pathlib import Path
import threading

import torch
from torch.autograd.function import once_differentiable

_STATE_LOCK = threading.RLock()
_LIVE: dict[Path, tuple[c.CDLL, str, int]] = {}


class HeadBackend:
    """dlopen trusted host-pointer ABI. Device staging is explicit and never implicit."""
    def __init__(self, library: str, *, kind: str = "cpu", allow_cuda_staging: bool = False):
        if kind not in ("cpu", "cuda"):
            raise ValueError("kind must be 'cpu' or 'cuda'")
        if allow_cuda_staging and kind != "cuda":
            raise ValueError("allow_cuda_staging requires a CUDA backend")
        self.path = Path(library).resolve(strict=True)
        self.kind = kind
        self.allow_cuda_staging = allow_cuda_staging
        self._closed = True
        with _STATE_LOCK:
            if self.path in _LIVE:
                lib, live_kind, refs = _LIVE[self.path]
                if live_kind != kind:
                    raise ValueError("cannot reopen the same library with a different backend kind")
            else:
                lib = c.CDLL(str(self.path))
                for entry in (lib.rattle_head_start, lib.rattle_head_stop):
                    entry.argtypes = []
                    entry.restype = c.c_int
                lib.rattle_head_step.argtypes = [
                    c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p,
                    c.POINTER(c.c_double), c.POINTER(c.c_uint64)
                ]
                lib.rattle_head_step.restype = c.c_int
                self._check_rc(lib.rattle_head_start(), "start")
                refs = 0
            _LIVE[self.path] = (lib, kind, refs + 1)
            self._lib = lib
            self._closed = False

    @staticmethod
    def _check_rc(rc: int, stage: str) -> None:
        if rc:
            raise RuntimeError(f"Rattle head {stage} failed with native code {rc}")

    def close(self) -> None:
        with _STATE_LOCK:
            if self._closed:
                return
            lib, kind, refs = _LIVE[self.path]
            self._closed = True
            if refs == 1:
                del _LIVE[self.path]
                self._check_rc(lib.rattle_head_stop(), "stop")
            else:
                _LIVE[self.path] = (lib, kind, refs - 1)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _validate(self, hidden: torch.Tensor, weight: torch.Tensor, target: torch.Tensor) -> None:
        for name, z, shape in (("hidden", hidden, (8,4)), ("weight", weight, (4,256)), ("target", target, (8,))):
            if not isinstance(z, torch.Tensor) or z.layout != torch.strided:
                raise TypeError(f"{name} must be a dense strided tensor")
            if tuple(z.shape) != shape:
                raise ValueError(f"{name} must have shape {shape}; got {tuple(z.shape)}")
            if (not z.is_contiguous()) or z.is_conj() or z.is_neg():
                raise ValueError(f"{name} must be contiguous and have no lazy conjugate/negative bit")
        if hidden.dtype != torch.float64 or weight.dtype != torch.float64:
            raise TypeError("hidden and weight must be torch.float64; automatic casting is unsupported")
        if target.dtype not in (torch.long, torch.uint8):
            raise TypeError("target must be torch.long or torch.uint8")
        device = hidden.device
        if weight.device != device or target.device != device:
            raise ValueError("all inputs must be on the same device")
        if device.type == "cuda":
            if self.kind != "cuda" or not self.allow_cuda_staging:
                raise ValueError("CUDA tensors require kind='cuda', allow_cuda_staging=True; no implicit move")
            if device.index != 0:
                raise ValueError("v1 CUDA staging requires visible cuda:0")
        elif device.type != "cpu":
            raise ValueError(f"unsupported input device: {device}")

    def evaluate(self, hidden: torch.Tensor, weight: torch.Tensor, target: torch.Tensor):
        """Return (mean CE, integer hit count, d_hidden, d_weight); internal gradient buffers are detached."""
        self._validate(hidden, weight, target)
        device = hidden.device
        if device.type == "cuda":
            hidden, weight, target = (z.detach().to("cpu") for z in (hidden, weight, target))
        else:
            hidden, weight, target = (z.detach() for z in (hidden, weight, target))
        if target.dtype == torch.long:
            lo, hi = int(target.min()), int(target.max())
            if lo < 0 or hi >= 256:
                raise ValueError("target labels must be in [0, 255]")
            target = target.to(dtype=torch.uint8)
        if not bool(torch.isfinite(hidden).all()) or not bool(torch.isfinite(weight).all()):
            raise ValueError("non-finite hidden or weight values are unsupported")
        # Bound abs(logit) by Σ_i abs(h_i) * max_j abs(w_ij).
        # The research head uses a polynomial/scaling approximation to exp/log; a
        # finite-input check alone would permit product overflow or a native hang.
        logit_bound = (hidden.abs() * weight.abs().amax(dim=1)).sum(dim=1).max()
        if not float(logit_bound) <= 16.0:
            raise ValueError("conservative logit bound exceeds 16; use torch.nn.functional.cross_entropy")
        dh, dw = torch.empty_like(hidden), torch.empty_like(weight)
        mean_ce, hits = c.c_double(), c.c_uint64()
        with _STATE_LOCK:
            if self._closed:
                raise RuntimeError("Rattle head backend is closed")
            assert (hidden.device.type == weight.device.type == target.device.type == dh.device.type == dw.device.type == "cpu")
            rc = self._lib.rattle_head_step(
                hidden.data_ptr(), weight.data_ptr(), target.data_ptr(), dh.data_ptr(), dw.data_ptr(),
                c.byref(mean_ce), c.byref(hits)
            )
            self._check_rc(rc, "step")
        scalar = torch.tensor(mean_ce.value, dtype=torch.float64, device=device)
        if device.type != "cpu":
            dh, dw = dh.to(device), dw.to(device)
        return scalar, int(hits.value), dh, dw


class _RattleHead(torch.autograd.Function):
    @staticmethod
    def forward(ctx, hidden, weight, target, backend):
        loss, _, dh, dw = backend.evaluate(hidden, weight, target)
        ctx.save_for_backward(dh, dw)
        return loss

    @staticmethod
    @once_differentiable
    def backward(ctx, grad_output):
        dh, dw = ctx.saved_tensors
        return (dh * grad_output if ctx.needs_input_grad[0] else None,
                dw * grad_output if ctx.needs_input_grad[1] else None, None, None)


class RattleHeadLoss(torch.nn.Module):
    """One fixed-shape fused output head, supports first-order eager autograd."""
    def __init__(self, backend: HeadBackend):
        super().__init__()
        if not isinstance(backend, HeadBackend):
            raise TypeError("backend must be a HeadBackend")
        self.backend = backend

    def forward(self, hidden, weight, target):
        return _RattleHead.apply(hidden, weight, target, self.backend)
