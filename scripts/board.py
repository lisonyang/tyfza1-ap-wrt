#!/usr/bin/env python3
"""Select the FPGA profile in a disposable, pinned OpenWrt source tree."""
from pathlib import Path
p = Path('target/linux/taurus/image/Makefile')
s = p.read_text()
name = 'tianyi_tyfza1_2p5g'
a = s.index('define Device/' + name + '\n')
b = s.index('endef', a)
old = '$(RTL9617C_COMMON_PACKAGES) $(RTL9617C_WIFI_PACKAGES) $(RTL9617C_FXS_PACKAGES) $(RTL9617C_TYFZA1_FPGA_PACKAGES)'
new = '$(RTL9617C_WIFI_PACKAGES) $(RTL9617C_TYFZA1_FPGA_PACKAGES) rtl9617c-pe-offload'
assert s[a:b].count(old) == 1
p.write_text(s[:a] + s[a:b].replace(old, new) + s[b:])

# Use the standard OpenWrt separate initrd builder already wired by this target.
def change(name, old, new):
    path = Path(name)
    data = path.read_text()
    assert data.count(old) == 1, (name, old)
    path.write_text(data.replace(old, new))

taurus = 'target/linux/taurus/'
change(taurus+'Makefile', 'nand ramdisk squashfs', 'nand separate_ramdisk squashfs')
change(taurus+'dts/rtl9617c-tianyi-tyfza1-2p5g.dts',
       '&pon {\n\tstatus = "okay";', '&pon {\n\tstatus = "disabled";')
for blob in Path(taurus+'base-files/lib/firmware/realtek/rtl9617c').glob('pon_serdes_*.bin'):
    blob.unlink()
