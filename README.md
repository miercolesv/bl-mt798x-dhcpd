# U-Boot with web recovery for Cudy routers

U-Boot with a recovery web page for Cudy routers that run OpenWrt with the **OpenWrt U-Boot layout** (`*-ubootmod` images). If the firmware breaks, hold reset, open a web page and upload a new one.

This is a Cudy-only fork of [Yuzhii0718/bl-mt798x-dhcpd](https://github.com/Yuzhii0718/bl-mt798x-dhcpd), which supports many other MediaTek routers.

## Supported routers

| Router | Board name | Status |
| --- | --- | --- |
| Cudy M3000 v2 with the Motorcomm YT8821 WAN chip | `cudy_m3000-v2-yt8821` | Works |
| Cudy WR3000H v1 | `cudy_wr3000h-v1` | Boots OpenWrt, recovery page not confirmed yet |
| Cudy M3000 v1/v2 with the Realtek WAN chip | `cudy_m3000-v1` | Not tested |

**The Cudy TR3000 v1 has no working image yet. Do not flash one built from this repository.** Its board files are kept here for further work.

The original project also has targets for the WBR3000UAX v1 and TR3000 v1 (`cudy_wbr3000uax-v1`, `cudy_tr3000-v1`). They are kept as they were and are not covered by this page.

> [!CAUTION]
> A U-Boot that does not start can only be repaired over a 3.3 V UART, which means opening the router. Test the image over UART before writing it to flash.

## What the recovery page can do

- Upload firmware, U-Boot and BL2
- Boot an initramfs image
- Back up and edit flash, and restore the `Factory` partition
- Web terminal and U-Boot settings editor
- UBI volume manager and boot log
- DHCP, so the computer needs no manual IP address

![Recovery page](document/pictures/uboot-2025.png)

## Before installing

- The router must already run an OpenWrt `*-ubootmod` image. `cat /tmp/sysinfo/board_name` shows which one is installed. These images are not for the stock Cudy layout.
- On the M3000, use the image that matches the WAN chip (`dmesg | grep -iE 'yt8821|rtl8221'`). With the wrong one the recovery page cannot be reached. The YT8821 image keeps the WAN chip in reset until OpenWrt starts, so it needs an OpenWrt image for the YT8821 version.
- Only U-Boot (the `FIP` partition) is replaced. The BL2 already on the router stays, including a `cudy-ddr3` BL2 from OpenWrt with a changed CPU clock.
- Back up every partition to a computer, `Factory` and `bdinfo` above all. They are unique to each router.

## Test over UART

This loads U-Boot into RAM and does not replace the one in flash. `mt7981-ram-ddr3-bl2.bin` is in the OpenWrt release directory for `mediatek/filogic`.

```bash
mtk_uartboot -s /dev/ttyUSB0 --aarch64 -p mt7981-ram-ddr3-bl2.bin -f cudy_wr3000h-v1-recovery-uboot.fip
```

Check that the recovery page opens and that OpenWrt still boots.

## Install from OpenWrt

Copy the image for your router to `/tmp` and check in `/proc/mtd` that `mtd4` is `FIP`. This example is for the WR3000H v1:

```bash
dd if=/dev/mtd4 of=/tmp/fip-backup.bin    # copy this to your computer
apk update && apk add kmod-mtd-rw
insmod mtd-rw i_want_a_brick=1
mtd -e FIP write /tmp/cudy_wr3000h-v1-recovery-uboot.fip FIP
mtd verify /tmp/cudy_wr3000h-v1-recovery-uboot.fip FIP
```

Reboot only if the last command says `Success`. To go back, write `fip-backup.bin` the same way.

## Open the recovery page

1. Unplug the power and connect the computer to a LAN port. On the M3000, use the 1 Gbps LAN port, not the 2.5G WAN port.
2. Hold reset while plugging the power back in, until the white light has blinked a few times and turns red.
3. Open `http://192.168.1.1`.

The page also starts by itself when the firmware fails to boot. If it does not open, turn off Wi-Fi on the computer and set its IP address to `192.168.1.2`.

### Differences from OpenWrt's own U-Boot

- The web page replaces the automatic TFTP recovery.
- Settings are stored in the `u-boot-env` partition, so `fw_setenv` in OpenWrt does not change them.

## Build

```bash
sudo apt install gcc-aarch64-linux-gnu build-essential flex bison libssl-dev device-tree-compiler nodejs npm
tools/cudy/build.sh                                 # all supported routers
BOARDS=cudy_wr3000h-v1 tools/cudy/build.sh          # one router
```

The images and their checksums are written to `output_cudy`. The "Build Cudy U-Boot" workflow does the same with GitHub Actions.

### BL2

The BL2 does not need to be replaced. To build one that finds U-Boot at the offset Cudy uses:

```bash
CFG_SUBDIR=normal ./compile_atf.sh normal/mt7981-cudy-ddr3
```

`OC7981=13` to `OC7981=18` in front of the command sets the CPU clock to 1.3 to 1.8 GHz. Overclocking can make the router unstable or stop it from starting. Raise it by 100 MHz at a time, and do not add `VARIANT`: it makes the BL2 look for U-Boot in the wrong place.

## Files

| File | Purpose |
| --- | --- |
| `tools/cudy/build.sh` | Builds and checks the images |
| `tools/cudy/check_fip.sh` | Checks that an image is for the right router |
| `tools/cudy/gen_targets.py` | Generates the board files |
| `tools/cudy/remove_other_boards.py` | Removes other routers' files again after merging from the original project |
| `tools/cudy/uboot-2026.10/` | Port of the TR3000 v1 to U-Boot 2026.10, not working yet |
| `build.sh`, `compile_atf.sh` | Build scripts of the original project |
| `document/` | Documents of the original project |

## Credits

- [Yuzhii0718/bl-mt798x-dhcpd](https://github.com/Yuzhii0718/bl-mt798x-dhcpd), the original project
- [hanwckf/bl-mt798x](https://github.com/hanwckf/bl-mt798x)
- [mtk-openwrt](https://github.com/mtk-openwrt), [U-Boot](https://github.com/u-boot/u-boot) and [OpenWrt](https://github.com/openwrt/openwrt)
