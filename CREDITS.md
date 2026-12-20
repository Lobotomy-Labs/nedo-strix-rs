# Credits

- **nedo-strix** (Jetha / Splatterface Games, Apache-2.0): the Rust + Vulkan solver this part packages.
  https://github.com/jethac/nedo-strix
- **Neural Deformable Optimizer** (Jingyu Zhou, Chenyang Zhou, Junjie Cao, Miles Macklin, Anka He
  Chen, 2026): the algorithm and pretrained weights. https://zhoujingyu.com/nedo/ and
  https://github.com/zhojyu/nedo (Apache-2.0).
- **Divide and Truncate** (Anka He Chen, Jerry Hsu, Youssef Ayman, Miles Macklin, SIGGRAPH 2026).
- **Claude Code** (Anthropic): config format that the stack's `config-ref-rs` part reads.
- Rust crates used by upstream: `wgpu`, `bytemuck`, `pollster`, `glam`, `half`, `serde`, `clap`.

Solver code and weights are unchanged upstream work (see `NOTICE`). This repository adds only the
Lobotomy Labs plugin, skill, installer, tests and stack metadata. Everything stays under Apache-2.0.
