#!/usr/bin/env bash
set -euo pipefail
dst=${RT_WORK:-/tmp/rt2}
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
name=rotating_bound_probe
mkdir -p "$dst/run/$name"
cp "$here/catalog_probe.rt" "$dst/run/$name/"
cd "$dst"
./isolated /rattle build --unproved --crate-name catalog_probe --threads 2 -O3 --library-crates core,os,access,heap,global,alloc,std --output "$name/catalog_probe" 'core=/src/library/core/src/lib.rt' 'os=/src/library/os/src/lib.rt,core' 'access=/src/library/access/src/lib.rt,core,os' 'heap=/src/library/heap/src/lib.rt,core,access,os' 'global=/src/library/global/src/lib.rt,core,access,os' 'alloc=/src/library/alloc/src/lib.rt,core,global' 'std=/src/library/std/src/lib.rt,core,access,alloc,global,heap,os' "catalog_probe=$name/catalog_probe.rt,core,std"
cp "$dst/run/$name/catalog_probe" "$here/"
