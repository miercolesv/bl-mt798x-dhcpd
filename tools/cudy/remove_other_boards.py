#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Remove the files that only serve routers other than Cudy ones.

Run it again after merging from the original project, which brings them back.
MediaTek reference boards ("rfb") keep their device trees, as U-Boot itself
builds them, and everything outside the MT798x and MT762x boards is left alone.

Usage: remove_other_boards.py [--dry-run]
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UBOOT = ROOT / "uboot-mtk-20250711"
DTS = UBOOT / "arch/arm/dts"
SOC = re.compile(r"^mt7[69]\d\d[a-z]*[-_]")

# Tools, documents and workflows for eMMC partition tables, MIPS routers, lists of
# boards, and BL2 profiles that look for U-Boot at an offset Cudy does not use.
EXTRA = """
.github/workflows/BL2-build.yml
.github/workflows/FIP-build.yml
.github/workflows/GPT-build.yml
Kconfig
Makefile
generate_gpt.sh
mtmips.sh
openwrt-gpt.sh
mt798x_gpt
document/atftools.md
document/bl2_config_summary.md
document/button_summary.md
document/ipaddr_summary.md
document/mtd_layout_summary.md
document/netis-nx62.md
document/sc/atftools.md
document/tools.md
tools/collect_bl2_configs.py
tools/collect_button.py
tools/collect_ipaddr.py
tools/collect_mtd_layout.py
tools/parse_gpt.py
tools/ptgen.c
""".split()

KEEP_BL2 = {"mt7981-ddr3-bga-ram.config", "mt7981-cudy-ddr3.config"}


def other(path):
    return "cudy" not in path.name


def includes(path):
    text = path.read_text(errors="replace")
    return set(re.findall(r'(?:#include|/include/)\s+"([^"]+)"', text))


def board_files():
    for tree in ("atf-20240117-bacca82a8", "atf-20250711", "atf-20260123", UBOOT.name):
        for folder in sorted((ROOT / tree).glob("configs*")):
            if folder.is_symlink():
                continue
            yield from (p for p in folder.glob("*_defconfig") if SOC.match(p.name) and other(p))
    yield from (p for p in (UBOOT / "defenvs").iterdir() if other(p))
    yield from (p for p in (DTS / "mediatek/openwrt").iterdir()
                if p.suffix == ".dts" and other(p))
    yield from (p for p in (ROOT / "mt798x_atf").rglob("*.config") if p.name not in KEEP_BL2)


def device_trees():
    """MT798x boards, then the include files that nothing uses any more."""
    boards = [p for p in DTS.glob("mt798*.dts") if other(p) and "rfb" not in p.name]
    gone = set(boards)
    gone |= {p for b in boards if (p := DTS / f"{b.stem}-u-boot.dtsi").exists()}
    while True:
        used = set()
        for path in [*DTS.glob("*.dts"), *DTS.glob("*.dtsi"), *(DTS / "mediatek").rglob("*.dts*")]:
            if path not in gone and path.is_file():
                used |= {Path(name).name for name in includes(path)}
        # Files named after a device tree or an SoC are included by the build itself.
        automatic = {f"{p.stem}-u-boot.dtsi" for p in DTS.glob("*.dts") if p not in gone}
        more = {p for p in DTS.glob("mt798*.dtsi") if p not in gone and p.name not in used
                and p.name not in automatic and not re.fullmatch(r"mt798\d[a-z]?(-u-boot)?\.dtsi", p.name)}
        if not more:
            return gone
        gone |= more


def main():
    dry = "--dry-run" in sys.argv[1:]
    gone = set(board_files()) | device_trees()
    gone |= {ROOT / name for name in EXTRA if (ROOT / name).exists()}

    makefile = DTS / "Makefile"
    text = makefile.read_text()
    for path in gone:
        if path.parent == DTS and path.suffix == ".dts":
            text = text.replace(f"\t{path.stem}.dtb \\\n", "")
    if not dry:
        makefile.write_text(text)
        for path in gone:
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
        for folder in (ROOT / "mt798x_atf").iterdir():
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
    for path in sorted(gone):
        print(path.relative_to(ROOT))
    print(f"{'would remove' if dry else 'removed'} {len(gone)} files and folders", file=sys.stderr)


main()
