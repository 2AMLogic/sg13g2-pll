#!/usr/bin/env bash
# Replay the three no-cp anchors on each of the original worker's two PDKs.
set -euo pipefail
cd -- "$(dirname -- "$0")"
for tree in cur old; do
    for tuple in dr008_fast dr008_slow dr007_slow; do
        tag=${tuple}_${tree}
        bash replay_variant.sh "$tag" "pdk/$tag/tb.sp" ac.dat
    done
done
