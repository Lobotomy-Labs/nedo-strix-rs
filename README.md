# nedo-strix-rs (Lobotomy stack part)

Private packaging of [jethac/nedo-strix](https://github.com/jethac/nedo-strix) (Apache-2.0, solver
code unchanged) for Lobotomy Labs: a `nedo` plugin (`/nedo`, `lobotomy nedo`, dashboard page `/nedo`, desktop
NeDO row), a skill, `install.sh` and tests. Credits in `CREDITS.md`; this machine's run in
`RESULTS.md` (RTX 3060 Ti, wmma tier, parity PASS, 16 tests green).

**What / why.** `nedo-cli info|parity|profile|bench` prints the real adapter, tier, parity verdict
and timings. The plugin never reports a result the binary did not print.

**Install.** `./install.sh` (needs Rust + a Vulkan driver). **Health.**
`nedo-cli parity` prints `PARITY PASS`; `python3 -m unittest discover -s tests -p 'test_plugin.py'`.

**Deps.** none inside the stack. Upstream README follows unchanged.

---

# nedo-strix

Standalone **Apache-2.0** Rust + Vulkan/`wgpu` implementation of **Neural Deformable Optimizer (NeDO)** (Zhou, Zhou, Cao, Macklin, Chen, 2026), engineered for **AMD Strix Halo (RDNA 3.5 / Radeon 8060S, 128 GB unified LPDDR5X)** and cross-vendor modern GPUs.

## Highlights

- **3-Tier Automatic GPU Dispatch (`WMMA 16×16×16` → `f16+subgroup` → `f32`):**
  - **Tier 0 (`ComputeTier::WmmaCoopMat`, automatic on RDNA 3.5 & NVIDIA Tensor Cores):**
    - Hand-tuned GLSL 460 `GL_KHR_cooperative_matrix` (`16×16×16 FP16 → FP32`) SPIR-V kernels with **`B = 64` cooperative vertex tiles**, `K_STEP = 32` coalesced 128-bit `uvec4` weight slabs (`uint16BitsToHalf`), `stride = 0` bias broadcast, in-register residual / `SiLU` / Padé-tanh `GELU`, and 4-thread `subgroupShuffleXor` LayerNorm.
    - Reuses `smem_h` as the chunked `4×96` MLP & direction-head scratch buffer, keeping total LDS at **`30.375 KiB` (`< 32 KiB`)** to unlock **2 concurrent `B = 64` workgroups per RDNA 3.5 CU** with zero VRAM/LPDDR5X spill.
    - Embedded `225 KiB` WMMA/F16-aligned weights (`checkpoints/2026-12-05.pt`, Apache-2.0) stay 100% resident in L2/MALL cache.
  - **Tier 1 (`ComputeTier::F16Subgroup`, `NEDO_FORCE_F16=1`):** Packed `vec4<f16>` FMA (`v_pk_fma_f16`) + `B = 32` tiles + `subgroupAdd`/`subgroupMax`.
  - **Tier 2 (`ComputeTier::PortableF32`, `NEDO_FORCE_F32=1`):** Portable WebGPU-baseline `f32` fallback.
  - Hardware `TIMESTAMP_QUERY` GPU stage profiler (`nedo-cli profile`) and TDR-safe chunked command submissions.
- **Full Standalone Physics & Collision (zero proprietary dependencies):**
  - Cloth elasticity: isotropic StVK and **exact orthotropic `C2D` plane-stress + Choi–Ko post-buckling + Rayleigh damping** + per-triangle normal **pressure loads**.
  - Directional discrete dihedral hinge bending (`B(ψ) · L₀ / Aₑ`) + damping (`inverseSqrt`-accelerated).
  - Volumetric **Stable Neo-Hookean tetrahedra**.
  - Lock-free per-vertex CSR constraints: springs, **barycentric seams with activation ramps**, compliant attachments, and live target/collider/pin updates.
  - GPU spatial-hash **VT + strict-interior Edge–Edge (EE) self-contact** (zero-overflow unpadded triangle/edge inserts, `65536 × 48` table with canonical VT & EE cell deduplication, C¹ barrier + normal contact damping), **per-solid Baerentzen–Aanaes CSG-union SDF hashed body colliders** (supporting keyframed & LBS-skinned dynamic bodies), regularized Coulomb friction, and **Divide-and-Truncate (DAT)** separating-plane projection with physical thickness clearance.

## Measured Benchmarks (AMD Strix Halo vs NVIDIA RTX 5060 Ti)

