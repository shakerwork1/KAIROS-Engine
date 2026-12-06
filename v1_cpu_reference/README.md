# KAIROS

**Motion Synthesis at the Speed of Perception**

KAIROS (Καιρός — *the opportune moment*) is a Rust engine for real-time temporal
frame synthesis and latency governance. It treats the interval between two rendered
frames as material to be synthesised — estimating dense motion, warping neighbouring
frames to an arbitrary fractional time, restoring detail, and governing the whole
pipeline against a hard per-frame deadline. When the budget cannot be met, it
degrades or bypasses rather than stuttering or hallucinating.

> This repository is a **research engine**, not a shipping product. Every performance
> claim is labelled **MEASURED**, **IMPLEMENTED**, or **DESIGNED**. See the provenance
> ledger below and in `design_system.md`.

## Provenance ledger

| State | What it means here |
|-------|--------------------|
| **MEASURED** | Produced by this build on this machine; reproducible. Latency, PSNR/SSIM, throughput, per-stage profile. |
| **IMPLEMENTED** | Real code paths verified at runtime: wgpu adapter probe, GDI capture, governor, MMCSS, pacer, telemetry, CLI. |
| **DESIGNED** | Architecture or a performance model not executed on GPU here: zero-copy DXGI, hardware optical flow, FP16 GPU warp/detail, projected envelope. |

The CPU reference is correctness-first. On the test laptop it is **over budget**, and
the governor correctly reports `BYPASS` — the safety system working as intended. The
GPU execution path is the performance target and is modelled explicitly.

## Architecture — six planes, eight crates

| Plane | Crate | Responsibility | Status |
|-------|-------|----------------|--------|
| P0 Intake | `kairos-intake` | Synthetic or GDI screen capture; change mask / ROI | IMPLEMENTED |
| P1 Motion | `kairos-motion` | Dense block-matching flow, smoothing, fwd/bwd + photometric confidence | MEASURED |
| P2 Temporal | `kairos-temporal` | Confidence/occlusion-aware warp, ghosting guard, safety gate | MEASURED |
| P3 Detail | `kairos-detail` | Saliency/motion-adaptive luma high-pass detail transfer | MEASURED |
| P4 Governor | `kairos-governor` | Closed-loop latency/VRAM state machine with hysteresis | IMPLEMENTED |
| P5 Present | `kairos-present` | MMCSS guard, QPC pacer, lock-free `rtrb` queue, telemetry | IMPLEMENTED |
| Core | `kairos-core` | Frames, QPC timing, config/modes, metrics, analytic scene | IMPLEMENTED |
| CLI | `kairos-cli` | `info` / `bench` / `live` orchestration + hardware/wgpu probe | IMPLEMENTED |

```
capture → estimate → warp → refine → govern → pace
```

Modes are presets over one configuration object:

| Mode | Synthesis | t | Budget | Flow scale | Target |
|------|-----------|---|--------|-----------|--------|
| Competitive | Extrapolate | 1.5 | 4.2 ms | 0.35 | 240 Hz |
| Quality | Interpolate | 0.5 | 8.3 ms | 0.50 | 120 Hz |
| Offline | Interpolate | 0.5 | 33.3 ms | 0.50 | 30 Hz |

## Quickstart

```powershell
cargo build --release

# hardware + wgpu adapter probe
.\target\release\kairos.exe info

# reproducible 5-case benchmark -> benchmarks/results.json
.\target\release\kairos.exe bench --out benchmarks\results.json

# live loop with telemetry dashboard -> benchmarks/live_telemetry.json
.\target\release\kairos.exe live --source synthetic --seconds 8

# regenerate figures + documents from results.json
python tools\make_charts.py
python tools\make_docs.py
```

Requirements: Windows 10/11 x64, Rust 1.100+, Python 3.11 with `python-docx`,
`python-pptx`, `matplotlib` for the document tooling.

## Measured results (CPU reference, 120 frames/run)

Hardware: 13th Gen Intel i5-13450HX (16 threads), 15.7 GB RAM,
NVIDIA RTX 3050 6GB Laptop GPU (driver 621.24, CUDA 13.5), Windows 11 Pro.

| Case | Synth | Mean ms | p95 ms | PSNR dB | SSIM | Out fps |
|------|-------|--------:|-------:|--------:|-----:|--------:|
| 1280×720 · Competitive | extrapolate | 22.93 | 33.43 | 27.91 | 0.977 | 87.2 |
| 1280×720 · Quality | interpolate | 27.18 | 39.98 | 27.59 | 0.977 | 73.6 |
| 1920×1080 · Competitive | extrapolate | 44.48 | 61.47 | 27.34 | 0.979 | 45.0 |
| 1920×1080 · Quality | interpolate | 55.14 | 72.23 | 27.36 | 0.979 | 36.3 |
| 1280×720 · Offline | interpolate | 27.32 | 39.44 | 27.57 | 0.977 | 73.2 |

Ground truth is an analytic continuous-time scene sampled at the exact fractional
timestep, so PSNR/SSIM are true reconstruction errors. Full data and hardware
telemetry are in `benchmarks/results.json`; figures are in `docs/charts/`.

**Reading it honestly:** quality is solid, latency is not — the CPU reference is over
budget in every case, so the governor bypasses. The GPU path (hardware optical flow,
FP16 warp/detail, zero-copy DXGI) is modelled in `docs/charts/05_gpu_projection.png`
as a **DESIGNED MODEL**.

## Safety

- **User-mode only (Ring 3):** no kernel driver, no injection, no anti-cheat surface.
- **VRAM ceiling:** 2560 MB; the governor degrades before it is reached.
- **Thermal deference:** sustained clocks and quiet fans over peak burst; MMCSS
  "Games" is requested, never assumed.
- **No silent hallucination:** low confidence falls back to the nearest real frame.

## Documents

- `docs/KAIROS-Research-Dossier.docx` — full research dossier (13 sections, figures, tables).
- `docs/KAIROS-Presentation.pptx` — 12-slide companion deck.
- `design_system.md` — visual identity and provenance grammar.
- `docs/ARCHITECTURE.md` — per-plane technical architecture.
- `docs/charts/` — five generated figures (four MEASURED, one DESIGNED MODEL).

## Repository layout

```
KAIROS/
├─ crates/
│  ├─ kairos-core/      frames, timing, config, metrics, analytic scene
│  ├─ kairos-intake/    synthetic + GDI capture, ROI
│  ├─ kairos-motion/    dense flow + confidence
│  ├─ kairos-temporal/  warp, ghosting guard, safety gate
│  ├─ kairos-detail/    adaptive detail transfer
│  ├─ kairos-governor/  latency/VRAM state machine
│  ├─ kairos-present/   MMCSS, pacer, queue, telemetry
│  └─ kairos-cli/       info / bench / live
├─ benchmarks/          results.json, live_telemetry.json
├─ docs/                dossier, deck, architecture, charts
├─ tools/               make_charts.py, make_docs.py
└─ design_system.md
```

## License

Research prototype. Add a license before any distribution.
