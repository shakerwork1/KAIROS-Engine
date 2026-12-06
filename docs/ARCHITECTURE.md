# KAIROS — Architecture

This document describes the internal architecture of the KAIROS engine: how the six
planes fit together, the data structures they exchange, the control loop that governs
them, and the boundaries between what is implemented and what is designed.

## 1. Design principles

1. **One plane, one crate, one responsibility.** Motion, temporal, detail, governance
   and presentation are independent so that an experimental plane can be swapped
   without touching the deadline logic.
2. **Correctness before speed.** The CPU path is a readable reference that produces
   true reconstruction error against analytic ground truth. Performance work happens
   on the GPU path, not by obscuring the algorithm.
3. **The deadline is inviolable.** The governor treats the per-frame budget as a hard
   constraint. Degrading or bypassing is always preferable to stuttering.
4. **Never hallucinate silently.** Low-confidence synthesis returns the nearest real
   frame and flags the output origin.
5. **Provenance is code.** The benchmark writes exactly what it measured, and the
   document tooling reads that JSON so prose cannot drift from the artifact.

## 2. Crate graph

```
kairos-core  ◄── kairos-intake  ◄── kairos-cli
    ▲               ▲
    ├── kairos-motion ──► kairos-temporal ──► kairos-detail
    │                              ▲
    └── kairos-governor            │
            ▲                      │
            └── kairos-present ────┘
```

- `kairos-core` has no dependency on the other planes. It defines `Frame`, QPC
  timing, `Config`/`Mode`/`Synthesis`, quality metrics, and the analytic `SyntheticScene`.
- `kairos-cli` is the only binary and is the composition root. Nothing else knows about
  `clap`, the filesystem, or JSON output.

## 3. Core types (`kairos-core`)

| Type | Purpose |
|------|---------|
| `Frame` | RGB8 image (`width`, `height`, `data: Vec<u8>`), plus `origin` and `index`. |
| `FrameOrigin` | `Native`, `Interpolated`, `Extrapolated`, `Duplicated` — reported by telemetry. |
| `Stopwatch` | QPC-based timing; `elapsed_ms()` returns `f64` milliseconds. |
| `Config` | Resolution, mode, seed, flow scale, search radius, block size, budgets, VRAM ceiling. |
| `Mode` | `Competitive`, `Quality`, `Offline`; `Config::for_mode` builds presets. |
| `Synthesis` | `Interpolate`, `Extrapolate`. |
| `SyntheticScene` | Closed-form continuous motion (pan + rotation + parallax); `render(t)` for any real `t`. |
| `quality` | `psnr`, `ssim`, `mean_abs_diff`, rounding helpers. |

The analytic scene is central to the methodology: because `render(t)` is defined for
*any* real time, ground truth can be produced at `t0 + t·dt` for the exact fractional
`t` being synthesised, independent of the frames the synthesiser actually saw.

## 4. Plane specifications

### P0 — Intake (`kairos-intake`)

- `SyntheticSource::frame_at(t)` renders the analytic scene at integer frame times,
  giving the pipeline deterministic, reproducible input.
- `ScreenGrabber` uses GDI `BitBlt` + `GetDIBits` to copy the desktop into the RGB
  `Frame` layout. This is a working, user-mode capture path; it is not zero-copy.
- `change_mask` / ROI helpers reduce work to the region that actually changed.

**Status:** IMPLEMENTED (GDI), MEASURED (synthetic in benchmark).

### P1 — Motion (`kairos-motion`)

- `MotionEstimator` downsamples to a flow grid scaled by `Config::flow_scale`, running
  block matching over `Config::search_radius` with block size `Config::block`.
- The SAD search uses early termination once a candidate cannot beat the current best,
  which roughly halves the candidate cost.
- Forward and backward passes are compared for consistency; a photometric residual adds
  a second confidence term. The result is `MotionEstimate { flow, conf, complexity, mean_conf }`.
- `FlowField` / `ScalarField` provide bilinear (and, for gating, nearest) sampling.

**Status:** MEASURED.

### P2 — Temporal (`kairos-temporal`)

- `TemporalFabric::synthesize(a, b, est, t, synthesis, seed)` produces a frame at
  fractional time `t`.
- For each pixel it samples the flow, computes the warp position from both sides, and
  blends the warped colours by a time weight `wb`.
- Interpolation uses `wb = t`; extrapolation uses a clamped weight
  `0.5 + 0.5·(t−1)` in `[0.5, 0.85]` so prediction never runs away from the newest frame.
- A **ghosting guard** compares the two warped colours and snaps toward the nearest real
  frame when they disagree.
- A **safety gate** uses confidence; low-confidence pixels use only the nearest real
  frame. If the whole frame is unreliable, `used_fallback` is set.

**Status:** MEASURED.

### P3 — Detail (`kairos-detail`)

- `DetailFabric::refine(frame, motion_level, enabled)` computes a single luma plane, a
  5-tap cross blur, and a high-pass `luma − blur`.
