---
name: nedo
description: Use when asked whether the NeDO GPU cloth or soft-body solver runs on this machine, what compute tier the GPU gets, or how fast it is - run nedo-cli and report only real output.
version: 1.0.0
author: nedo-strix-rs contributors
license: Apache-2.0
metadata:
  lobotomy:
    tags: [nedo, gpu, vulkan, cloth, solver, benchmark]
    related_skills: [lobotomy-agent]
---

# nedo - GPU cloth and soft-body solver checks

## The rule

- **Report real output.** Quote what `nedo-cli info|parity|profile|bench` printed. Never reuse
  the upstream README table (measured on other GPUs) as a result for this machine.
- **Parity first.** A speed number means nothing unless `nedo-cli parity` printed `PARITY PASS`.
- **Name the tier.** `info` prints the compute tier (`wmma-16x16x16`, `f16+subgroup` or
  `f32`); state it next to every timing.
- **No GPU = say so.** If `info` finds no Vulkan adapter, report that and the driver hint; do
  not simulate numbers.

## Commands

- `nedo-cli info` - adapter, tier, cooperative-matrix configs.
- `nedo-cli parity` - 3-step numerical parity against the PyTorch reference.
- `nedo-cli profile` - per-stage GPU timings.
- `nedo-cli bench --steps N` - eight workloads (45.4K-triangle cloth, volumetric tets, 150K-vertex couture).
- Lobotomy Labs: slash `/nedo info|parity|profile|bench [--steps N]`, dashboard page `/nedo`, desktop NeDO row.
- Force a lower tier for comparison: `NEDO_FORCE_F16=1` or `NEDO_FORCE_F32=1`.

## Measured here

See `RESULTS.md` in the repository for the recorded run on the RTX 3060 Ti (Vulkan).
