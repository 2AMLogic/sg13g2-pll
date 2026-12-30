#!/usr/bin/env bash
# Stage only inputs. Each wrdata path is relative to a new, empty directory.
set -euo pipefail
ab=$(cd -- "$(dirname -- "$0")" && pwd)
tag=$1
deck=$ab/$2
trace=$3
inputs=$(dirname -- "$deck")
run_dir=$(mktemp -d "${TMPDIR:-/tmp}/issue330-$tag.XXXXXXXX")
echo "$tag replay directory: $run_dir" >&2
cp -- "$deck" "$inputs/.spiceinit" "$inputs/loop_filter_snap_resized.spice" "$run_dir/"
cd -- "$run_dir"
ngspice -b "${deck##*/}" >ngspice.log 2>&1 || {
    status=$?
    cat ngspice.log >&2
    exit "$status"
}
python3 -I "$ab/pm.py" "$PWD/$trace"
