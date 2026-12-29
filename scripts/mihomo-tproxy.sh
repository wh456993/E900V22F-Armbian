#!/bin/sh
# mihomo TPROXY 旁路由规则 (E900V22F)
# 客户端网关 = 光猫 192.168.1.1（境内直连不走盒子），DNS = 盒子
# 盒子只接管 fake-ip 段 192.168.1.64/26（境外域名解析到这里，客户端视为同网段直达盒子）
set -e
CH=MIHOMO_MARK
FAKE=192.168.1.64/26
start() {
  sysctl -q -w net.ipv4.ip_forward=1
  sysctl -q -w net.ipv4.conf.all.rp_filter=2 || true
  sysctl -q -w net.ipv4.conf.eth0.rp_filter=2 || true
  sysctl -q -w net.ipv4.conf.eth0.arp_ignore=0 || true
  ip link del fakeip 2>/dev/null || true
  # 让内核把 fake-ip 段当作本机地址，从而回答同网段客户端的 ARP 请求
  ip route replace local $FAKE dev eth0 table local
  iptables -t mangle -N $CH 2>/dev/null || true
  iptables -t mangle -F $CH
  # fake-ip 段优先拦截，必须在私有网段 RETURN 之前
  iptables -t mangle -A $CH -d $FAKE -p tcp -j TPROXY --on-port 7893 --tproxy-mark 0x1/0x1
  iptables -t mangle -A $CH -d $FAKE -p udp -j TPROXY --on-port 7893 --tproxy-mark 0x1/0x1
  for n in 0.0.0.0/8 10.0.0.0/8 127.0.0.0/8 169.254.0.0/16 172.16.0.0/12 192.168.0.0/16 224.0.0.0/4 240.0.0.0/4 255.255.255.255/32; do
    iptables -t mangle -A $CH -d $n -j RETURN
  done
  iptables -t mangle -A $CH -p tcp -j TPROXY --on-port 7893 --tproxy-mark 0x1/0x1
  iptables -t mangle -A $CH -p udp -j TPROXY --on-port 7893 --tproxy-mark 0x1/0x1
  iptables -t mangle -A PREROUTING -i eth0 -j $CH
  ip rule add fwmark 1 lookup 100 2>/dev/null || true
  ip route replace local 0.0.0.0/0 dev lo table 100
  iptables -t nat -C POSTROUTING -s 192.168.0.0/16 -o eth0 -j MASQUERADE 2>/dev/null || iptables -t nat -A POSTROUTING -s 192.168.0.0/16 -o eth0 -j MASQUERADE
  echo "tproxy started"
}
stop() {
  iptables -t mangle -D PREROUTING -i eth0 -j $CH 2>/dev/null || true
  iptables -t mangle -F $CH 2>/dev/null || true
  iptables -t mangle -X $CH 2>/dev/null || true
  ip route del local $FAKE dev eth0 table local 2>/dev/null || true
  ip rule del fwmark 1 lookup 100 2>/dev/null || true
  ip route flush table 100 2>/dev/null || true
  iptables -t nat -D POSTROUTING -s 192.168.0.0/16 -o eth0 -j MASQUERADE 2>/dev/null || true
  echo "tproxy stopped"
}
case "$1" in start) start;; stop) stop;; *) echo "usage: $0 start|stop"; exit 1 ;; esac
