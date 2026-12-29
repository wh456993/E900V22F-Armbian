#!/bin/sh
# 开机/手动修复 GXLX3 板载 eth0：等待网卡出现 -> down -> 写 eth_pll -> up
# 需要 root。用法：gxlx3-eth-fix.sh   （NetworkManager 会在 eth0 up 后自动 DHCP）
set -u
WAIT=${1:-300}
i=0
while [ ! -e /sys/class/net/eth0 ] && [ "$i" -lt "$WAIT" ]; do
    sleep 0.1
    i=$((i + 1))
done
if [ ! -e /sys/class/net/eth0 ]; then
    echo "eth0 not found, skip" >&2
    exit 0
fi
ip link set eth0 down
sleep 0.2
/usr/bin/python3 /usr/local/sbin/gxlx3-eth-fix.py
ip link set eth0 up
exit 0
