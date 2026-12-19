# Rattle Training Lab

A standalone Transformer trainer in [Rattle](https://github.com/anthropics/rattle), plus reproducible CPU and CUDA experiments. This tiny model is a test bed for compiler and kernel work, not a production model or a language-model quality benchmark.

## What worked

- **Native Rattle on CPU:** Fusing the output head and its gradients reduced median training time from **6.45 s to 2.24 s (2.88×)** on the same WikiText-2 bytes, batch schedule, and CPU core. Held-out loss stayed at **3.934 bits/byte** (1,024 scored sites). An extracted AnTT arithmetic proof and runtime instrumentation show that each update avoids **22,561** output-head tape entries; that proof does not predict elapsed time or certify the entire trainer.
- **RTX 2060 SUPER:** The full trainer with a parallel Rattle-to-CUDA output head and pinned buffers took **42.15 ms** vs **16.55 ms** for the paired fused CPU path (128 updates). This was **33× faster than the scalar GPU translation**, but still **2.55× slower than CPU**. The checkpoint matched byte for byte. The trunk and optimizer ran on CPU; this was not all-GPU training.
- **Direct GPU machine code:** Rattle → PTX → SM75 cubin ran on the same RTX without CUDA C++ or nvcc. Forward affine and both gradients ran on the GPU; softmax/cross-entropy ran in the host shim. **27.31 ms vs 16.58 ms** paired native CPU; exact checkpoint parity. This was the fastest measured GPU route, but different operation placement prevents attributing the difference to code generation alone. [Source, build, and receipts](cuda/direct/).
- **Language benchmarks:** Open [the offline HTML](benchmarks/speed-benchmarks.html) for reproducible workload-specific C/C++/Rust/Rattle/D/Python/assembly measurements and a local browser scan. The D follow-up uses a different machine and stays separate.

## Two ways to use it

- **Rattle-first (our default):** Own the model, backward pass, optimiser and checkpoints in Rattle. Python, if used, only streams data; the CPU trainer and GPU backend launchers do not depend on PyTorch.
- **Python-first:** Keep your eager PyTorch model, optimiser, and surrounding training code. Use the [Rattle head adapter](python/pytorch/) for one output-head loss with first-order autograd. Verified in PyTorch 2.7.1 CPU against native cross-entropy, scaled gradients, numerical gradcheck, and six optimiser steps. The host shim runs Rattle-source arithmetic lowered to C++; it is not the native Rattle compiler. The optional CUDA staging route is explicit and has not been verified with CUDA PyTorch tensors. No zero-copy or general backend claim.

## Reproduce the CPU run

Needs x86-64 Linux and a built Rattle compiler from upstream revision
[`3237c1496`](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
The executable is an ordinary build, not the output of a whole-program theorem.
The exact data source is [Salesforce WikiText-2 raw v1](https://huggingface.co/datasets/Salesforce/wikitext/tree/main/wikitext-2-raw-v1); split receipts in `native/` identify the frozen prefixes. Python fetches UTF-8 bytes, nothing else in the trainer requires Python.

```bash
export RATTLE_BIN=/absolute/path/to/rattle
export RATTLE_SRC=/absolute/path/to/checked-out/rattle/rattle
cd native
bash build.sh
python3 hf_relay.py train --bytes 131072 --output train.bin
python3 hf_relay.py validation --bytes 16384 --output validation.bin
sha256sum train.bin validation.bin  # compare with train.json and validation.json
./train train.bin validation.bin 16384 benchmark.ckpt
./train fit train.bin validation.bin 16384 fit.ckpt
./train fit train.bin validation.bin 2048 fit-continued.ckpt fit.ckpt
```

Use an empty working directory or fresh checkpoint filenames. The trainer reads a bounded corpus to EOF before starting and refuses truncated stdin with `RATTLE_EXPECT_TRAIN_BYTES` set. It is not online incremental SGD. It supports byte-identical resume from the same source corpus. Read [the scalar CUDA build guide](cuda/scalar/README.md) and [parallel measurements](cuda/parallel/README.md) for the GPU paths and ABI limits.

## Next tests

1. Increase batch size under the same CPU/CUDA optimizer and reduction order. Report transfer-inclusive time to equivalent validation loss.
2. Extend the verified eager PyTorch CPU adapter to a tested device-pointer ABI. Do not label host-staged tensors as zero-copy.
3. Extend the existing restricted direct PTX path beyond affine kernels and measure a larger GPU-resident training step.

This repo does not include training corpus files, checkpoints, credentials, binaries, or operating infrastructure. New claims need source, a fixed fixture, correctness checks, and comparable end-to-end timings.

## Independent reproduction

[Rodaro–Venturi Černý preprint, Example 6.5](research/cerny-paper-reproduction/): native Rattle code and exact finite receipts, not a proof of the conjecture.
