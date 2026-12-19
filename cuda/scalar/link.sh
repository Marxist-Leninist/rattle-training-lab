#!/bin/bash
set -euo pipefail
bin=$1 work=$2 out=$3
here=$(cd "$(dirname "$0")" && pwd)
cc -O3 -c "$here/head_loader.c" -o "$work/head_loader.o"
cc -Wl,-z,now -Wl,--build-id=none "$work/imports.o" "$work/head_loader.o" -ldl -o "$work/foreign-image"
objs=(); for c in core os access heap global alloc std train; do objs+=("$work/$c.rto");done
"$bin" link --unproved --crate-name train --foreign-stack 1048576 --output "$out" --image "$work/foreign-image" "${objs[@]}"
