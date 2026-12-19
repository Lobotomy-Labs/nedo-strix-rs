# Measured on this box

Run 2026-12-19, `nedo-strix` at upstream commit `01c6dd7`, `cargo build --release --locked` and
`cargo test --release --locked`.

| Item | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 3060 Ti, 8 GiB, Vulkan, driver 595.112.07 |
| Tier chosen | `wmma-16x16x16` (6 cooperative-matrix configs, `EXPERIMENTAL_COOPERATIVE_MATRIX`) |
| Build | 39.5 s, `-j4`, `nice 15` |
| `cargo test --release` | 16 passed, 0 failed (35.6 s, GPU tests) |
| Parity, wmma | PASS, `max_upd_err` 1.123e-6 / 7.802e-7 / 2.208e-7 |
| Parity, `NEDO_FORCE_F16=1` | PASS, `max_upd_err` <= 4.800e-6 |
| Parity, `NEDO_FORCE_F32=1` | PASS, `max_upd_err` <= 6.464e-7 |

`nedo-cli bench --steps 30` (wmma tier):

| Workload | ms/step |
|---|---:|
| 45.4K tris (no-SC, 5 it) | 8.911 |
| 45.4K tris (SC+DAT, 5 it) | 11.835 |
| 45.4K tris (SC+DAT, 10 it) | 23.159 |
| 45.4K tris (SC+DAT, 20 it) | 46.631 |
| 100:1 mixed 1K verts (15 it) | 2.771 |
| Volumetric 6K tets (15 it) | 3.296 |
| 2-layer DAT sphere (10 it) | 8.544 |
| Couture 150K verts (10 it) | 107.839 |

Caveat: the machine ran a 24-thread Rust bootstrap build at load average ~7 during these runs, so
the timings are an upper bound, not a clean benchmark. Rerun on an idle box before quoting speed.
The upstream README table was measured on other GPUs and is not a result for this machine.
