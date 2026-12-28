#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run at the root of a built OpenWrt tree. Never execute target code."""
import gzip, hashlib, lzma, shutil, subprocess, sys, tempfile, zlib
from pathlib import Path

project = Path(__file__).resolve().parents[1]
target = Path('bin/targets/taurus/generic')
def check(ok, label):
    if not ok:
        raise ValueError(label)
def sha(buf):
    return hashlib.sha256(buf).hexdigest()
def verify_hashes(part, hashes):
    # The pinned OpenWrt mkits.sh emits CRC32 and SHA1 by default.
    # Preserve the upstream FIT format; SHA256SUMS protects the whole outputs.
    algos = [algo for algo, _ in hashes]
    check(len(algos) == 2 and set(algos) == {'crc32', 'sha1'},
          f'Unexpected FIT hashes: {algos}')
    for algo, expected in hashes:
        actual = (zlib.crc32(part).to_bytes(4, 'big') if algo == 'crc32'
                  else hashlib.sha1(part).digest())
        check(actual == expected, f'FIT {algo} digest mismatch')

def read(*args):
    return subprocess.check_output(args).decode().strip()
def prop(file, node, key, fmt='s'):
    return read('fdtget', '-t', fmt, file, node, key)
def children(file, node):
    return read('fdtget', '-l', file, node).split()
def one(pattern):
    f, = target.glob('*tianyi_tyfza1_2p5g*'+pattern)
    return f

def fit(file, kind, tmp):
    check(file.stat().st_size < 48*1024**2, 'FIT window')
    nodes = children(file,'/images')
    check(set(nodes)=={'kernel-1','fdt-1',kind+'-1'},nodes)
    conf = '/configurations/'+prop(file,'/configurations','default')
    for name in ('kernel','fdt'):
        check(prop(file,conf,name)==name+'-1',conf)
    check(prop(file,conf,'loadables' if kind == 'rootfs' else 'ramdisk') == kind+'-1',conf)
    check(prop(file,'/images/kernel-1','load','x')=='8000000','load')
    check(prop(file,'/images/kernel-1','entry','x')=='8000000','entry')
    data = {}
    for index, node in enumerate(nodes):
        dest = tmp/(kind+node)
        read('dumpimage','-T','flat_dt','-p',str(index),'-o',dest,file)
        part = data[node] = dest.read_bytes()
        path = '/images/'+node
        hashes = []
        for h in children(file,path):
            if not h.startswith('hash'):
                continue
            hp = path+'/'+h
            algo = prop(file,hp,'algo')
            hashes.append((algo, bytes(int(i,16) for i in prop(file,hp,'value','bx').split())))
        try:
            verify_hashes(part, hashes)
        except ValueError as error:
            raise ValueError(f'{file.name}:{path}: {error}') from error
    dt = tmp/(kind+'fdt-1')
    check(prop(dt,'/','compatible').split()[0]=='tianyi,tyfza1-2p5g','compatible')
    tree = read('dtc','-q','-I','dtb','-O','dts',dt)
    for expected in ('realtek,cane-fttr-fpga','2500base-x','wifi-calibration','pci10ec,c852',
                     'pci10ec,0192','volname = "fit"','volname = "factory"','realtek,wifi-wfo-radios'):
        check(expected in tree,expected)
    size = len(gzip.decompress(data['kernel-1']))
    print(file.name, file.stat().st_size, 'Image',size,'DTB',sha(data['fdt-1']), flush=True)
    check(size <= 16*1024**2,'kernel exceeds conservative 16 MiB window')
    return data

def extract_rootfs(image, dest):
    # The stock OpenWrt image contains /dev/console (character device).
    # Do not create a device node on the unprivileged verification host.
    # FIT hashes already cover the complete image, including this node.
    read('unsquashfs', '-no-progress', '-no-xattrs', '-excludes',
         '-d', dest, image, 'dev/console')


def verify(tmp, out):
    sysimg = one('sysupgrade.itb')
    rec = one('recovery.itb')
    main = fit(sysimg,'rootfs',tmp)
    recovery = fit(rec,'initrd',tmp)
    check(main['fdt-1']==recovery['fdt-1'],'DTB mismatch')
    initrd = recovery['initrd-1']
    if initrd.startswith(b'\xfd7zXZ'):
        initrd = lzma.decompress(initrd)
    check(b'070701' in initrd and b'etc/config/network' in initrd,'initramfs')
    root = tmp/'squash'
    extract_rootfs(tmp/'rootfsrootfs-1', root)
    for f in (project/'files').rglob('*'):
        if f.is_file():
            path = f.relative_to(project/'files')
            check((root/path).read_bytes()==f.read_bytes(),path)
    for name in ['dnsmasq','odhcpd']:
        check(not (root/'etc/init.d'/name).exists(),name)
    for path in ['www/cgi-bin/luci','etc/modules.d/61-rtl9617c-wfo','usr/sbin/rtl9617c-pe-ctl','usr/bin/iperf3']:
        check((root/path).is_file() or (root/path).is_symlink(),path)
    mod, = (root/'lib/modules').iterdir()
    check(mod.name.startswith('6.18.68'),mod)
    for name in ['rtw89_core','rtw89_8852ce','rtw89_8192xbe','rtl9617c-wfo','rtl9617c-pe']:
        ko = mod/(name+'.ko')
        check(b'vermagic='+mod.name.encode() in ko.read_bytes(),ko)
    for name in ['rtw89_core','rtl9617c-wfo']:
        check(b'rtl9617c_wfo_register_backend' in (mod/(name+'.ko')).read_bytes(),name)
    headers = list(Path('build_dir').glob('target-*/linux-taurus_generic/linux-6.18.68/include/linux/rtl9617c-wfo.h'))
    check(len(headers)==1,headers)
    header = headers[0].read_bytes()
    check(header==Path('package/rtl9617c-wfo/include/linux/rtl9617c-wfo.h').read_bytes()
          and b'0x00010003U' in header,'WFO ABI mismatch')
    expected = {
      'rtl9617c/pe-radio-rx.bin':'9dfa03ec2ca2c523102ce57b2570380070ea3e5c730234a430970b8f86158e6e',
      'rtl9617c/pe-radio-tx.bin':'cb2aea4b80e4b601b5ed524e77b4d6ee5938651ab2d3428de752ec3e3560067d',
      'rtw89/rtw8192xb_ap_fw.bin':'5dcac2912ec3c7a72f148cb9634da0f034aa9f6579e009d4f7675cbb232b72b8',
      'rtw89/rtw8852c_ap_fw.bin':'8b2a5e497a4e2539e4402f2c3941478dd14fba3d5c1919618b3a8c39fd833491'}
    for name, ref in expected.items():
        data = (root/'lib/firmware'/name).read_bytes()
        check(sha(data)==ref and data in initrd,name)
        print(name,len(data),ref)
    out.mkdir(parents=True,exist_ok=True)
    artifacts = [sysimg,rec,one('.manifest'),target/'config.buildinfo',project/'sources.lock']
    for f in artifacts:
        shutil.copyfile(f,out/f.name)
    (out/'SHA256SUMS').write_text(''.join(f'{sha(f.read_bytes())}  {f.name}\n' for f in artifacts))
    print((out/'SHA256SUMS').read_text())
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp), Path(sys.argv[1]))
