#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
work=${WORK:-"$project/.build"}
inputs=${INPUTS:-"$work/inputs"}
mkdir -p "$work" "$inputs"
work=$(realpath "$work")
inputs=$(realpath "$inputs")
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1798428502
cd "$work"
if [[ -e ow || -e feed-src ]]; then
    echo 'Use a clean WORK directory. Refusing to overwrite your sources.' >&2
    exit 1
fi
while read -r name repo rev sha; do
    [[ -z $name || $name == \#* ]] && continue
    [[ $rev =~ ^[0-9a-f]{40}$ && $sha =~ ^[0-9a-f]{64}$ ]]
    file="$inputs/$name.tar.gz"
    if [[ ! -s $file ]]; then
        curl --proto '=https' -fsSL --retry 4 "https://codeload.github.com/$repo/tar.gz/$rev" -o "$file.part"
        mv "$file.part" "$file"
    fi
    printf '%s  %s\n' "$sha" "$file" | sha256sum -c -
    case "$name" in
        port) dest=ow ;;
        pkgs) dest=feed-src/packages ;;
        luci) dest=feed-src/luci ;;
        wfo) dest=ow/package/rtl9617c-wfo ;;
        pe) dest=ow/package/rtl9617c-pe-offload ;;
        lucipe) dest=ow/package/luci-app-rtl9617c-pe ;;
        *) exit 1 ;;
    esac
    mkdir -p "$dest"
    tar xzf "$file" --no-same-owner --strip-components=1 -C "$dest"
done < "$project/sources.lock"
cd ow
python3 "$project/scripts/board.py"
cp -R "$project/files" .
printf 'src-link packages %s\nsrc-link luci %s\n' "$work/feed-src/packages" "$work/feed-src/luci" > feeds.conf
./scripts/feeds update -a
./scripts/feeds install -a
cp "$project/config/tyfza1-ap.config" .config
make defconfig
