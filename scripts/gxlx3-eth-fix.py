#!/usr/bin/env python3
"""GXLX3 (S905L3B) 板载 RMII 内部 PHY 以太网 eth_pll 寄存器修复。

适用：中兴 B860AV5.1-M2（Amlogic S905L3B / GXLX3，Armbian 6.18 主线驱动）。
根因：主线 meson8b-dwmac / gxl-mdio-mux 不会像原厂 g12a-eth-dwmac 驱动那样
初始化 ETH_PLL 模拟寄存器（0xc883a000+0x44..0x88）。缺少该初始化时
DMA 软复位（DMA_BUS_MODE.SWR，0xc9411000 bit0）永远读回 1，
表现为 "Failed to reset the dma" + 每 5s "NETDEV WATCHDOG: transmit queue 0 timed out"。

用法：必须在 `ip link set eth0 down` 之后、`ip link set eth0 up` 之前运行。
本脚本只写寄存器（/dev/mem），不改网络配置。
"""
import mmap
import os
import struct
import sys
import time

ETH_PLL = 0xC883A000      # ETH_PLL / 模拟控制寄存器块
PRG_ETH0 = 0xC8834540     # HHI 以太网配置寄存器 (mc_val)
DEV_MEM = "/dev/mem"


def _write32(addr, val):
    fd = os.open(DEV_MEM, os.O_RDWR | os.O_SYNC)
    try:
        base = addr & ~0xFFF
        off = addr - base
        mem = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED,
                        mmap.PROT_READ | mmap.PROT_WRITE, offset=base)
        try:
            mem[off:off + 4] = struct.pack("<I", val & 0xFFFFFFFF)
        finally:
            mem.close()
    finally:
        os.close(fd)


def _read32(addr):
    fd = os.open(DEV_MEM, os.O_RDONLY | os.O_SYNC)
    try:
        base = addr & ~0xFFF
        off = addr - base
        mem = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ,
                        offset=base)
        try:
            return struct.unpack("<I", mem[off:off + 4])[0]
        finally:
            mem.close()
    finally:
        os.close(fd)


def fix_eth_pll():
    p = ETH_PLL

    # 1) 复位到已知基值（与原厂驱动 dwmac_meson_cfg_pll 前的状态一致）
    _write32(p + 0x40, 0)
    _write32(p + 0x44, 0x001884A0)
    _write32(p + 0x48, 0x00001D42)
    _write32(p + 0x4C, 0x00000038)
    for off in (0x50, 0x54, 0x58, 0x5C, 0x60, 0x80, 0x84, 0x88):
        _write32(p + off, 0)

    # 2) PLL 起振序列：原厂 pll_val = <0x608200a0 0xea002000 0x150>/analog_version=1
    _write32(p + 0x44, 0x608200A0)
    _write32(p + 0x48, 0xEA002000)
    _write32(p + 0x4C, 0x00000150)
    _write32(p + 0x50, 0x00000000)
    _write32(p + 0x44, 0x708200A0)
    time.sleep(0.002)
    _write32(p + 0x44, 0x508200A0)
    _write32(p + 0x4C, 0x00000110)

    # 3) 模拟偏置（原厂 analog_val = <0x20200000 0xc002 0x23>）
    _write32(p + 0x58, 0x20200000)
    _write32(p + 0x5C, 0x0000C002)
    _write32(p + 0x60, 0x00000023)

    # 4) PHY 控制：CNTL0 / CNTL1 / CNTL2
    #    CNTL1=0x54047（MII_MODE=RMII|ST_MODE=3|PHYADD=8；GXLX3 上 bit8 置位=0x54147 会掉载波）
    _write32(p + 0x80, 0x33010180)
    v = 0x00054047
    _write32(p + 0x84, v | 0x100)
    _write32(p + 0x84, (v | 0x100) & ~0x40000)
    _write32(p + 0x84, v)
    #    CNTL2=0x220（GXLX3 内部 PHY 选择/时钟源；0x260 会掉载波）
    _write32(p + 0x88, 0x00000220)

    # 5) HHI 以太网配置（原厂 DTS mc_val=<0x4be04>）
    _write32(PRG_ETH0, 0x0004BE04)

    # 6) 短暂等待 PHY 状态稳定
    time.sleep(0.05)


def main():
    if os.geteuid() != 0:
        print("must run as root", file=sys.stderr)
        return 1
    if not os.path.exists(DEV_MEM):
        print("%s not found" % DEV_MEM, file=sys.stderr)
        return 1
    fix_eth_pll()
    print("eth_pll fixed: +0x44=0x%08x +0x48=0x%08x +0x4c=0x%08x +0x84=0x%08x "
          "+0x88=0x%08x PRG_ETH0=0x%08x" % (
              _read32(ETH_PLL + 0x44), _read32(ETH_PLL + 0x48),
              _read32(ETH_PLL + 0x4C), _read32(ETH_PLL + 0x84),
              _read32(ETH_PLL + 0x88), _read32(PRG_ETH0)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
