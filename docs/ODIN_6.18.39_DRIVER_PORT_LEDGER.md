# Odin stock 5.4 -> Linux 6.18.39 driver ledger

This ledger records API-level reuse decisions. It intentionally does not copy vendor 5.4 source into the mainline tree.

| Stock hardware path | v6.18.39 mainline implementation | Odin-specific work |
|---|---|---|
| ARM64 entry / PSCI / GIC / timer | `arch/arm64`, PSCI, ARM architected timer, GICv3 | Keep mainline; validate DT memory/reserved-memory and UEFI/PE handoff |
| GCC / DISPCC / GPUCC / VIDEOCC | `drivers/clk/qcom/gcc-sm8350.c`, `dispcc-sm8250.c`, `gpucc-sm8350.c`, `videocc-sm8350.c` | DT supplies and status only |
| RPMh / command DB / SPMI | `drivers/soc/qcom/rpmh*`, `cmd-db.c`, mainline SPMI/PMIC | DT regulator nodes and stock resource IDs |
| GENI / QUP / UART/I2C/SPI | `drivers/soc/qcom/qcom-geni-se.c`, `drivers/tty/serial/qcom_geni_serial.c`, `drivers/i2c/busses/i2c-qcom-geni.c`, `drivers/spi/spi-geni-qcom.c` | Use mainline `geni-se-qup` nodes; board pinctrl/console only |
| UFS / ICE / QMP UFS PHY | `drivers/ufs/host/ufs-qcom.c`, `ufshcd-pltfrm.c`, `ufs-qcom-ice.c`, mainline QMP UFS PHY | Enable `ufs_mem_hc`/`ufs_mem_phy`, supplies, reset GPIO, interconnects |
| LLCC | `drivers/soc/qcom/llcc-qcom.c` `sm8350_data[]` and `qcom,sm8350-llcc` | No separate vendor Lahaina driver; verify stock slice IDs |
| Interconnect | mainline `drivers/interconnect/qcom/sm8350.c` and provider DT | Map UFS/USB paths from stock DT inventory |
| DWC3 / USB | mainline `drivers/usb/dwc3/dwc3-qcom.c`, QMP USB PHY | `usb_1`, role-switch, PMIC GLINK endpoint and HS PHY properties |
| PMIC GLINK / UCSI | mainline `drivers/usb/typec/ucsi/ucsi_glink.c` (`qcom,sm8350-pmic-glink`) | Keep connector endpoints; schema-check node |
| Reserved memory | mainline reserved-memory bindings | Match stock `removed_region@d8800000` exactly: 160 MiB; no experimental ramoops in baseline |

## Explicitly forbidden wholesale copies

- `drivers/clk/qcom-lahaina/*` from 5.4;
- old QTI UFS modules and vendor `module_layout` ABI;
- `dwc3-qcom-legacy.c`;
- vendor `msm_pm`, old idle assembly, and old GENI hacks;
- any vendor driver whose API does not match v6.18.39.
