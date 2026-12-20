#!/usr/bin/env bash
set -euo pipefail
b=${RATTLE_BIN:?Set this to the pinned Rattle compiler}
s=${RATTLE_SRC:?Set this to the matching inner rattle source directory}
cd "$(dirname "$0")"
"$b" build --unproved --crate-name catalog_probe --threads 2 -O3 \
  --library-crates core,os,access,heap,global,alloc,std --output "$PWD/catalog_probe" \
  "core=$s/library/core/src/lib.rt" "os=$s/library/os/src/lib.rt,core" \
  "access=$s/library/access/src/lib.rt,core,os" "heap=$s/library/heap/src/lib.rt,core,access,os" \
  "global=$s/library/global/src/lib.rt,core,access,os" "alloc=$s/library/alloc/src/lib.rt,core,global" \
  "std=$s/library/std/src/lib.rt,core,access,alloc,global,heap,os" \
  "catalog_probe=$PWD/catalog_probe.rt,core,std"