- The high-pass is scaled by a separable centre-saliency prior and suppressed under
  motion, then added back to all three channels ("detail transfer").
- This is deliberately cheap: the earlier per-channel 3×3 unsharp was ~2.5× more
  expensive and was replaced after profiling showed it cost roughly a third of the frame.

**Status:** MEASURED.

### P4 — Governor (`kairos-governor`)

- `Governor::sample(latency_ms, vram_used_mb, complexity, skipped)` is the control input.
- Maintains an EMA and a rolling percentile of latency. States: `FULL → Reduced →
  Minimal → Bypass`, with hysteresis on upgrade.
- Emits `Decision { state, run_synth, flow_scale, ... }` and tracks average flow scale
  and bypass rate for reporting.

**Status:** IMPLEMENTED.

### P5 — Presentation (`kairos-present`)

- `enter_game_mode()` requests MMCSS "Games" scheduling via `AvSetMmThreadCharacteristicsW`.
- `Pacer` targets a refresh rate with QPC deadlines and drops stale frames rather than
  queueing them.
- `frame_queue_parts(capacity)` returns an `rtrb` SPSC producer/consumer pair.
- `Telemetry` accumulates EMA/p95 latency, frame origins, drops, and a `dashboard()`
  string; `snapshot()` serialises for JSON.

**Status:** IMPLEMENTED.

## 5. The live control loop (`kairos-cli/src/live.rs`)

1. A capture thread (synthetic or GDI) pushes frames into the `rtrb` queue at 60 Hz.
2. The synthesis thread **drains to the newest** frame — aggressive draining is what keeps
   latency bounded under load.
3. It estimates motion, synthesises at the mode's `t`, refines detail, and samples the
   governor with the measured latency.
4. If the governor says `Bypass`, it duplicates the previous frame with origin `Duplicated`.
5. The pacer either waits for the next display deadline or records a drop if the source
   frame is already stale.
6. GPU telemetry is refreshed every 8 frames; the dashboard redraws every 3 frames.

The live loop is the integration test for the subsystems that the benchmark measures
individually: queue, governor, pacer, telemetry and capture all run together.

## 6. Latency and memory model

- **Budget:** `1000 / (target_hz · multiplier)` with intentional headroom (4.2 / 8.3 /
  33.3 ms). The governor compares EMA and p95 against it.
- **VRAM:** hard ceiling 2560 MB. The CPU reference does not allocate GPU memory, so
  measured VRAM delta is ~0 — reported honestly rather than fabricated.
- **CPU reference cost** is dominated by P1 (block matching) and P2 (per-pixel bilinear
  warping), both O(pixels·search) and both ideal GPU workloads. P3 is now a single luma
  high-pass.
- **GPU path (DESIGNED):** zero-copy DXGI into VRAM, hardware optical flow, fused FP16
  warp, and a single-pass detail kernel, targeting ≈1.6 ms (720p competitive) to
  ≈3.2 ms (1080p quality). This is a model, not a measurement.

## 7. Failure modes and safeguards

| Failure | Detection | Response |
|---------|-----------|----------|
| Occlusion / disocclusion | Low fwd-bwd and photometric confidence | Safety gate → nearest real frame |
| Colour disagreement | Ghosting guard diff | Snap blend toward nearest frame |
| Extrapolation overshoot | Displacement clamp | Clamp displacement |
| Latency overrun | EMA/p95 vs budget | Degrade → Minimal → Bypass |
| VRAM pressure | VRAM delta vs ceiling | Degrade before ceiling |
| Capture stall | Empty queue | Duplicate previous frame, sleep 1 ms |

## 8. Extension points

- **GPU compute:** replace `MotionEstimator` + `TemporalFabric` + `DetailFabric` with a
  wgpu compute pipeline; the `Frame` interface and governor stay unchanged.
- **Capture:** replace `ScreenGrabber` with DXGI Desktop Duplication behind the same
  method signature.
- **Detail model:** swap the luma high-pass for a distilled ONNX/FP16 network.
- **Policies:** add modes by adding a `Config` preset; the governor consumes the budget
  generically.

## 9. Testing and reproducibility

- `cargo build --release` is warning-free.
- `kairos bench --out benchmarks/results.json` regenerates the full matrix; the JSON
  records hardware, adapters, and per-run statistics.
- `kairos live --source synthetic --seconds 8` exercises the integrated loop and writes
  `benchmarks/live_telemetry.json`.
- `tools/make_charts.py` and `tools/make_docs.py` read the JSON and regenerate every
  figure and both documents, so the dossier cannot claim numbers the benchmark did not
  produce.

## 10. What is deliberately *not* here

- No kernel driver, no injection, no anti-cheat interaction.
- No claim of measured GPU kernels or sub-millisecond latency.
- No per-title game profiles or HDR-aware synthesis (roadmap items).
