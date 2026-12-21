#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Run the TR3000 v1 boot scripts in a U-Boot built for this computer (sandbox).
# Checks the order: firmware, recovery system, web recovery page.
#
# Run build.sh first. Also needs swig, python3-dev, libgnutls28-dev and uuid-dev.
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd -P)
src=$root/output_cudy_src/uboot-2026.10
work=$(mktemp -d)
echo "building in $work"
mkdir "$work/src"
tar -C "$src" --exclude=.git -cf - . | tar -C "$work/src" -xf -
cd "$work/src"
unset CROSS_COMPILE
make mrproper >/dev/null
make O="$work/b" NO_SDL=1 sandbox_defconfig >/dev/null
./scripts/config --file "$work/b/.config" -e CMD_UBI -e MTD_UBI \
	-e ENV_USE_DEFAULT_ENV_TEXT_FILE \
	--set-str ENV_DEFAULT_ENV_TEXT_FILE defenvs/mt7981_cudy_tr3000-v1_env \
	-d EFI_LOADER -d TOOLS_MKEFICAPSULE -d UNIT_TEST -d CMD_UPL
make O="$work/b" NO_SDL=1 olddefconfig >/dev/null
make -j"$(nproc)" O="$work/b" NO_SDL=1 u-boot >"$work/build.log" 2>&1 || { tail -20 "$work/build.log"; exit 1; }

got=$(timeout 30 "$work/b/u-boot" -c '
setenv boot_production "echo STEP firmware; false"
setenv boot_recovery "echo STEP recovery; false"
setenv boot_default "run bootcmd ; echo STEP webpage"
run boot_default' 2>&1 | tr -d '\r' | sed -n 's/^STEP //p' | xargs)
[ "$got" = "firmware recovery webpage" ] || { echo "FAIL: got '$got'" >&2; exit 1; }
timeout 30 "$work/b/u-boot" -c 'printenv boot_default' 2>&1 | grep -q 'run bootcmd ; bootfailsafe' ||
	{ echo "FAIL: boot_default does not end in the web recovery page" >&2; exit 1; }
echo "OK: firmware, recovery system, web recovery page"
