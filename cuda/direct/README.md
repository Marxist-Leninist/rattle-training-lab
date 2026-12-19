# Direct Rattle to NVIDIA GPU machine code for training affine operations

Three typed Rattle kernels implement the existing tiny WikiText trainer's FP64 output affine and both adjoints: logits XW, dX, and dW. The restricted lowering parses the Rattle source, maps its outer loop to disjoint GPU threads, lowers its inner math to PTX and rejects unsupported syntax, ambiguous/shadowed state, non-unique output coverage, potential out-of-bounds fixed arrays and integer index overflow. It is deliberately not a general Rattle compiler or formal proof. The public upstream Rattle compiler independently accepted the input source; the experimental lowerer emits PTX directly and does not emit CUDA C/C++. NVIDIA ptxas assembled PTX into an SM75 cubin. cuobjdump disassembled actual GPU machine instructions (e.g. DMUL and DADD; see gpu-live.log). The C CUDA Driver API loads the cubin, never dispatches CUDA C++ kernels and has no CPU fallback. Python is a build/check tool only; no Python runs during training.

The original Rattle driver owns the transformer trunk, backprop through that trunk, SGD, window sampling and checkpoints. The C shim runs stabilized softmax/cross-entropy on the host to compute dLogits; three GPU kernels run the head projection and both affine gradients. It explicitly transfers residual/weight inputs, logits and gradients across the device boundary. Neither the entire head nor the entire trainer lives on GPU.

## Actual GPU run

Existing RTX 2060 SUPER, driver 580.95.05, no active compute process before the pilot, no new rental. Identical WikiText prefixes, 128 optimizer steps and 1,024 target bytes per run; same CPU executable and FP64 operation order. For three interleaved timings, pure Rattle CPU was **16.576 ms median**; direct-cubin hybrid was **27.312 ms median**, or **1.65× slower**. Times include host/device transfers and synchronization but not one-time CUDA setup (382.4 ms). This was the fastest GPU variant tested in this tiny pilot, but its CPU/GPU math placement differs from the translated fused-GPU variant, so differences do not isolate compiler overhead.

All 2,232 checked model gradients matched the native Rattle reference on the verified starting example, and all trained weights had zero reported difference. Final checkpoint SHA256 matched the previous variants exactly: `0ef3ab4012fe6792ef1587d508ea06adb48fd2ac67fb7ea92dd4f441dc047e6d`. Resume was bit-exact. Held-out NLL 3.364229423 nats, 218/1,024 hits. This result supports compatibility on a specific model and GPU, not a model-quality or general speed claim.

## Reproduce

Use a fresh directory and an x86-64 Linux system with NVIDIA CUDA Driver ABI and ptxas for SM75. Compose with the Rattle FFI trainer source in the sibling [CUDA scalar/ABI example](../scalar/README.md), built using the same pinned Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`.

```sh
python3 lower.py head_affine.rt affine.ptx
python3 test_lower.py
ptxas -v -arch=sm_75 affine.ptx -o affine.sm75.cubin
cuobjdump --dump-sass affine.sm75.cubin
cc -O3 -fPIC -shared -ffp-contract=off -Wall -Wextra -Werror head_driver.c -ldl -o head_driver.so
CUDA_VISIBLE_DEVICES=0 RATTLE_HEAD_CUBIN="$PWD/affine.sm75.cubin" RATTLE_HEAD_LIB="$PWD/head_driver.so" /path/to/rattle-ffi-train TRAIN.bin VALID.bin 128 replay.ckpt
```

The training and validation data were 8,192-byte and 4,096-byte ordered public WikiText-2 raw UTF-8 split prefixes (hashes in the receipt). No checkpoint or dataset is included. Inputs designated immutable by the GPU ABI must not alias outputs; the shim guarantees this by allocating all device ranges separately. The launcher's grids are derived from the fixed array lengths and return an error if device/driver/cubin setup fails.
