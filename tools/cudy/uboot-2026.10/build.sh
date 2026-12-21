#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Build the web recovery U-Boot 2026.10 (FIP) for the Cudy TR3000 v1, 128 MB flash.
#
# Usage: tools/cudy/uboot-2026.10/build.sh [output-dir]      (default: output_cudy)
#
# U-Boot comes from a pinned commit of uboot-airoha-mediatek plus the patch next
# to this script. BL31 comes from this repository. No BL2 is copied: the one on
# the router is kept.
set -euo pipefail
url=https://github.com/Yuzhii0718/uboot-airoha-mediatek
commit=25ddac4eb5cc11bfc64fd1be56f2c93621594f00
board=cudy_tr3000-v1

here=$(cd "$(dirname "$0")" && pwd -P)
root=$(cd "$here/../../.." && pwd -P)
out=${1:-$root/output_cudy}
mkdir -p "$out"
out=$(cd "$out" && pwd -P)
src=$root/output_cudy_src/uboot-2026.10
atf=$root/atf-20250711
export CROSS_COMPILE=${CROSS_COMPILE:-aarch64-linux-gnu-}

for tool in "${CROSS_COMPILE}gcc" bison flex dtc git npm openssl xxd; do
	command -v "$tool" >/dev/null || { echo "missing tool: $tool" >&2; exit 1; }
done

if [ ! -d "$src/.git" ]; then
	mkdir -p "$src"
	git -C "$src" init -q
	git -C "$src" remote add origin "$url"
fi
git -C "$src" fetch -q --depth 1 origin "$commit"
git -C "$src" checkout -q -f "$commit"
git -C "$src" clean -q -fdx -e node_modules
git -C "$src" apply "$here/$board.patch"
npm --prefix "$src/failsafe/embedded" install --no-audit --no-fund

make -C "$src" "mt7981_${board}_defconfig"
make -C "$src" -j"$(nproc)" u-boot.bin

make -C "$atf" clean
rm -rf "$atf/build"
make -C "$atf" "mt7981_${board}_defconfig"
make -C "$atf" -j"$(nproc)" all BL33="$src/u-boot.bin" CONFIG_BL33="$src/u-boot.bin"

fip=$out/$board-recovery-uboot-2026.10.fip
cp "$atf/build/mt7981/release/fip.bin" "$fip"
"$root/tools/cudy/check_fip.sh" "$board" "$fip"
cd "$out" && sha256sum "${fip##*/}" | tee SHA256SUMS-tr3000
