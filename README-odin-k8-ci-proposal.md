# Odin 6.18.65 K8 read-only CI proposal

This is a local proposal package only. It has not been copied to the dirty
`odin-linux-6.18.39-repo` worktree, committed, pushed, or dispatched.

## Included files

- `.github/workflows/build-odin-6.18.65-k8-readonly.yml`: manual-only build
  proposal. It applies the exact-source patch before building, uses the tested
  Odin config, checks its SHA-256 after `olddefconfig`, verifies the K8 guard
  and firmware, builds Image/DTB/vmlinux, and uploads only a non-sensitive
  report.
- `ci/k8/odin-6.18.65-k8-verified.patch`: exact-source patch exported from the
  successful local build worktree. It includes the Odin DTB Makefile entry.
- `ci/k8/odin-6.18.65-k8.config`: config used by the successful local build;
  expected SHA-256:
  `d95c1137b484365cbdd4e0c03a516ef1baadd45464350cc200b9d097963f938f`.
- `ci/k8/verify_odin_k8_config.py` and
  `ci/k8/verify_odin_k8_readonly_paths.py`: corrected validators.

## Required secret setup

The plaintext firmware is intentionally **not** included in this bundle.
Before dispatch, a repository administrator must configure four Actions secrets:
`ODIN_K8_FTB_ZLIB_1` through `ODIN_K8_FTB_ZLIB_4`, containing the validated
compressed private K8 firmware payload. A read-only check on 2026-12-28 found
all four names absent; therefore this workflow is **not currently runnable**.
Do not place plaintext firmware in a public repo or uploaded artifact.

## Provenance and safety limits

The most recent GitHub K8 run `52219681887` used a config artifact with
`CONFIG_MACH_XIAOMI_VENUS=y` and `CONFIG_USB_DWC3_MSM=y`; it does not reproduce
the local Odin config. The current repo worktree contains unrelated uncommitted
changes and is ahead/behind `origin/main`; leave it untouched until separately
reviewed. The patch must first be applied and checked in a **fresh worktree** at
the pinned source commit.

This proposal contains no phone command. It does not prove WALT runtime,
camera-frame delivery, fingerprint authentication, FTS sensing initialization,
or controller-NVM safety. Device testing remains separate and requires explicit
authorization for RAM-only boot; no persistent flash or controller write is
permitted.
