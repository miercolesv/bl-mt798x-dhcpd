#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Check that a FIP fits its partition and holds U-Boot for the expected board.
#
# Usage: tools/cudy/check_fip.sh <board> <file.fip>
# Needs fiptool, which building the repository leaves in atf-20250711/tools/fiptool.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd -P)
board=${1:?board} fip=${2:?FIP file}
mtdparts="1024k(bl2),512k(u-boot-env),2048k(Factory),256k(bdinfo),2048k(fip),-(ubi)"
fiptool=${FIPTOOL:-$root/atf-20250711/tools/fiptool/fiptool}

case "$board" in
	cudy_wr3000h-v1) texts=("Cudy WR3000H v1" "$mtdparts" "failsafe.lan") ;;
	cudy_m3000-v1)   texts=("Cudy M3000 v1/v2" "$mtdparts" "failsafe.lan") ;;
	cudy_m3000-v2-yt8821) texts=("Cudy M3000 v2 with Motorcomm YT8821" "$mtdparts" "failsafe.lan" "wan-phy-reset") ;;
	cudy_tr3000-v1-ubootmod) texts=("Cudy TR3000 v1" "U-Boot 2025.07" "$mtdparts" "failsafe.lan") ;;
	cudy_tr3000-v1)  texts=("Cudy TR3000 v1" "U-Boot 2026.10" "btnchk_key=reset" "bdinfo") ;;
	*) echo "unknown board: $board" >&2; exit 1 ;;
esac

size=$(stat -c%s "$fip")
[ "$size" -le $((0x200000)) ] || { echo "$fip: $size bytes, larger than the FIP partition" >&2; exit 1; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$fiptool" unpack --out "$tmp" "$fip"
for part in soc-fw nt-fw; do
	[ -s "$tmp/$part.bin" ] || { echo "$fip: $part is missing" >&2; exit 1; }
done

for text in "${texts[@]}"; do
	grep -qaF -- "$text" "$tmp/nt-fw.bin" || { echo "$fip: '$text' not found in U-Boot" >&2; exit 1; }
done
echo "$fip: OK (${texts[0]}, $size bytes)"