| Workload | Strix Halo `WMMA` (`B=64`) | RTX 5060 Ti `WMMA` (`B=64`) | Strix `f16+sg` (`B=32`) | Strix `f32` (`B=16`) | Speedup (`WMMA` vs `f32`) |
|---|---:|---:|---:|---:|---:|
| 45.4K tris (no-SC, 5 it, `h=1/300`) | **3.493 ms** (57.25 eff. FPS) | 4.565 ms (43.81 FPS) | 5.992 ms | 17.194 ms | **4.92×** |
| 45.4K tris (SC+DAT+VT+EE, 5 it) | **4.412 ms** (45.33 eff. FPS) | 5.186 ms (38.57 FPS) | 6.271 ms | 16.171 ms | **3.67×** |
| 45.4K tris (SC+DAT+VT+EE, 10 it) | **8.578 ms** (23.32 eff. FPS) | 10.359 ms (19.31 FPS) | 12.822 ms | 34.545 ms | **4.03×** |
| 45.4K tris (SC+DAT+VT+EE, 20 it) | **16.972 ms** (11.78 eff. FPS) | 20.185 ms (9.91 FPS) | 32.816 ms | 70.684 ms | **4.16×** |
| 100:1 mixed 1K verts (15 it) | **1.637 ms** | 1.902 ms | 4.099 ms | 4.435 ms | **2.71×** |
| Volumetric 6K tets (15 it) | **1.722 ms** | 2.089 ms | 4.689 ms | 5.042 ms | **2.93×** |
| 2-layer DAT sphere (10 it, `r=0.20m`) | **3.513 ms** (`min_r=0.1991m`) | 3.692 ms | 4.703 ms | 4.939 ms | **1.41×** |
| Couture 150K verts / 300K tris (10 it) | **45.160 ms** | 52.338 ms | 114.313 ms | 201.989 ms | **4.47×** |

Measured on **AMD Radeon 8060S Graphics (RADV STRIX_HALO, Mesa 26.2.5)** vs **NVIDIA GeForce RTX 5060 Ti (Vulkan)** with full zero-overflow unpadded VT+EE self-contact (`45,598` active VT pairs on 45.4K tris, 0 inter-layer crossings on two-layer silk over sphere). On `45.4K tris (SC+DAT, 5 it)`, Strix Halo `WMMA` outperforms RTX 5060 Ti (`4.41 ms` vs `5.19 ms`, **1.18×**), is **28.8× faster** than Apple M1 `NeDO-Metal` (`127 ms`), and is within **1.43×** of RTX 4090 CUDA (`3.08 ms`).

3-step PyTorch numerical parity (`checkpoints/2026-12-05.pt`):
- `wmma-16x16x16` (FP16×FP16→FP32 acc): **`max_upd_err <= 8.81e-7`** (Strix Halo) / **`<= 1.06e-6`** (RTX 5060 Ti)
- `f16+subgroup`: `max_upd_err <= 4.80e-6`
- `f32`: `max_upd_err <= 6.46e-7`

## Quick Start

```bash
cargo test --release -- --nocapture
cargo run --release -p nedo-cli -- info
cargo run --release -p nedo-cli -- parity
cargo run --release -p nedo-cli -- profile
cargo run --release -p nedo-cli -- bench --steps 30
```

<!-- STACK:AUTO:START stack -->
<!-- generated by lobotomy-stack stack-sync; edit stack.json / POSITIONING.md / HOW-IT-WORKS.md there, then run: stack-sync apply -->
### Why this stack is better

Everything is Rust: one binary per job, egui for GUIs, no Python/Node runtimes in the stack logic and shell only glues Rust binaries. Every part stays its own repo and visible folder under one stack repo, bound by a machine-readable manifest; `stack-sync` keeps the paradigm, parts and system map live across all parts. Local models abstain until trained and verified, contracts use fixed argv and token-gated HTTP, and every claim is measured and fact-checked against code or real output — no fake consensus, no invented numbers.

#### The live stack

