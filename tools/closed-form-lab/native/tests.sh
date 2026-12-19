#!/usr/bin/env bash
set -euo pipefail
bin=$1
good(){
 echo "--- $*"
 "$bin" "$@"
}
bad(){
 echo "--- expected rejection: $*"
 if "$bin" "$@";then echo unexpected success;return 1;fi
}
good fit fixtures/square.train.tsv fixtures/square.holdout.tsv 5
good fit fixtures/gap13.train.tsv fixtures/gap13.holdout.tsv 4
good fit fixtures/stride2.train.tsv fixtures/stride2.holdout.tsv 4
bad fit fixtures/square.train.tsv fixtures/perturbed.holdout.tsv 5
bad fit fixtures/square.train.tsv fixtures/bad-overlap.tsv 5
bad fit fixtures/stride2.train.tsv fixtures/bad-grid.tsv 5
bad fit fixtures/bad-training-grid.tsv fixtures/one-point-disjoint.tsv 5
bad fit fixtures/overflow.train.tsv fixtures/one-point-disjoint.tsv 5
good affine 1 15 4 10000
good affine 2 3 2 110
good affine -3 -4 20 50
good affine 0 7 4 10
bad affine 2 0 1 128
