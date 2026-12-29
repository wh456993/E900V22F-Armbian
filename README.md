# E900V22F-Armbian v2.0

创维 **E900V22F**（中国移动“移动高清盒子6”，Amlogic **S905L3SB**，2GB RAM / 8GB eMMC，内置 100M 有线网口）刷入 **Armbian** 并配置旁路由分流的实测手册、DTB 与配套脚本。

基于单台设备实测整理（Armbian 27.02.0 / Debian 13 trixie / 内核 6.18.68-ophub），已完成完整脱敏，不含任何口令、Token、订阅链接或真实设备标识。

## 核心内容

- **刷机与固化**：从原厂 Android 9（root/adb）引导 Armbian，通过 `armbian-install`（机型 ID 126，ext4）写入内置 eMMC，实现脱离 U 盘独立启动。
- **内置网口 `eth0` 修复**：提供可用的 `board-phy-pwrc.dtb`（mod22 系）及 `gxlx3-eth-fix` 运行时寄存器初始化脚本（ETH_PLL / PRG_ETH0），解决主线 `meson8b-dwmac` 报 `Failed to reset the dma` 的问题，恢复 100Mbps 全双工连接。
- **旁路由与 DHCP 分流**：配合 `mihomo` TPROXY 与 `dnsmasq`，将 `fake-ip` 段（`192.168.1.64/26`）放入 LAN 子网，实现境内直连光猫、境外走代理，并附 `arp_ignore` 被系统重置为 1 的修复配置。

## 目录结构

- `docs/`：刷机与固化主手册、网口驱动修复原理、旁路由与 DHCP 分流说明
- `dtb/`：在用的 `board-phy-pwrc.dtb`、反编译 dts、历史对照版及 `SHA256SUMS`
- `scripts/`：`gxlx3-eth-fix` 与 `mihomo-tproxy` 脚本及 systemd 服务单元
- `config-examples/`：`dnsmasq`、`uEnv.txt`、`mihomo` 与 `sysctl` 配置示例

## 使用提示

- 不同 PCB 批次、PHY 或 U-Boot 环境可能存在差异，操作前请先核对兼容性说明与 `SHA256SUMS`。
- 首次登录后请立即修改默认 root 密码，并将配置中的占位符（UUID、管理口令、mihomo `secret`）替换为自己的值。
- `gxlx3-eth-fix.py` 通过 `/dev/mem` 直接写寄存器，仅在本机配置上验证通过，请勿直接套用到其他板型。
- 本版文档中光猫型号及部分参考链接仍在核对补全，欢迎通过 PR 补充实测反馈与出处。

## 许可证

- 本项目文档与脚本以 **Apache License 2.0** 发布，全文见 `LICENSE`。
- `dtb/board-phy-pwrc.dts`（及由其编译的 `board-phy-pwrc.dtb`）派生自 Linux 内核源码树中的设备树文件，分发时请保留其 GPL-2.0 归属与署名。
