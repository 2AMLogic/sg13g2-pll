#!/usr/bin/env bash
# Replay the three DR-008 fast (-40 C) deck variants on the replacement PDK.
set -euo pipefail
cd -- "$(dirname -- "$0")"
for variant in A_orig B_mosff C_mosff_dottemp; do
    bash replay_variant.sh "$variant" "tb_$variant.sp" "ac_$variant.dat"
done
