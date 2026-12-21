#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Generate the Cudy TR3000 v1 board files for uboot-airoha-mediatek (2026.10).

Usage: gen_board_files.py <uboot-airoha-mediatek dir> <openwrt dir>

The device tree is OpenWrt's. The configuration and environment start from the
COMFAST CF-WR632AX, which uses the same SoC, RAM type and LAN port. Settings are
kept in the "u-boot-env" partition, so those OpenWrt saved in UBI are not used.
"""
import os
import re
import sys

if len(sys.argv) != 3:
    sys.exit(__doc__)
openwrt = os.path.abspath(sys.argv[2])
os.chdir(sys.argv[1])
P = openwrt + '/package/boot/uboot-mediatek/patches/445-add-cudy_tr3000-v1.patch'
s=open(P).read()
m=re.search(r'\+\+\+ b/arch/arm/dts/mt7981-cudy-tr3000-v1\.dts\n@@[^\n]*\n((?:\+[^\n]*\n)+)',s)
dts=''.join(l[1:]+'\n' for l in m.group(1).splitlines() if not l.startswith('+++'))
open('arch/arm/dts/mt7981-cudy-tr3000-v1.dts','w').write(dts)

c=open('configs/mt7981_comfast_cf-wr632ax-ubi_defconfig').read()
def once(a,b):
    global c
    assert c.count(a)==1,a; c=c.replace(a,b)
once('CONFIG_DEFAULT_DEVICE_TREE="mt7981-comfast-cf-wr632ax-ubi"','CONFIG_DEFAULT_DEVICE_TREE="mt7981-cudy-tr3000-v1"')
once('CONFIG_DEFAULT_FDT_FILE="mt7981-comfast-cf-wr632ax-ubi"','CONFIG_DEFAULT_FDT_FILE="mediatek/mt7981-cudy-tr3000-v1.dtb"')
once('defenvs/mt7981_comfast_cf-wr632ax-ubi_env','defenvs/mt7981_cudy_tr3000-v1_env')
once('''CONFIG_ENV_IS_IN_UBI=y
CONFIG_ENV_REDUNDANT=y
CONFIG_ENV_UBI_PART="ubi"
CONFIG_ENV_UBI_VOLUME="ubootenv"
CONFIG_ENV_UBI_VOLUME_REDUND="ubootenv2"
CONFIG_ENV_UBI_VOLUME_CREATE=y
CONFIG_ENV_UBI_EXTRA_VOLUMES="0x200000(factory)"
''','''CONFIG_ENV_IS_IN_MTD=y
CONFIG_ENV_MTD_DEV="u-boot-env"
CONFIG_ENV_OFFSET=0x0
CONFIG_ENV_SIZE=0x1f000
''')
once('CONFIG_WEBUI_FAILSAFE_I18N_ZH_CN=y\n','')
once('CONFIG_WEBUI_FAILSAFE_SIMG=y\n','')
once('CONFIG_USE_PREBOOT=y\n','')
once('CONFIG_BOOTDELAY=30\n','CONFIG_BOOTDELAY=3\n')
c+='CONFIG_MTK_FAILSAFE_VERIFY_WRITE=y\n'
open('configs/mt7981_cudy_tr3000-v1_defconfig','w').write(c)

old=dict(l.split('=',1) for l in open('defenvs/mt7981_comfast_cf-wr632ax-ubi_env').read().splitlines() if '=' in l)
fw='openwrt-mediatek-filogic-cudy_tr3000-v1-ubootmod-'
R=' ; run bootmenu_confirm_return'
e=[('ipaddr','192.168.1.1'),('netmask','255.255.255.0'),('serverip','192.168.1.254'),
('btnchk_key','reset'),
('failsafe_led_idle','red:power on'),('failsafe_led_ready','white:status blink 1000'),
('failsafe_led_upgrade','red:power on;white:status on'),('failsafe_led_success','white:status on'),
('failsafe_led_fail','red:power blink 100'),
('loadaddr',old['loadaddr']),('console',old['console']),
('bootcmd','run boot_ubi'),('bootconf','config-1'),('bootdelay','3'),
('bootfile',fw+'initramfs-recovery.itb'),('bootfile_bl2',fw+'preloader.bin'),
('bootfile_fip',fw+'bl31-uboot.fip'),('bootfile_upg',fw+'squashfs-sysupgrade.itb'),
('bootled_pwr','red:power'),('bootled_rec','white:status'),
('bootmenu_confirm_return',old['bootmenu_confirm_return']),('bootmenu_default','0'),('bootmenu_delay','3'),
('bootmenu_title',old['bootmenu_title']),
('bootmenu_0','Run default boot command.=run boot_default')]
e+=[(f'bootmenu_{i}',old[f'bootmenu_{i}']) for i in range(1,10)]
e+=[('bootmenu_10',old['bootmenu_10']),
('boot_default','run bootcmd ; bootfailsafe'),
('boot_ubi','run boot_production ; run boot_recovery'),
('boot_production','led $bootled_pwr on ; run ubi_read_production && bootm $loadaddr#$bootconf ; led $bootled_pwr off'),
('boot_recovery','led $bootled_rec on ; run ubi_read_recovery && bootm $loadaddr#$bootconf ; led $bootled_rec off')]
for k in ('boot_tftp_production','boot_tftp_recovery','boot_tftp'): e.append((k,old[k]))
e+=[('boot_tftp_write_fip','tftpboot $loadaddr $bootfile_fip && run mtd_write_fip'),
('boot_tftp_write_bl2',old['boot_tftp_write_bl2']),
('reset_factory','mtd erase u-boot-env ; ubi part ubi && run ubi_remove_rootfs'),
('mtd_write_fip','mtd erase fip && mtd write fip $loadaddr 0x0 $filesize'),
('mtd_write_bl2','mtd erase bl2 && mtd write bl2 $loadaddr 0x0 $filesize')]
for k in ('ubi_prepare_rootfs','ubi_remove_rootfs','ubi_write_production','ubi_write_recovery'): e.append((k,old[k]))
e+=[('ubi_read_production','ubi part ubi && ubi read $loadaddr fit && iminfo $loadaddr && run ubi_prepare_rootfs'),
('ubi_read_recovery','ubi part ubi && ubi check recovery && ubi read $loadaddr recovery')]
for k in ('ubi_write_production','ubi_write_recovery'):
    i=[a for a,_ in e].index(k); e[i]=(k,'ubi part ubi ; '+old[k])
d=dict(e); assert len(d)==len(e)
txt=''.join(f'{k}={v}\n' for k,v in e)
# every "run X" must exist
for x in set(re.findall(r'\brun ([a-z_0-9]+)',txt)): assert x in d,x
open('defenvs/mt7981_cudy_tr3000-v1_env','w').write(txt)
