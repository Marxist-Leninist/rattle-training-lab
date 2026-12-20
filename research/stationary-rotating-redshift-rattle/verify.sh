#!/usr/bin/env bash
set -euo pipefail
dst=${RT_WORK:-/tmp/rt2}
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
name=rotating_bound_probe
mkdir -p "$dst/run/$name/proofs"
cp "$here/time_math.rt" "$dst/run/$name/"
cp "$here/proofs/Lib.antt" "$dst/run/$name/proofs/"
cd "$dst"
mapfile -t a < run/logic.args
./isolated /rattle theorem --crate-name time_math --threads 2 --output "$name/time_math.theorem" --checked-logic checked --logic-hashes logic.hashes "${a[@]}" --antt "Lib.antt=$name/proofs/Lib.antt" "$name/time_math.rt"
cp "$dst/run/$name/time_math.theorem" "$here/"
