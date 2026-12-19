#!/usr/bin/env bash
set -euo pipefail
: "${RATTLE_BIN:?Set RATTLE_BIN to the pinned Rattle executable}"
: "${RATTLE_SRC:?Set RATTLE_SRC to the upstream inner rattle/ folder}"
S="$RATTLE_SRC/library"
D=$(cd "$(dirname "$0")" && pwd)
exec "$RATTLE_BIN" build --unproved -O3 --threads 2 --crate-name closed_forms --output "${1:-"$D/closed_forms"}" --library-crates core,os,access,heap,global,alloc,std \
"core=$S/core/src/lib.rt" "os=$S/os/src/lib.rt,core" "access=$S/access/src/lib.rt,core,os" "heap=$S/heap/src/lib.rt,core,access,os" \
"global=$S/global/src/lib.rt,core" "alloc=$S/alloc/src/lib.rt,core,global" "std=$S/std/src/lib.rt,core,access,alloc,global,heap,os" "closed_forms=$D/native/closed_forms.rt,core,std"
