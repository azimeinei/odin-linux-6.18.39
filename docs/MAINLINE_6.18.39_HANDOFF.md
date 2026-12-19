# Mainline v6.18.39 handoff

Completed this round:

- Official `linux-6.18.39.tar.xz` downloaded from kernel.org and extracted to `linux-6.18.39-mainline/`.
- Verified `VERSION=6`, `PATCHLEVEL=18`, `SUBLEVEL=39`.
- Confirmed mainline has SM8350 GCC/DISPCC/GPUCC/VIDEOCC, QCOM UFS, QMP PHY, GENI SE/I2C/SPI/serial, DWC3 QCOM and interconnect providers.
- Added `arch/arm64/boot/dts/qcom/sm8350-xiaomi-odin.dts` as an Odin board port reference and added `sm8350-xiaomi-odin.dtb` to the mainline QCOM DTB Makefile.
- Rewrote the vendor-only `&pcie0_port0` reference into mainline's `&pcie0 { pcie@0 { ... } }` layout.
- Offline checks: all 109 DTS label references resolve in mainline QCOM DTS files; all six included PMIC/SoC DTSI files exist; braces and parentheses are balanced.
- Added `arch/arm64/configs/odin_6.18.39_minimal.config`; removed symbols absent from mainline (SPS, GLINK_PKT/SPSS, SMP2P_SLEEPSTATE, LAHAINA_LLCC, QTI UFS crypto, QMP UFS, QCOM ICE) instead of pretending they are mainline options.
- Added `tools/odin_apply_minimal_config.py` and `tools/odin_validate_minimal_config.py`. The overlay now passes a recursive mainline Kconfig symbol check (`62` overlay symbols, `0` missing).
- Installed pure-Python `pyfdt` and parsed the stock `vendor_boot_a.dtb.blob`; wrote `stock_boot_nodes_inventory.txt` and `stock_boot_nodes_values.txt` with the stock GCC/DISPCC/GPUCC/VIDEOCC, UFS/PHY, GENI, SPMI, LLCC and DWC3 node inventory and property values. `pylibfdt` could not build because MSVC build tools are absent, so this is an offline inventory only, not a dtc/schema validation.
- Mainline `sm8350.dtsi` already supplies the matching `sm8350-ufshc`, `sm8350-qmp-ufs-phy`, `sm8350-llcc`, `sm8350-dwc3`, `geni-se-qup`, GCC, RPMh and SPMI compatibles; the Odin DTS only needs board-specific supplies, reset GPIOs, status and USB role properties.
- Parsed stock reserved-memory values into `stock_reserved_memory_values.txt`; critical `removed_region@d8800000` is `0x0a000000` (160 MiB), with stock ADSP/SDSP/CDSP shared pools listed separately. The Odin DTS port now matches that 160 MiB region and removes the earlier experimental 2 MiB ramoops carveout from the baseline; pstore can be added later only as a verified overlay.
- Added `tools/odin_audit_dts_port.py`; it passes the offline static audit: 108 references, 0 missing labels, balanced braces/parentheses after stripping comments, and no legacy DWC3/Lahaina-compatible tokens. The reserved-memory node name is now also `memory@d8800000`, matching its stock base address.

Open issues before any boot test:

- The Odin DTS was copied from the earlier board description and needs schema/`dtc` compilation. It contains no `msm-bus`, `qcom,dwc-usb3-msm`, `qcom,ufshc`, or old QUP vendor properties; `qcom,sm8350-pmic-glink` is supported by mainline `ucsi_glink.c` but still needs schema validation.
- Mainline has an SM8350 LLCC slice table in `drivers/soc/qcom/llcc-qcom.c` and matches the stock Lahaina slice IDs/capacities. Use `CONFIG_QCOM_LLCC` and the mainline `qcom,sm8350-llcc` compatible; do not copy the old 5.4 `llcc-lahaina.c` driver.
- No local clang/LLD/WSL/Docker/dtc build environment is available. `pylibfdt` has no Windows wheel and `dtschema` falls back to a pylibfdt build requiring MSVC. GitHub Actions dispatch remains blocked by backend EOF/HTTP 422 despite enabled metadata.
- The phone has remained stock when last reachable; userdata has not been erased or formatted. All future tests remain RAM-only until a full build and AVB/header verification pass.
