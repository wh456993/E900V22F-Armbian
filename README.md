# E900V22F-Armbian

创维 **E900V22F**（Amlogic **S905L3SB**，2GB RAM / 8GB eMMC，内置 100M 网口）刷 **Armbian** 并做旁路由分流的实测记录、脚本与 DTB。

> 基于**单台设备**的实测，仅供同型号/同批次参考；其他 PCB 批次、PHY 配置、U-Boot 环境都可能不同，不保证直接适用。

## 内容

| 文件 | 说明 |
|---|---|
| `docs/刷机与固化手册.md` | 主手册：设备信息、整体路线、Step-by-Step 刷机、踩坑表、故障恢复与安全、参考来源 |
| `docs/网口驱动修复原理.md` | S905L3SB 内置 100M PHY 在主线下 "Failed to reset the dma" 的根因、DTB + ETH_PLL 寄存器修复 |
| `docs/旁路由与DHCP分流.md` | DHCP 分流思路对比、Option 121 的真实作用、地址规划修订、TPROXY/arp_ignore 坑 |
| `dtb/` | 在用的 `board-phy-pwrc.dtb`（含反编译 dts）、无效历史版 dts、`SHA256SUMS`、`README` |
| `scripts/` | `gxlx3-eth-fix.py` / `.sh` / `.service`、`mihomo-tproxy.sh` / `mihomo-tproxy.service`、`mihomo.service` |
| `config-examples/` | `etalab.conf`（dnsmasq 示例，含修订后的地址规划）、`uEnv.txt.example`、`mihomo-fakeip-snippet.yaml`、`99-zzz-etalab-fakeip.conf` |
| `CHANGELOG.md` | 版本变更 |
| `LICENSE` | 许可证（**当前待作者选定**） |

## 快速指引

1. 先读 `docs/刷机与固化手册.md` 的 §0.1「适用范围与实测边界」与兼容性表；
2. 按 §4 Step 1–8 操作（DTB 与 uEnv 一定要一起改）；
3. 网口不工作 → `docs/网口驱动修复原理.md`；
4. 要做旁路由/DHCP 分流 → `docs/旁路由与DHCP分流.md`，**务必看 §6.4 的 arp_ignore 坑**。

## 已验证 vs 未验证（摘要）

- 实测通过：U 盘启动（mod22 DTB）、DTB + ETH_PLL 寄存器修复内置 eth0（100Mbps/Full）、`armbian-install` 机型 ID 126 写 eMMC 后独立启动、mihomo TPROXY + fake-ip 放 LAN 网段的分流
- 部分验证：客户端对 DHCP Option 121 的处理（仅 1 台 Android）、2.4G/5G Wi-Fi 吞吐（仅 1 台手机）
- 未验证：其他 PCB 批次/PHY/U-Boot、USB 千兆网卡、IPv6 代理、eMMC 分区表被彻底破坏后的手工重建

完整清单见主手册 §0.1。

## 安全与脱敏

- 本仓库**不包含**任何真实口令、Token、订阅链接、真实 MAC/UUID/代理出口 IP；示例值均为占位符或示例。
- 首次登录后请立刻修改 root 密码；`mihomo` 的 `secret` 请用强随机值。
- 直接写 `/dev/mem` 寄存器（`gxlx3-eth-fix.py`）必须 root，且有导致系统异常的风险，详见主手册 §8.6。

## 内部资料目录（不入库）

`internal/` 只在本机保留，已在 `.gitignore` 中排除，**不要提交到公开仓库**。里面是带真实设备标识/口令/订阅信息的原始材料：

- 早期诊断与实施报告（`E900-ETH-DIAG-01…`、`E900-ETH-FIX-01/02…`、`E900-MIHOMO-03…`）
- 内部版 v1 手册、原始信息汇总、工作汇报
- `E900-ETH-FIX-01备份/`（当时的 `board.dtb`、`eth-rmii-fix.*`、`uEnv.txt`、`zImage`/`uInitrd`）
- `e900-eth-fix.tar`：修复期间的工作目录打包（`dtb-work/` 含 `board-phy.dts` 中间版本与 `regdump*.py`、参考驱动 `ref/`、内核源码树与 tarball、`mihomo-config.yaml`/`sub.yaml`），解包可对照
- 镜像 `armbian-e900v22e.img(.gz)`

如需把其中某份材料公开，请先单独脱敏（MAC/UUID/口令/订阅/出口 IP）后再移出 `internal/` 并入库。

## 许可证

见 `LICENSE`（**待作者选定**）。
其中 `dtb/board-phy-pwrc.dts` 源自 Linux 内核源码树（GPL-2.0）的派生文件，`scripts/` 内脚本为本项目原创；对外发布前请确认相应许可证与署名。

## 待补充清单

- [ ] `LICENSE` 选定并生效
- [ ] ophub issue #3769 的准确链接/编号核对
- [ ] mod22 DTB 的原始作者、原始 dts 链接
- [ ] `board-phy-pwrc.dts` 相对官方 `m302a`/`e900v22e` dts 的 diff
- [ ] 本机 PCB 批次/丝印记录（如有）
- [ ] 其他板型的实测反馈
