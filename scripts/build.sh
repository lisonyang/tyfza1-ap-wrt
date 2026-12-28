#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
umask 022
project=$(cd "$(dirname "$0")/.." && pwd)
export WORK=$(realpath -m "${WORK:-$project/.build}")
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1798428502
jobs=${JOBS:-4}
mkdir -p "$WORK/logs"
"$project/scripts/prepare.sh" 2>&1 | tee "$WORK/logs/prepare.log"
cd "$WORK/ow"
for stage in download tools/install toolchain/install world; do
    date -u
    make -j"$jobs" "$stage" 2>&1 | tee "$WORK/logs/${stage%/*}.log"
done
python3 "$project/scripts/verify.py" "$project/out"
