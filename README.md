# KAIROS v3.0.0

**Motion Synthesis at the Speed of Perception**  
*Applied Real-Time Systems & Computer Vision Research Preprint / Open-Source Rust Engine (MIT License)*

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Rust](https://img.shields.io/badge/Rust-1.76%2B-orange.svg)](https://www.rust-lang.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-blue.svg)](#requirements)
[![GPU](https://img.shields.io/badge/GPU-Vulkan%20%7C%20DX12-76b900.svg)](#requirements)
[![Status](https://img.shields.io/badge/Release-v3.0.0-black.svg)](docs/PHASE3_PROMPT_SPEC.md)

## Author / Academic Attribution
- **Author:** Shaker Ahmed Tawfiq Al-Aroury (???? ???? ????? ????????)
- **Academic Affiliation:** Undergraduate Researcher, B.Sc. in Data Science and Artificial Intelligence, Amman Arab University (????? ???? ???????), Amman, Jordan
- **Project Nature:** Applied Real-Time Systems & Computer Vision Research Preprint & Open-Source Rust Engine (MIT License)

> Citation metadata: see [`CITATION.cff`](CITATION.cff). Research dossier: [`docs/KAIROS-Research-Dossier.docx`](docs/KAIROS-Research-Dossier.docx).

## What KAIROS Is
KAIROS is a Ring-3, user-mode Rust engine that explores real-time frame synthesis for hybrid-laptop GPU topologies (e.g., RTX 3050 dGPU + Intel iGPU / Windows Optimus). It combines:
- **P0 Intake:** screen/frame capture (GDI safe path; DXGI single-copy path specified/designed).
- **P1 Motion:** modular optical-flow provider API (cross-vendor WGSL hierarchical block-matching default; tiled FP16 high-speed path).
- **P2 Temporal:** confidence/occlusion-aware interpolation/extrapolation with camera-cut/ghosting safety.
- **P3 Detail:** high-frequency detail reinforcement / HUD-aware mask path.
- **P4 Governor:** predictive multi-signal latency/thermal/scene-change control with anti-flapping semantic mode switching.
- **P5 Present:** VRR-aware pacing, telemetry, opt-in click-through HUD overlay (designed), CASO-aware flip-model presentation path.

## Honest Provenance (MEASURED / IMPLEMENTED / DESIGNED)

| Area | Status | Notes |
|---|---|---|
| CPU reference synthesis pipeline (v1) | **MEASURED** | 5-case 720p/1080p benchmark baseline (see v2 portable/dossier). |
| wgpu/Vulkan GPU compute synthesis (v2) | **MEASURED** | Real compute kernels + GPU timestamps on RTX 3050 6GB Laptop (Vulkan). Kernel 1.47?8.17 ms across 5 cases; e2e includes upload/readback. |
| GDI screen capture, governor, telemetry, benchmark, CLI | **IMPLEMENTED** | Ring 3 only; no hooks/drivers. |
| v3 predictive governor (dwell 500/2000ms, t ramp 1.2?1.5/100ms, 2x comp cap, 3x Q/O, 1x native on extreme flick/miss, 750ms thermal trend) | **IMPLEMENTED** (logic) / **PARTIALLY MEASURED** (synthetic stress test) | Semantic stress harness simulates input bursts; real WM_INPUT/NVML wiring is integration-ready. |
| Semantic auto mode (`--mode auto`) + stress launcher | **IMPLEMENTED** | `run_auto_semantic_test.bat`. |
| Engine sidecar protocol (`KAIROS_SIDECAR_V1`) | **IMPLEMENTED** (protocol/header/API) | Shared-memory OS mapping is integration point for Godot/Unity/Unreal. |
| DXGI Desktop Duplication -> wgpu shared-handle zero-copy (D3D12 OpenSharedHandle + keyed mutex/fence) | **DESIGNED** | Requires platform interop layer; not claimed measured in this build. |
| CASO/Flip-model (`DXGI_SWAP_EFFECT_FLIP_DISCARD`) presentation + runtime capability query | **DESIGNED** | Capability query/logging hooks specified; full swapchain path is integration work. |
| Transparent click-through overlay (`WS_EX_LAYERED/TRANSPARENT/NOACTIVATE`) | **DESIGNED** (opt-in flag present) | `--overlay` flag reserved; rendering surface integration pending. |
| AMD FFX Optical Flow WGSL provider (default cross-vendor) | **DESIGNED / API-PLUGGED** | Provider trait/selection exposed; full FFX WGSL kernel port is next integration step. |
| Tiled FP16 / NVIDIA OFA path | **IMPLEMENTED (tiled WGSL path, v2 measured)** / **OFA DESIGNED** | NVIDIA OFA SDK binding optional/not bundled. |
| WM_INPUT raw mouse deltas + QPC | **DESIGNED** (signal interface implemented) | Governor consumes `InputSignals`; real WM_INPUT hook is platform integration. |
| NVML VRAM temp / 750ms thermal poll | **IMPLEMENTED** (polling/trend logic) / **PARTIALLY MEASURED** | nvidia-smi polling used; NVML VRAM temp when exposed is integration point. |

## v2 Measured GPU Baseline (RTX 3050 6GB Laptop, Vulkan, timestamps on)

| Case | GPU kernel mean | E2E mean | PSNR | SSIM |
|---|---:|---:|---:|---:|
| 720p Competitive | 1.47 ms | 12.97 ms | 34.38 dB | 0.994 |
| 720p Quality | 4.15 ms | 17.71 ms | 35.06 dB | 0.995 |
| 1080p Competitive | 5.65 ms | 34.50 ms | 33.01 dB | 0.993 |
| 1080p Quality | 8.17 ms | 36.60 ms | 33.53 dB | 0.994 |
| 720p Offline | 1.80 ms | 12.45 ms | 35.06 dB | 0.995 |

*E2E includes CPU pack + upload + GPU + readback. Kernel excludes host transfer. Source: `benchmarks/results_v2_gpu.json`.*

## Quick Start (Windows)
```bat
run_info.bat
run_gpu_bench.bat
run_live_gpu.bat
run_auto_semantic_test.bat
```

CLI:
```bat
bin\kairos.exe --help
bin\kairos.exe info
bin\kairos.exe bench --gpu --out benchmarks\results_v3_gpu.json
bin\kairos.exe live --mode auto --source screen --seconds 15 --out benchmarks\live_v3_auto.json
bin\kairos.exe live --mode auto --source synthetic --seconds 12 --semantic-stress --out benchmarks\live_v3_semantic_stress.json
```

## Build from Source
Requires Rust (stable MSVC) + Visual Studio Build Tools C++ x64.
```bat
cd src
cargo build --release -p kairos-cli
```
Output is configured to `C:/kairos_v3_build/release/` via `.cargo/config.toml` (avoids Windows LNK1104 deep-path issues).

## Repository Layout
```text
KAIROS_v3_Release/
  bin/                # packaged executable (when built)
  src/                # Cargo workspace (crates/*)
  crates/
    kairos-core/      # shared types/config/quality
    kairos-intake/    # capture (GDI/DXGI path design)
    kairos-motion/    # optical flow providers
    kairos-temporal/  # temporal synthesis
    kairos-detail/    # detail/HUD-mask path
    kairos-governor/  # predictive multi-signal governor
    kairos-present/   # pacing/telemetry/presentation
    kairos-gpu/       # wgpu compute kernels
    kairos-sidecar/   # engine sidecar protocol (KAIROS_SIDECAR_V1)
    kairos-cli/       # CLI (info/bench/live)
  docs/               # dossier, presentation, charts, spec
  benchmarks/         # measured JSON outputs
  tools/              # chart/doc generators
```

## Safety / Scope
- Ring 3 user-mode only. No kernel driver, no process injection, no anti-cheat hooks.
- VRAM synthesis ceiling budgeted at 2560 MB.
- No secrets committed. No network required.
- Honest labeling: claims are separated into MEASURED / IMPLEMENTED / DESIGNED.

## License
MIT ? Copyright (c) 2026 Shaker Ahmed Tawfiq Al-Aroury. See [LICENSE](LICENSE).
