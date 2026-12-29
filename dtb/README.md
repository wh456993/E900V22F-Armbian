# dtb/ — 设备树文件

本目录只包含在单台 E900V22F（S905L3SB）上实际用过的文件，没有编造内容。

| 文件 | 状态 | 说明 |
|---|---|---|
| `board-phy-pwrc.dtb` | **在用（实测可用）** | mod22 系 DTB，改自 amlogic m302a，提供内置 100M PHY 描述（mdio_mux 0.1:08，phy-id `0181.4400`，max-speed 100，reset-gpios，10ms/50ms 时序，`rmii-mc-val=0x4be04`） |
| `board-phy-pwrc.dts` | 参考 | 由上面的 **dtb 反编译** 得到（`dtc -I dtb -O dts board-phy-pwrc.dtb -o board-phy-pwrc.dts`），不是原始编辑稿 |
| `board.dts` | 历史（无效） | 第一版（旧名 `board.dtb`）：只在 dts 层面补了 `pll_val/analog_val/internal_phy` 等属性，主线驱动不读，**仍然 `Failed to reset the dma`**；留作对照 |
| `SHA256SUMS` | — | 上述文件的校验值 |

校验：

```sh
cd dtb && sha256sum -c SHA256SUMS
```

当前值（2026-12-30 采集）：

```
3bb7f9d06147b956fdf6a768b0596347c95f14edf42b56fc78084ac4c1a411f1  board-phy-pwrc.dtb
43008895889208e825d70f6e9cbf4eed3ffe886a3f312002882d1bc885b14f06  board-phy-pwrc.dts
14eacc29ed0b3f366a963a0c630069855c77ea3880b3d82ab1af5055bffe3950  board.dts
```

## 来源与待补充

- 基础 DTB 来自社区（ophub 项目 issue 中的 dts，编号记忆为 #3769），**原始链接与作者待补充**
- 目前没有保留「官方 `m302a` / `e900v22e` dts」到 `board-phy-pwrc.dts` 的逐步 diff，**待补充**
- 反编译得到的 `reset-gpios` 里 phandle 数字是 gpio 控制器索引，**不能直接当 GPIO 编号使用**；需要真值请对照原始 dts
- 未验证：其他 PCB 批次 / 其他 PHY 型号能否直接使用此 DTB
