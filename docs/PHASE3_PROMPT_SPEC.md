# PHASE 3 PROMPT SPEC — KAIROS v3.0.0 (GitHub & Academic Preprint Release)

This document preserves the Phase 3 execution directive for KAIROS v3.0.0.

## Mission
Build KAIROS v3.0.0 inside `KAIROS_v3_Release/` (keeping `KAIROS_v2_Portable_Release/` untouched) to GitHub Open-Source & Applied Research Preprint standards (arXiv / Zenodo / ResearchGate ready), integrating hybrid-laptop Single-Copy CASO display engineering, cross-vendor WGSL optical flow, context-aware temporal synthesis, and predictive multi-signal governance.

## Authorship & Attribution (embed everywhere)
- **Author:** Shaker Ahmed Tawfiq Al-Aroury (شاكر أحمد العاروري)
- **Academic Affiliation:** Undergraduate Researcher, B.Sc. in Data Science and Artificial Intelligence, Amman Arab University (جامعة عمان العربية), Amman, Jordan
- **Project Nature:** Applied Real-Time Systems & Computer Vision Research Preprint & Open-Source Rust Engine (MIT License)
- **GitHub Readiness:** professional `README.md` (badges, benchmark tables, quick-start .bat/CLI, honest MEASURED/IMPLEMENTED/DESIGNED provenance), `LICENSE` (MIT), `.gitignore`, `CITATION.cff`; directory ready to push to GitHub.

## Preservation
- Keep `KAIROS_v2_Portable_Release/` and its `.zip` archive completely intact.
- `KAIROS_v3_Release/.cargo/config.toml`: `target-dir = "C:/kairos_v3_build"` (prevents Windows LNK1104).

## Core Architectural Upgrades

### A. Single-Copy VRAM Capture & CASO-Aware Presentation (`kairos-intake` & `kairos-present`)
1. Shared-Handle VRAM Interop & Synchronization: replace CPU Upload/Readback in live pipeline with DXGI Desktop Duplication (`IDXGIOutputDuplication`) imported into `wgpu` via D3D12 `OpenSharedHandle` (Ring 3 User-Mode safe). Mandatory explicit `ID3D12Fence` / `IDXGIKeyedMutex` synchronization between capture producer and `wgpu` compute consumer to prevent torn frames/races.
2. CASO & Flip-Model Presentation: configure swap-chain for `DXGI_SWAP_EFFECT_FLIP_DISCARD` to enable Windows 11 CASO (Single-Copy Scan-Out) on Optimus/Hybrid laptops (RTX 3050 dGPU → Cross-Adapter Surface → Intel iGPU Scan-Out). Add Runtime CASO Capability Query at startup (`info` & `live`): if CASO unsupported, log transparently and adjust Governor transfer-latency budget accordingly.
3. Opt-In Transparent Click-Through HUD Overlay (`--overlay`): opt-in (default off) borderless transparent click-through overlay (`WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE`) showing active mode (COMPETITIVE/QUALITY/BYPASS), switch reason, EMA/p95 latency, and frame origin without stealing focus.

### B. Dual Optical Flow Providers (`kairos-motion`)
Refactor around modular `OpticalFlowProvider` trait (Plugin API):
1. Provider A (Cross-Vendor Default): AMD FidelityFX Optical Flow (MIT-licensed WGSL hierarchical block-matching + scene-change detection) portable across NVIDIA/AMD/Intel in `wgpu`.
2. Provider B (High-Speed Tiled FP16 / NVIDIA Path): retain and optimize shared-memory tiled FP16 compute flow (and optional NVIDIA OFA binding) for max throughput on RTX 3050+.

