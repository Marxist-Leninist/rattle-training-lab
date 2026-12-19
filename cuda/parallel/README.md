# Parallel native Rattle source → GPU output-head training math

Scope: the FP64 8-token × 4-wide → 256-byte vocabulary output head of the native Rattle WikiText trainer, including stable cross-entropy, top-1, and both reverse-mode gradient arrays. The unchanged native Rattle transformer, optimizer, and checkpoint code stay on CPU; this is not a whole-network GPU compiler or a quality improvement.

stages.rt is genuine Rattle source run directly by parity.rt alongside the original unsplit Rattle reference. generate.py uses the existing syntax-directed lowering, dropping only the earlier one-function ABI constraint. This emits the CUDA device arithmetic; head_cuda.cu is handwritten transport and the one-block thread schedule, including stage barriers. Same target/reduction/vector element order preserves rounding. No GPU timing claim from compiling generated math as host C++; separate actual device and real trainer receipts are provided. Rattle native and generated C++ host routes both passed 135,424 result cells on 128 fixtures.

Actual device: RTX 2060 SUPER, CUDA 12.8 nvcc, SM75, FP64, fused multiply-add disabled (-O3 -arch=sm_75 --fmad=false). One already-running permitted machine, no new rental, no service/deployment. Same native Rattle trainer and existing 8,192 training / 4,096 validation-byte fixture as scalar variants; 128 steps, 1,024 training bytes, 1,024 scored validation bytes. Timings are median of three paired post-initialization training runs; backend startup separately logged.

| Route | Median ms |
|---|---:|
| Fused Rattle CPU (paired parallel session) | 16.272 |
| Parallel translated Rattle CUDA head + CPU body | 43.883 |
| External C host head + CPU body | 20.534 |
| Handwritten scalar CUDA head + CPU body | 1378.488 |
| Translated scalar Rattle CUDA head + CPU body | 1387.171 |

All four complete backend checkpoint images had SHA-256 0ef3ab4012fe6792ef1587d508ea06adb48fd2ac67fb7ea92dd4f441dc047e6d and resumed bit-exact. Training CE 4.259324749, validation CE 3.364229423 and 218/1024 correct; the validation unigram CE 3.191268702 was better. Parallel is 31.6× faster than the earlier scalar GPU implementation, but remains 2.70× slower than fused CPU. Isolated CUDA differential through the public ABI against independent C verified every FP64 output (128 cases, 135,424 values); synchronous per-call operator median 262.5 µs including Python ctypes/timing and transfers. Those isolated ABI timings are not whole-trainer timings.

## Mapped-buffer transport follow-up
head_cuda_mapped.cu replaces explicit copies with pinned mapped buffers and one cooperatively staged shared input. Exact Rattle-generated arithmetic remains unchanged. Device call median drops from 262.502 to 192.529 µs (−26.7%) including wrapper overhead. Full trainer median 43.883→42.150 ms (−3.95% measured in separate sequential runs); paired fused CPU in the mapped run was 16.551 ms. Full checkpoint hash, both gradients, full output-hash fixture and resume remained byte-identical. This still loses to CPU at this small shape. The trainer updates weights per window, making reusing one unchanging device copy across updates invalid. A larger matched batch/both backends or moving body and optimizer to GPU is a new experiment, not inferred from these numbers.
