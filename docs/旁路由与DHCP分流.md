# 旁路由与 DHCP 分流（E900V22F + Armbian）

本文件展开 `docs/刷机与固化手册.md` §7：目标、可用做法、**Option 121 的真实角色**、地址规划修订、以及踩过的坑。
所有结论均为**单台设备 2026-12-30 实测**；未验证项已标注。

---

## 1. 目标

- 家庭内**所有**设备（不按 MAC 白名单）自动生效：连上网络即拿到盒子的 DNS
- 境外流量走代理，境内流量**直连光猫（192.168.1.1）**，不经过盒子的 100M 网口
- 盒子重启/断网恢复后自动还原，不依赖外部 U 盘或手机

## 2. 拓扑

```
光猫（网关 192.168.1.1，DHCP 已关）
  ├─ 盒子 192.168.1.2  ← 唯一 DHCP 服务器 + DNS（mihomo fake-ip）+ 代理
  ├─ 各终端设备（DHCP 动态池，见 §4）
  └─ FTTR 子网关 192.168.1.218（桥接；管理地址，需静态保留）
```

不可用方案备忘：

- 光猫**不支持**自定义下发网关/DNS（只有 lanIp / subnetMask / dhcpEnbl / pool）→ 只能关掉光猫 DHCP，让盒子当 DHCP 服务器
- 客户端网关=盒子（全部流量过盒子）虽简单，但境内也被 100M 网口卡死，且违背"境内直连"目标（早期方案，已弃用）

## 3. 三种让「境外进盒子」的思路对比

| 思路 | 结果 |
|---|---|
| A. 客户端网关=盒子，盒子里按规则分流（cn→DIRECT） | 境内物理上仍过盒子 100M 口，**不行** |
| B. 客户端网关=光猫，靠 DHCP Option 121 把 fake-ip 段指向盒子 | 只有实现 121 的客户端可用；本机 Android 实测不实现（见 §5）→ **不能作为核心依赖** |
| C. 客户端网关=光猫，fake-ip 段放进 LAN 网段（同子网）→ 客户端直接 ARP → 盒子应答 → TPROXY | **本仓库采用**，实测可用，不依赖 121 |

> 补充：把 fake-ip 段设为 `198.18.0.0/16`（不在 LAN 子网）时，必须依赖 A 或 B 才能把流量送到盒子；这正是当初从 198.18/16 改成 LAN 段的原因。

## 4. DHCP 地址规划（修订）

**现状（实测，待修订）**

| 项 | 值 |
|---|---|
| dnsmasq 动态池 | `192.168.1.128–192.168.1.220` |
| FTTR 子网关管理地址 | `192.168.1.218`（**落在动态池内**，DHCP 动态分配，无保留） |
| mihomo fake-ip 段 | `192.168.1.64/26`（64–127） |
| 光猫 / 盒子 | `192.168.1.1` / `192.168.1.2` |

问题：`.218` 这类固定用途地址落在动态池中，存在被其他设备先租走的风险；修改池子时必须同时处理保留地址。

**建议规划（尚未在设备上应用；本仓库只改文档）**

| 地址段 | 用途 | 说明 |
|---|---|---|
| `192.168.1.1` | 光猫（网关） | 保持 |
| `192.168.1.2` | 盒子（静态） | 保持 |
| `192.168.1.3–63` | 手工静态设备预留 | NAS/打印机/摄像头等 |
| `192.168.1.64–127` | mihomo fake-ip（`/26`） | **禁止**静态或 DHCP 分配 |
| `192.168.1.128–199` | DHCP 动态池 | dnsmasq `dhcp-range` |
| `192.168.1.200–239` | 静态保留段 | 含 `192.168.1.218` 子网关，用 `dhcp-host=<MAC>,192.168.1.218` 固定 |
| `192.168.1.240–255` | 预留 | — |

应用注意：

- 已存在租约在续租前不会变（租约 12h，T1=6h），改池前先确认没有静态设备落在新动态池内
- 应用后要交叉检查三块区域不重叠：fake-ip 段、DHCP 动态池、静态/保留
- 示例配置见 `config-examples/etalab.conf`

## 5. Option 121 到底做什么（重点）

**定义**：选项 121（Classless Static Route，RFC 3442）是 DHCP 服务器随租约下发**附加静态路由**的机制。客户端若实现了它，会把诸如「`192.168.1.64/26` via `192.168.1.2`」的条目装进路由表；**不实现就忽略**。是否实现由客户端 DHCP 栈决定，不能默认所有系统都支持。

**本机观察（只对这一台 Android/HyperOS 设备成立）**

- DHCP 请求的参数列表（option 55）中没有 121（只请求 1/3/6/15/26/28/51/58/59/43/114/108）
- 服务器用 `dhcp-option-force=121,…` 强推后，客户端 `LinkProperties` 的路由里**没有** `192.168.1.64/26`，只有 `192.168.1.0/24` 和 `default via 192.168.1.1`
- 结论：该客户端不执行 121

**当前方案并不依赖它**，完整链路：

1. mihomo `dns.fake-ip-range = 192.168.1.64/26`（落在客户端 LAN 网段 `192.168.1.0/24` 内）
2. 客户端解析境外域名 → 得到该段内地址（如 `.74`）→ 认为同子网 → **对该 fake IP 发起 ARP**
3. 盒子在 eth0 上应答这个 ARP（`ip route replace local 192.168.1.64/26 dev eth0 table local` + `arp_ignore=0`）
4. 帧直接到盒子 MAC → mangle `PREROUTING`（fake-ip 段优先 TPROXY）→ mihomo 用 fake-ip 反查域名 → 代理出站
5. 境内域名 → 盒子 DNS 返回真实 IP（cn-domain 走国内 DoH）→ 默认路由直出光猫

