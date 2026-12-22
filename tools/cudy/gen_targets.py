#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Generate the Cudy WR3000H v1, M3000 and TR3000 v1 ubootmod targets.

The WBR3000UAX v1 target is the base. The M3000 takes its Ethernet node from the
TR3000 v1 target, because its LAN port uses the SoC's internal PHY.
Run from anywhere; existing WR3000H and M3000 target files are overwritten.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UBOOT = ROOT / "uboot-mtk-20250711"
DTS = UBOOT / "arch/arm/dts"
FIT = UBOOT / "configs-fit"
ATF = ROOT / "atf-20250711/configs"

ATF_CONFIG = """\
_PLAT_MT7981=y
_MT7981_BOARD_BGA=y
_DDR3_FREQ_1866=y
_NAND_SKIP_BAD=y
_ENABLE_OVERRIDE_FIP_BASE=y
OVERRIDE_FIP_BASE=0x3c0000
_ENABLE_OVERRIDE_FIP_SIZE=y
OVERRIDE_FIP_SIZE=0x200000
"""

LEDS = """\
	gpio-leds {{
		compatible = "gpio-leds";

		led_status: led_status {{
			label = "{blink}";
			gpios = <&pio {blink_gpio} GPIO_ACTIVE_LOW>;
		}};

		led_internet {{
			label = "{system}";
			gpios = <&pio {system_gpio} GPIO_ACTIVE_LOW>;
		}};
	}};

"""


# The YT8821 also answers at MDIO address 0, the address of the internal LAN PHY,
# and breaks the LAN link check. It is kept in reset until Linux releases it.
YT8821_HOG = """\
&pio {
	wan-phy-reset-hog {
		gpio-hog;
		gpios = <39 GPIO_ACTIVE_LOW>;
		output-high;
		line-name = "wan-phy-reset";
	};
"""


def once(text, old, new):
    """Replace old with new, failing if old is not there exactly once."""
    if text.count(old) != 1:
        raise SystemExit(f"expected one match for {old!r}, found {text.count(old)}")
    return text.replace(old, new)


def eth_node(text):
    nodes = re.findall(r"^&eth \{.*?^\};\n", text, re.S | re.M)
    if len(nodes) != 1:
        raise SystemExit("expected one &eth node")
    return nodes[0]


def generate(slug, model, blink, blink_gpio, system, system_gpio, internal_phy=False,
             hold_wan_phy=False, ram_mb=256, wps=True):
    dts = (DTS / "mt7981-cudy-wbr3000uax-v1.dts").read_text()
    config = (FIT / "mt7981_cudy_wbr3000uax-v1_defconfig").read_text()

    dts = dts.replace("Cudy WBR3000UAX v1", model).replace("wbr3000uax-v1", slug)
    dts = once(dts, " * GPIO keys/LEDs are taken from a working bootloader's device tree.\n",
               " * GPIO keys, LEDs and Ethernet wiring match the OpenWrt device trees.\n")
    dts = once(dts, '\t\tu-boot,mmc-env-partition = "u-boot-env";\n', "")
    dts = once(dts, 'blink_led = "blue:status"', f'blink_led = "{blink}"')
    dts = once(dts, 'system_led = "red:lan"', f'system_led = "{system}"')
    dts = once(dts, "0x40000000 0x20000000", f"0x40000000 {ram_mb << 20:#x}")

    # Reset is GPIO 1 and WPS is GPIO 0, the reverse of the WBR3000UAX.
    dts = once(dts, "<&pio 0 GPIO_ACTIVE_LOW>", "<&pio RESET GPIO_ACTIVE_LOW>")
    dts = once(dts, "<&pio 1 GPIO_ACTIVE_LOW>", "<&pio 0 GPIO_ACTIVE_LOW>")
    dts = once(dts, "<&pio RESET GPIO_ACTIVE_LOW>", "<&pio 1 GPIO_ACTIVE_LOW>")

    if not wps:
        node = re.findall(r"\n\t\tbutton-wps \{.*?\n\t\t\};\n", dts, re.S)
        if len(node) != 1:
            raise SystemExit("expected one button-wps node")
        dts = once(dts, node[0], "")

    start, end = dts.index("\tgpio-leds {"), dts.index("\tbl2_verify {")
    dts = dts[:start] + LEDS.format(blink=blink, blink_gpio=blink_gpio, system=system,
                                    system_gpio=system_gpio) + dts[end:]
    if internal_phy:
        tr3000 = (DTS / "mt7981-cudy-tr3000-v1.dts").read_text()
        dts = once(dts, eth_node(dts), eth_node(tr3000))

    config = config.replace("wbr3000uax-v1", slug)
    if hold_wan_phy:
        dts = once(dts, "&pio {\n", YT8821_HOG + "\n")
        config += "CONFIG_GPIO_HOG=y\n"

    (DTS / f"mt7981-cudy-{slug}.dts").write_text(dts)
    (FIT / f"mt7981_cudy_{slug}_defconfig").write_text(config)
    (ATF / f"mt7981_cudy_{slug}_defconfig").write_text(ATF_CONFIG)
    print(f"generated cudy_{slug}")


generate("wr3000h-v1", "Cudy WR3000H v1", "white:status", 5, "white:internet", 11)
generate("m3000-v1", "Cudy M3000 v1/v2", "white:status", 10, "red:internet", 4,
         internal_phy=True)
generate("m3000-v2-yt8821", "Cudy M3000 v2 with Motorcomm YT8821", "white:status", 10,
         "red:internet", 4, internal_phy=True, hold_wan_phy=True)
# The upstream cudy_tr3000-v1 target stays as it is. It keeps its settings in UBI
# and so also reads the ones that OpenWrt's U-Boot saved there; this one does not.
# GPIO 0 is a slide switch on the TR3000. As a button it would look held down
# and start the recovery page at every boot.
generate("tr3000-v1-ubootmod", "Cudy TR3000 v1", "white:status", 10, "red:power", 11,
         internal_phy=True, ram_mb=512, wps=False)
