#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Build and check the web recovery U-Boot (FIP) for Cudy routers.
#
# Usage: [BOARDS="..."] tools/cudy/build.sh [output-dir]      (default: output_cudy)
#
# BOARDS picks the boards to build. cudy_tr3000-v1-ubootmod is not built by
# default, as it does not work yet.
#
# Only the FIP is copied. The BL2 already on the router is kept.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd -P)
out=${1:-$root/output_cudy}
mkdir -p "$out"
out=$(cd "$out" && pwd -P)
cd "$root"

for board in ${BOARDS:-cudy_wr3000h-v1 cudy_m3000-v2-yt8821 cudy_m3000-v1}; do
	SOC=mt7981 BOARD=$board VERSION=2025 VARIANT=ubootmod MULTI_LAYOUT=0 COPY_BL2=0 ./build.sh
	cp atf-20250711/build/mt7981/release/fip.bin "$out/$board-recovery-uboot.fip"
	tools/cudy/check_fip.sh "$board" "$out/$board-recovery-uboot.fip"
done

cd "$out" && sha256sum ./*-recovery-uboot.fip | tee SHA256SUMS
