# Xiaomi MIX 4 (Odin) Linux v6.18.39 mainline bring-up

This repository carries only the Odin board DTS/configuration overlay and build tooling. The kernel source is fetched at build time from the official Linux v6.18.39 release and checked against SHA-256 from kernel.org.

## Scope and safety

- Base: unmodified upstream Linux v6.18.39 archive.
- Port: Odin DTS using upstream SM8350 drivers; no wholesale 5.4 vendor driver imports.
- Build artifacts: `Image.gz`, Odin DTB, final config, checksums.
- No phone images, stock boot/vendor_boot, proprietary firmware, or userdata are stored here.
- CI never runs adb/fastboot and never flashes a device.
- First device test must be RAM-only: `fastboot boot <locally-packaged-image>`.

## Build

Use GitHub Actions → `Build Odin Linux 6.18.39` → Run workflow. The workflow fetches and verifies the upstream archive, applies the overlay, runs the static audits, builds the kernel/DTB, and uploads artifacts.

## Local build

See `docs/BUILD.md`.