### C. Context-Aware Temporal Synthesis (`kairos-temporal` & `kairos-detail`)
1. Static-UI HUD Mask (~0.1 ms WGSL pass): detect static high-contrast UI/crosshair regions across frame pairs and copy directly from unwarped source frame to eliminate HUD ghosting (Vulkan and DX12).
2. Conservative Camera-Cut Classifier: detect sudden scene cuts or rapid >90° camera snaps and trigger Instant Temporal History Reset (fallback to native frame for 1 tick) to prevent catastrophic ghosting.
3. Raw Mouse Input Conditioning (`WM_INPUT`): read user-mode raw mouse deltas (DeltaX, DeltaY + QPC timestamp) to compute a global camera-rotation prior guiding Competitive Mode extrapolation (t = 1.5).

### D. Predictive Multi-Signal & Thermal-Aware Governor (`kairos-governor`)
1. Multiplier Safety Bounds: strict 2x ceiling in Competitive (instant drop to 1x/Native during extreme flick spikes). Allow 3x adaptive multiplier only in Quality and Offline modes.
2. Anti-Flapping Input-Semantic Mode Switching (`--mode auto`): fuse Mouse Velocity + Mouse Acceleration + Keyboard/Mouse APM + Scene Change Rate. Minimum Dwell Times (500 ms hold before entering Competitive; 2000 ms calm dwell before returning to Quality) and smooth timestep ramping (t = 1.2 → 1.5 over 100 ms).
3. Anticipatory & Micro-Stutter Triggers: preemptive downscaling on sharp `scene_change_rate` spikes from P0; immediate BYPASS if >= 2 consecutive frames miss 4.2 ms / 8.3 ms deadline.
4. Laptop Thermal-Aware Polling (500–1000 ms): poll GPU core temp, power draw, VRAM usage (+ VRAM temp if exposed by NVML) every 750 ms (never per-frame) using 10-sample linear trend predictor to step down `flow_scale` before throttling.

### E. Open-Source Engine Sidecar Protocol (`kairos-sidecar`)
Lightweight shared-memory ring/header (`KAIROS_SIDECAR_V1`: magic number, protocol version, frame index, 4x4 camera view-projection matrix, optional depth buffer dimensions) for indie engines (Godot/Unity/Unreal) to pass camera+depth priors for zero-artifact reprojection.

## Validation, Launchers & Research Publication Suite (v3.0.0)
1. Compile & Verify (`cargo build --release`): zero warnings, Ring 3 only, < 2560 MB VRAM ceiling. Clean `.bat` launchers (`run_info.bat`, `run_gpu_bench.bat`, `run_live_gpu.bat`, `run_auto_semantic_test.bat`) that pause cleanly at exit.
2. Comprehensive Validation Suite:
   - `bench --gpu`: GPU kernel time, Single-Copy CASO transfer overhead, end-to-end latency, VRAM footprint, PSNR, SSIM, temporal flicker (tOF) across 720p & 1080p.
   - Live GPU Screen Test (`live --mode auto --source screen`): verify GPU live pipeline runs actively in FULL / REDUCED states; Semantic Flapping Stress Test (intermittent rapid mouse flicks) verifies 500ms/2000ms dwell-time stability.
3. Regenerate Academic Preprint Dossier, Presentation & Charts:
   - Update `docs/charts/*.png` (zero header overlap).
   - Rebuild `docs/KAIROS-Research-Dossier.docx` as Applied Computer Science Research Preprint (Title, Author: *Shaker Ahmed Tawfiq Al-Aroury — B.Sc. Data Science & AI, Amman Arab University*, Abstract in English & Arabic, Related Work, Mathematical Formulation, Six-Plane Architecture, Empirical Evaluation `v1 CPU` vs `v2 GPU` vs `v3 Single-Copy Live GPU`, Threats to Validity, IEEE/ACM References).
   - Rebuild `docs/KAIROS-Presentation.pptx` (12–14 slides) with matching academic attribution and updated MEASURED v3.0 figures.

## Honesty Contract
Preserve MEASURED / IMPLEMENTED / DESIGNED provenance. Do not claim unimplemented techniques as measured. v2 measured numbers remain the v2 baseline for comparison.
