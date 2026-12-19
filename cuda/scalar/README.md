# Rattle-controlled byte Transformer training: CPU vs CUDA output head

Same existing 2,232-weight, width-4, context-8, byte-vocabulary-256 model and SGD recipe. The trainer remains independent of Python and machine-learning frameworks. It is compiled from Rattle, owns fixed-order data sampling, the trunk forward and backprop, optimizer, validation, and checkpoint/restart. A small C ABI optionally carries just the output projection, stabilized cross-entropy and its gradients. Translated and hand-written CUDA paths use the same wrapper, precision (FP64), one block/one thread mapping, arithmetic order, and explicit `--fmad=false`. This is intentionally a correctness pilot: no GPU trunk, Tensor Core path, GPU optimizer, host batching, or persistent device parameters. Calling each example transfers a packed input to the GPU and its gradients back to the host and synchronizes inside the call. The timed section includes those transfers plus all model and optimizer work. One-time backend load and setup are logged separately. Validation and startup checks are outside the three training timing trials.

- Mode 0 is the pure Rattle fused CPU path, not the slower taped head.
- Mode 1 is the selected C ABI backend: host-C control, handwritten CUDA, or syntactically lowered Rattle-source CUDA.
- `head_rattle.rt` passed the pinned Rattle compiler bodies step separately. The existing limited syntax-directed translator was narrowed to this ABI. Its Python implementation is a build-time tool only; there is no Python runtime wrapper. The generated CUDA is included and rebuildable. The published upstream compiler is not represented as having a built-in CUDA backend.
- Final parameters and checkpoint resume are checked; no theorem covers the FFI or CUDA translation.

## Build

Set `RATTLE_BIN` to the compiler at revision `3237c1496bb7566637d2bacf51c67d8c984d4e56` and `RATTLE_SRC` to that revision's inner `rattle/` directory. Run with x86-64 Linux, its system C compiler and libc; GPU variants need NVIDIA CUDA compiler and driver. Use a fresh build directory when any source changes.

```sh
work=$(mktemp -d)
./compile_ir.sh "$RATTLE_BIN" "$RATTLE_SRC" "$PWD/train.rt" "$work"
./link.sh "$RATTLE_BIN" "$work" "$work/train"
cc -O3 -ffp-contract=off -fPIC -shared head_cpu.c -o "$work/host.so"
nvcc -O3 -arch=sm_75 --fmad=false -Xcompiler=-fPIC -shared head_cuda.cu -o "$work/hand.so"
nvcc -O3 -arch=sm_75 --fmad=false -Xcompiler=-fPIC -DRATTLE_TRANSLATED_HEAD -shared head_cuda.cu -o "$work/translated.so"
RATTLE_HEAD_LIB="$work/translated.so" "$work/train" TRAIN.bin VALID.bin 128 "$work/replay.ckpt"
```

The generated header can be refreshed with `python3 lower_head.py head_rattle.rt translated.inc`. No checkpoint, data, private credentials, or machine-specific path is bundled. The inputs are the 8,192-byte training and 4,096-byte validation prefixes of Salesforce WikiText-2 raw v1 (ordered text fields concatenated as UTF-8). Their SHA256 hashes are in the receipt. The benchmark is too small for model quality conclusions.

## Measured on the existing RTX 2060 SUPER instance

CUDA 12.8.93, driver 580.95.05, no active compute process immediately before launch. Each trial trains all model parameters for 128 steps (1,024 target bytes). Medians of three interleaved CPU-vs-backend trials per process:

| Measured path | Whole-trainer median | Targets/s |
|---|---:|---:|
| Pure Rattle CPU, fused output head | 16.585 ms | 61,742 |
| Rattle + host C ABI head | 20.534 ms | 49,867 |
| Rattle + handwritten CUDA head | 1,378.488 ms | 743 |
| Rattle + Rattle-source-translated CUDA head | 1,387.171 ms | 738 |

The table's native Rattle baseline is from the same process as handwritten CUDA. The translated GPU run's paired CPU median was 16.464 ms; the host-C run's paired CPU median was 17.473 ms. Keep CPU on this model. Both GPU paths are dominated by tiny per-step device work and transfer/synchronization overhead, not a test of Rattle's general GPU potential. The roughly 0.6% difference between matched GPU paths is not an established speed difference. Only the output head was on-device.

The four paths agreed exactly on the reference gradient test, trained weight bits, and per-backend save/restart. All three C ABI runs wrote identical checkpoint SHA256 `0ef3ab4012fe6792ef1587d508ea06adb48fd2ac67fb7ea92dd4f441dc047e6d`; each independently compared the FFI result against the pure native Rattle baseline with zero final parameter difference. Validation NLL was 3.364229423 nats with 218/1,024 top-1 hits, still worse in NLL than this experiment's smoothed byte-unigram baseline (3.191268702). This is implementation parity, not a claim to surpass the language baseline.