| Part | Role |
|---|---|
| [lobotomy-powerkit](https://github.com/Lobotomy-Labs/lobotomy-powerkit) | setup and control plane |
| [littlebit-lobotomy-rs](https://github.com/Lobotomy-Labs/littlebit-lobotomy-rs) | local skill runtime and tiny models |
| [lobby-multiplayer-rs](https://github.com/Lobotomy-Labs/lobby-multiplayer-rs) | multi-agent build board and group council |
| [free-council-rs](https://github.com/Lobotomy-Labs/free-council-rs) | free LLM tracker, key page and councils |
| [lobby-hub-rs](https://github.com/Lobotomy-Labs/lobby-hub-rs) | group-question HTTP hub |
| [lobotomy-tui-rs](https://github.com/Lobotomy-Labs/lobotomy-tui-rs) | terminal front-end |
| [researcher-loop-rs](https://github.com/Lobotomy-Labs/researcher-loop-rs) | free research worker feeding LittleBit |
| [audit-agent-rs](https://github.com/Lobotomy-Labs/audit-agent-rs) | repo and stack audit CLI |
| [powerkit-android](https://github.com/Lobotomy-Labs/powerkit-android) | one-click hub and Android app |
| [bot-avatars-rs](https://github.com/Lobotomy-Labs/bot-avatars-rs) | procedural + realistic-anime avatar generator |
| [platform-dev-rs](https://github.com/Lobotomy-Labs/platform-dev-rs) | multi-platform dev, emulation and phone CLI + skills + plugin |
| [config-ref-rs](https://github.com/Lobotomy-Labs/config-ref-rs) | agent CLI config interop and inspector |
| [license-guard-rs](https://github.com/Lobotomy-Labs/license-guard-rs) | licence policy check and licence-writing CLI + skill |
| [host-exec-rs](https://github.com/Lobotomy-Labs/host-exec-rs) | token-gated loopback host-command bridge |
| [agent-cli-rs](https://github.com/Lobotomy-Labs/agent-cli-rs) | clean-room agentic coding CLI |
| [imgrid-rs](https://github.com/Lobotomy-Labs/imgrid-rs) | image-grid cut/pack and text-to-PNG token savings CLI + skill |
| triad-forge-rs | self-authorized security testing (web DAST, SAST sinks, LLM probes, AI-defense adversary) + SARIF and fix queue |
| secure-tree-rs | repo inventory, git-bundle backup, restore proof, encrypted single-repo snapshot and GitHub hardening CLI + skill |
| ciphersphere-rs | encrypted messaging core: identities, sealed envelopes, encrypted group state, local blind relay |
| ballast-rs | investor toolkit: measured strategies, portfolio sizing and drift, bootstrap projections, risk quiz, live quotes |
| jarvis-vr-rs | voice assistant core, VR client protocol hub and installable WebXR app for Lobotomy Labs |
| demiurge-rs | Demiurge studio core (Rust): requests, kinds, measured gate, pricing, catalogue, storefront serve/export, egui floor window |
| announce-rs | release announcer for X and LinkedIn |
| oldpy-rs | parity smoke test |
| lobotomy-port-rs | port a machine's prior AI setup into Lobotomy Labs — scan, plan, safe apply, Rust rebuild plans |
| [artbridge-rs](https://github.com/Lobotomy-Labs/artbridge-rs) | bridge and control client for 19 installed design apps |
| [token-spend-rs](https://github.com/Lobotomy-Labs/token-spend-rs) | token cost and spend analysis |
| [errfix-rs](https://github.com/Lobotomy-Labs/errfix-rs) | report errors and fix them |
| [community-build-rs](https://github.com/Lobotomy-Labs/community-build-rs) | community release loop: issues and build requests -> master brain plan -> PR -> release |
| [lane-router-rs](https://github.com/Lobotomy-Labs/lane-router-rs) | lane router: work category -> model chain, reasoning effort, fallback and picker |
| [dag-run-rs](https://github.com/Lobotomy-Labs/dag-run-rs) | DAG node runs: goal -> graph of nodes, parallel ready nodes, write-scope isolation, repair and verify |
| [skill-router-rs](https://github.com/Lobotomy-Labs/skill-router-rs) | skill router: index the shared skill library and route a task to the expert skills that fit |
| [lobotomy-parity-rs](https://github.com/Lobotomy-Labs/lobotomy-parity-rs) | parity agent group: capability snapshot, parity matrix across every Lobotomy Labs version, per-version builder agents, check/build/release, timer |
| [lobotomy-backup-rs](https://github.com/Lobotomy-Labs/lobotomy-backup-rs) | profile backup, verify and restore |
| [skill-review-rs](https://github.com/Lobotomy-Labs/skill-review-rs) | skill revision review, approve, rollback, protect |
| [gateway-trust-rs](https://github.com/Lobotomy-Labs/gateway-trust-rs) | gateway TLS pinning and credential hygiene audit |
| [context-meter-rs](https://github.com/Lobotomy-Labs/context-meter-rs) | chat context usage estimate and compaction planner |
| [nedo-strix-rs](https://github.com/Lobotomy-Labs/nedo-strix-rs) | GPU cloth and soft-body solver (NeDO) checks on the local Vulkan GPU |

- **How it works together:** [HOW-IT-WORKS.md](https://github.com/Lobotomy-Labs/lobotomy-stack/blob/main/HOW-IT-WORKS.md)
- **Stack manifest:** [stack.json](https://github.com/Lobotomy-Labs/lobotomy-stack/blob/main/stack.json) · stack version `0.5.0` · this part `nedo-strix-rs` (commit record lives in stack.json, not here: a part README citing its own commit hash can never be committed in sync)
- **Self-description:** `stack-part.json` · **Canonical excerpt:** [POSITIONING.md](https://github.com/Lobotomy-Labs/lobotomy-stack/blob/main/POSITIONING.md)
<!-- STACK:AUTO:END stack -->
