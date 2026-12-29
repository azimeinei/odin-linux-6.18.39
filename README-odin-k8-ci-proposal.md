# Odin 6.18.65 K8 read-only CI proposal

This workflow is maintained on the isolated branch
`odin-6.18.65-k8-readonly-round15-ufs`, not in the dirty
`odin-linux-6.18.39-repo` worktree. It has been pushed, but no successful cloud
build has run: dispatch `52447905533` stopped at firmware decode because all four
private Actions firmware secrets were empty. The local Round40 build below is
the current successful exact-config build evidence.

## Included files

- `.github/workflows/build-odin-6.18.65-k8-readonly.yml`: manual-only build
  proposal. It installs the pinned-compatible Odin DTS (SHA-256
  `4e51acf2ac1687d7fbe8fbc7a8799779128acaebf3bbababf6787d78d28de75d`), applies
  the exact-source patch and seven-symbol Round 15 seed, checks the resolved
  config SHA after `olddefconfig`, verifies K8 guards/firmware, builds
  Image/DTB/vmlinux/modules, and uploads only a non-sensitive report.
- `ci/k8/odin-6.18.65-k8-verified.patch`: exact-source patch exported from the
  successful local build worktree. It includes the Odin DTB Makefile entry.
- `ci/k8/odin-6.18.65-k8.config`: config used by the successful local build;
  expected SHA-256:
  `d95c1137b484365cbdd4e0c03a516ef1baadd45464350cc200b9d097963f938f`.
- `ci/k8/verify_odin_k8_config.py` and
  `ci/k8/verify_odin_k8_readonly_paths.py`: corrected validators.
- `ci/k8/apply_round15_minimal_ufs_config.py`: hash-checked seven-symbol seed
  helper; Round 40 `olddefconfig` output SHA-256 was
  `fb0eacfebe090d107d62332b15debd8843aa32ed71b572c30adfeb9a672ca545`.

## Required secret setup

The plaintext firmware is intentionally **not** included in this bundle.
Before dispatch, a repository administrator must configure four Actions secrets:
`ODIN_K8_FTB_ZLIB_1` through `ODIN_K8_FTB_ZLIB_4`, containing the validated
compressed private K8 firmware payload. A read-only check on 2026-12-28 found
all four names absent; therefore this workflow is **not currently runnable**.
Do not place plaintext firmware in a public repo or uploaded artifact.

## Provenance and safety limits

The first GitHub K8 run `52219681887` used a config artifact with
`CONFIG_MACH_XIAOMI_VENUS=y` and `CONFIG_USB_DWC3_MSM=y`; it does not reproduce
the local Odin config. Follow-up run `52447905533` checked out pinned source but
failed before config/build because all four private firmware secrets were empty.
The current repo worktree contains unrelated uncommitted changes and is
ahead/behind `origin/main`; leave it untouched. The workflow applies the patch
and config in a **fresh worktree** at the pinned source commit. Latest branch
commit after Round40 reproducibility correction: `4d771ebff3b09cffe5723c9e2db11f9858bd33fa`.

This proposal contains no phone command. It does not prove WALT runtime,
camera-frame delivery, fingerprint authentication, FTS sensing initialization,
or controller-NVM safety. A Round40 local candidate received one RAM-only boot
probe but stayed in fastboot; stock was restored. No persistent flash or
controller write is permitted.
