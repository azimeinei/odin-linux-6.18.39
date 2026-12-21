# Build Linux v6.18.39 for Odin

Requirements: Linux/Ubuntu, clang/LLVM/lld, bc, bison, flex, libssl-dev, libelf-dev, pahole, dtc, Python 3.

```sh
curl -fL --retry 5 https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.39.tar.xz -o linux-6.18.39.tar.xz
printf '%s  %s\n' a7a7e3d2ae9d95e74197223a8d4eb5f6be7aac21b6e6de27e9685d001c1f8cb0 linux-6.18.39.tar.xz | sha256sum -c -
tar -xf linux-6.18.39.tar.xz
python3 tools/apply_odin_board.py linux-6.18.39
mkdir -p linux-6.18.39/out-odin
python3 linux-6.18.39/tools/odin_audit_dts_port.py
python3 linux-6.18.39/tools/odin_apply_minimal_config.py linux-6.18.39/out-odin/.config
make -C linux-6.18.39 ARCH=arm64 LLVM=1 O=out-odin olddefconfig
python3 linux-6.18.39/tools/odin_validate_minimal_config.py linux-6.18.39/arch/arm64/configs/odin_6.18.39_minimal.config
make -C linux-6.18.39 -j"$(nproc)" ARCH=arm64 LLVM=1 O=out-odin Image.gz dtbs
```

The workflow currently builds the kernel and board DTB only. To make a boot image for the handset, use the user's local stock boot v3 backup and local AVB tooling; do not put those private stock images into this repository or artifact.

The board-apply step leaves upstream `arch/arm64/mm/proc.S` unchanged by default. The earlier CPACR_EL1/MDSCR_EL1 deferral is an experiment, not part of the baseline; reproduce it only by passing `--defer-early-sysregs` to `apply_odin_board.py`.

The `--mask-early-debug` workflow option is a separate, opt-in handoff experiment. It adds `msr daifset, #8` and `isb` before the first `primary_entry` call and verifies the assembled instruction in the artifact disassembly. It is not included in the default build or a confirmed boot fix. Do not combine it with unrelated experiments when using it to diagnose the incoming debug-mask state.

Before `fastboot boot`, confirm stock `uname`, userdata readability, correct active slot, boot image header and AVB footer. Do not flash partitions during first tests.
