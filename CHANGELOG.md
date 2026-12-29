# CHANGELOG

## v2.0（2026-12-30）

### 安全 / 脱敏
- 删除 SSH 默认口令明文，改为「首次使用镜像出厂凭据登录后立即改密」
- 真实 MAC 换为示例值 `02:00:00:00:00:02`；真实 rootfs UUID 与 U 盘卷 UUID 换为占位符 `<ROOTFS_UUID>`、`<USB_VOLUME_UUID>`
- 删除真实代理出口 IP，改为「应返回你订阅节点的出口 IP」
- 删除 mihomo `secret`、Bearer Token 明文与订阅相关配置，改为占位符，并提示不要入库
- 光猫管理接口示例改为 `<ADMIN_USER>` / `<ADMIN_PASS>` 占位符
- 新增「脱敏自检」与提交前 grep 建议

### 文档与规划修订
- **DHCP 地址规划**：指出 `192.168.1.218`（FTTR 子网关）落在原动态池 `128–220` 内的冲突风险；给出修订规划：动态池 `128–199`、静态保留 `200–239`（`.218` 用 `dhcp-host` 固定）、fake-ip `64–127`、静态手配 `3–63`
- 补充 Option 121 兼容性说明：说明 121 的静态路由下发、fake-ip 同网段寻址、客户端 ARP 与盒子端 TPROXY 四者的分工；将 121 的支持情况限定在实测设备（Android/HyperOS），其余系统标为未验证
- 注明 `etalab.conf` 中遗留的旧 Option 121 行（`198.18.0.0/16`），示例配置已更新为 `192.168.1.64/26`
- 新增「适用范围与实测边界」+ 兼容性表（实测通过 / 部分验证 / 未验证）
- 扩展故障恢复与安全：eMMC 写入失败与中断、DTB 错误无法启动、串口救援、SSH 安全配置、调试入口收紧、`/dev/mem` 权限与风险
- 新增参考来源与致谢（无法确认的链接标「待补充/待核对」）
- 调整 §5 对 pinctrl 的描述，仅保留实测现象与排查结论
- 寄存器参数（ETH_PLL / CNTL1 / CNTL2 / PRG_ETH0）保持不变

### 许可与发布
- 许可证定为 Apache License 2.0（`LICENSE` 为官方全文）
- README 改为对外介绍页

### 仓库结构
- 新增 `README.md`、`CHANGELOG.md` 与 `LICENSE`（Apache License 2.0）
- 拆出 `docs/网口驱动修复原理.md`、`docs/旁路由与DHCP分流.md`
- 落地真实文件：`dtb/`（dtb + 反编译 dts + `SHA256SUMS`）、`scripts/`（eth 修复与 tproxy 脚本、systemd 单元）、`config-examples/`

## v1.0 — 内部版（2026-12-30）

- 初版手册：设备信息、刷机流程、eth0 修复（DTB + 寄存器）、踩坑速查表、旁路由与 DHCP 分流简述
