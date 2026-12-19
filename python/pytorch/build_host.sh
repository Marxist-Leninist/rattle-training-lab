#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-"$here/librattle_head_host.so"}
export LC_ALL=C
python3 "$here/generate.py"
"${CXX:-g++}" -O3 -std=c++17 -ffp-contract=off -fPIC -shared "$here/host_head.cpp" -o "$out"