因此：

- **对会执行 121 的系统**：`dhcp-option-force=121,192.168.1.64/26,192.168.1.2` 只是冗余（效果与 on-link ARP 一致）
- **对不执行 121 的系统**：靠 on-link ARP 仍然可用 —— **核心能力不依赖 121**
- 这也不等于"所有 Android 都不支持 121"，只说明这台设备不支持；其它系统（Windows / macOS / iOS / 其它 Android 版本）**未验证**

**配置残留（待修正，本次未改设备）**：盒子上 `/etc/dnsmasq.d/etalab.conf` 的 121 行仍写着旧的 `198.18.0.0/16`，已不承担功能。建议删掉或改成 `192.168.1.64/26`；仓库 `config-examples/etalab.conf` 用修正后的写法。

## 6. 盒子侧配置要点

### 6.1 dnsmasq（DHCP + DNS 下发）

- `port=0`（DNS 由 mihomo 在 53 端口提供）、`interface=eth0`、`bind-interfaces`、`dhcp-authoritative`
- 下发：`option:router=192.168.1.1`（光猫）、`option:dns-server=192.168.1.2`（盒子）
- 租约/日志放 eMMC（`/var/lib/etalab`、`/var/log/etalab`），避免 U 盘掉线影响 DHCP
- `dnsmasq.service.d/10-eth0.conf`：等 eth0 / NetworkManager，避免开机抢先绑定失败

### 6.2 mihomo DNS

```yaml
dns:
  enable: true
  listen: 192.168.1.2:53
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 192.168.1.64/26
  fake-ip-filter:
    - rule-set:cn-domain
    - +.lan
    - +.local
    - localhost
    - +.localhost
    - +.msftconnecttest.com
    - +.msftncsi.com
    - +.stun.*.*
    - +.stun.*.*.*
  nameserver-policy:
    rule-set:cn-domain:
      - https://dns.alidns.com/dns-query
      - https://doh.pub/dns-query
```

规则尾部（实测）：

```
# …省略…
- RULE-SET,cn-domain,DIRECT
- RULE-SET,cn-ip,DIRECT
- "MATCH,🚀 节点选择"
```

（完整 rule-providers / 节点组请用你自己的订阅配置；**订阅链接与 secret 不入库**。）

### 6.3 TPROXY 脚本（`scripts/mihomo-tproxy.sh`）

- `ip route replace local 192.168.1.64/26 dev eth0 table local` —— 让内核把这网段当本机地址，从而应答 ARP
- `sysctl net.ipv4.conf.eth0.arp_ignore=0`
- mangle 链 `MIHOMO_MARK`：**最前面**先对 `-d 192.168.1.64/26` 的 tcp/udp 做 TPROXY（必须排在 `192.168.0.0/16 RETURN` 之前，否则被当作私有网段放过）
- 其余：私有/广播网段 RETURN、`ip rule add fwmark 1 lookup 100`、`ip route replace local 0.0.0.0/0 dev lo table 100`、`POSTROUTING MASQUERADE`
- **dummy 网卡方案不行**（`ip link add fakeip type dummy` + 地址）：dummy 是 NOARP，内核不应答 ARP（实测）

### 6.4 最阴的坑：arp_ignore 被改回 1

- Armbian 的 `/etc/sysctl.conf` 有 `net.ipv4.conf.default.arp_ignore=1` 与 `net.ipv4.conf.all.arp_ignore=1`
- 写 `all.*` 会传播到所有接口，于是开机几分钟内 eth0 的 `arp_ignore` 变回 1
- 现象：**境内正常，境外全部超时**（Claude / X / Google 都断），客户端 `ip neigh` 里 fake-ip 全是 `FAILED`
- 修法：`/etc/sysctl.d/99-zzz-etalab-fakeip.conf`（文件名要排在 `99-sysctl.conf`、`99-zz-armbian-tuning-profile.conf` 之后）：

```
net.ipv4.conf.default.arp_ignore = 0
net.ipv4.conf.all.arp_ignore = 0
net.ipv4.conf.eth0.arp_ignore = 0
```

- 验证：`sysctl -n net.ipv4.conf.eth0.arp_ignore` 应为 0，且重启几分钟后仍为 0

## 7. 验证方法（客户端侧）

```sh
ip -4 route get 223.5.5.5     # 应 via 192.168.1.1（光猫）
ping -c1 www.baidu.com        # 应解析为真实 IP
ping -c1 www.google.com       # 应为 192.168.1.64–127 内的 fake-ip
ip neigh show dev wlan0 | grep 192.168.1.7   # 应为 REACHABLE
curl -s https://api.ip.sb/ip  # 返回订阅节点出口 IP
```

盒子侧：

```sh
iptables -t mangle -S MIHOMO_MARK | head
ip route show table local | grep 192.168.1.64
curl -s -H "Authorization: Bearer <MIHOMO_SECRET>" http://127.0.0.1:9090/connections
# 期望：/connections 里只有境外连接；境内流量不出现在这里
```

## 8. 未验证 / 待补充

- 客户端是否支持 Option 121：仅 1 台 Android 观察，其它系统**未验证**
- IPv6：未接管；当时 `curl -6` 全失败，不构成绕过，但不能保证其他时间/网络
- `ipset`/`nftset` 版分流、TUN 模式：未做
- 客户端用自带 DoH/DoT、或直接 IP 访问境外：不经盒子 DNS，**不走代理**（未处理）
- 不在 `cn-domain` 规则集里的境内域名：会拿 fake-ip，仍经盒子但按 DIRECT 出站
- 上行/下行在盒子 100M 网口的实际吞吐上限：未单独测
