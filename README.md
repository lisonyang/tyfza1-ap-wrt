# TYAP · TYFZA1 FPGA 2.5G 实验性 AP 固件

**Experimental / 未真机验收。** 只选择 OpenWrt 的 `taurus/generic/tianyi_tyfza1_2p5g`。不支持 ASIC、4GE 或其他光猫。上游使用 UBI `fit` 和 `factory` NVMEM。现有分卷、脚本引导或其他校准格式不能直接升级。项目不写引导、不打包设备校准、不提供跨布局迁移或自动刷机。

## 构建

在 GitHub Actions 手动运行 **TYAP FPGA 2.5G**。使用只读权限，构建 squashfs sysupgrade ITB 与独立 XZ initramfs recovery ITB，解包核对 FIT、DTB、内核模块与 PE。FIT 保留锁定上游的 CRC32 + SHA1 格式并逐项验证；完整镜像另计算 SHA256（非数字签名）。实验工件保留 7 天，提供两份镜像的 SHA256、包清单、配置和源锁。射频微码的独立再分发授权尚待复核，公共工件暂不上传含微码的 ITB。没有稳定版 Release。

在干净的 Ubuntu 24.04 Linux 文件系统，以普通用户安装 [工作流](.github/workflows/tyap.yml) 所列依赖后运行下列命令。建议至少 40 GiB 空余空间。

```sh
JOBS=4 scripts/build.sh
(cd out && sha256sum -c SHA256SUMS)
```

本地完整镜像在 `out/`，阶段日志在 `.build/logs/`。重做请指定全新的绝对路径 WORK。上游归档和 SHA256 见 [sources.lock](sources.lock)，时间戳固定，工具链由 OpenWrt 构建。宿主软件包及自动生成的签名密钥可能变化，不保证独立构建的整镜像哈希一致。

## 隔离验证

首次验证只在具备现场救援、已匹配引导和校准的实验板上进行。断开光纤及其他网络，仅连接 LAN2 与管理电脑，电脑临时静态地址 192.168.6.2/24，管理地址 https://192.168.6.1 。先设置唯一管理员密码。默认关闭 SSH，不提供 DHCP/RA。LAN1（2.5G）、LAN3、LAN4 组成无管理地址的业务桥。双频默认不广播，核实本机校准、法规和功率后再设置独立的加密 SSID。默认地区 CN，仅适用于当地允许的条件。

LuCI PE 页面切换 WFO 后按提示重启，核对两颗射频的 pe_status、关联和实际转发计数。WFO ABI 为 0x00010003，PE0 RX 和 PE1 TX 由 LLVM 18 从源码编译。未验证无线性能、漫游、复位恢复或长期稳定性。

## 来源和许可

本仓库的构建脚本和配置按 [GPL-2.0-only](LICENSE) 提供。上游组件保留各自许可。基础为 [lyq1996/rtl9617c-openwrt](https://github.com/lyq1996/rtl9617c-openwrt/tree/91c148584cbbd7035eea7563263bbaa79f4427b0) 的 Linux 6.18.68、mac80211 backports 7.2、rtw89 AP 补丁与 TYFZA1 DTS，feeds 来自 OpenWrt packages 与 LuCI。按 [crysister 软件源](https://github.com/crysister/rtl9617c-packages/tree/2060898603eca21a389ef62ac352f968ab7b55a5) 的 gitlink 独立锁定 rtl9617c-wfo、rtl9617c-pe-offload 和 luci-app-rtl9617c-pe。上游 rtw89-ap-firmware 包标为 Redistributable，WCPU 二进制不在本项目 GPL 授权范围内。公开分发镜像前需逐项核实二进制条款，并提供相应源码和构建材料。
