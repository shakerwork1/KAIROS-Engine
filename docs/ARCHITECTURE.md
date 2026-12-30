# KAIROS — Architecture (v3.0.0)

**Version:** 3.0.0 · **Status:** accurate as of the 2026-12 measurement campaign (`benchmarks/results_v3_gpu.json`, 2026-12-07).  
**Author:** Shaker Ahmed Tawfiq Al-Aroury · **License:** MIT

> **خلاصة عربية:** يصف هذا المستند بنية «كايروس» v3.0.0: عشر حِزم (crates) في مساحة عمل Rust واحدة، وستّ طبقات وظيفية من الالتقاط (P0) إلى العرض والتلمترية (P5)، مع طبقة حساب GPU مستقلة (`kairos-gpu`) تنفّذ مطابقة الكتل ودمج الاندماج/الثقة/التفاصيل في ثلاثة إرسالات compute على wgpu/Vulkan. الحاكم (P4) تنبؤي متعدد الإشارات ويعمل بسياسة ثبات زمني ونمط تلقائي دلالي. **الحدّ الصادق:** مسار `live` الحالي يستخدم المعالج المرجعي (CPU) مع تلمترية `nvidia-smi`، أما مسار GPU المُقاس فيأتي من `bench --gpu`؛ النقل بدون نسخ عبر DXGI، وتبديل provider في GPU، وبوابة overlay الشفافة، وربط NVML/WM_INPUT الحقيقي كلها **مصمَّمة** وليست مقاسة في هذا الإصدار.

---

## 1. Design principles

1. **One plane, one crate, one responsibility.** Motion, temporal, detail, governance, GPU compute and presentation are independent so an experimental plane can be replaced without touching deadline logic.
2. **Correctness before speed.** The CPU path is a readable reference that produces true reconstruction error against analytic ground truth. Performance work happens on the GPU path, not by obscuring the algorithm.
3. **The deadline is inviolable.** The governor treats the per-mode budget as a hard constraint. Degrading, bypassing or dropping to 1× native is always preferable to stuttering.
4. **Never hallucinate silently.** Low-confidence synthesis returns the nearest real frame and flags the output origin (`Native`, `Interpolated`, `Extrapolated`, `Duplicated`).
5. **Provenance is code.** Benchmarks write exactly what they measured; the document tooling reads those JSON files so prose cannot drift from the artifact.
6. **Simplify measured hot spots.** The detail plane was reduced from per-channel unsharp filtering to one luma high-pass; on the GPU it is fused into the warp pass instead of a separate dispatch.

---

## 2. Workspace map — ten crates

```
kairos-core  ◄── kairos-intake  ◄── kairos-cli
    ▲               ▲
    ├── kairos-motion ──► kairos-temporal ──► kairos-detail
    │                              ▲
    ├── kairos-governor            │
    │        ▲                     │
    │        └── kairos-present ───┘
    ├── kairos-gpu  (wgpu/Vulkan compute plane, used by bench --gpu)
    └── kairos-sidecar (KAIROS_SIDECAR_V1 protocol + reader)
```

| Crate | Role | State in v3.0.0 |
|---|---|---|
| `kairos-core` | `Frame`, QPC timing, `Config`/`Mode`/`Synthesis`, `FlowProviderKind`, analytic `SyntheticScene`, quality metrics. | Implemented; foundational. |
| `kairos-intake` | P0 — deterministic `SyntheticSource`, GDI `BitBlt` `ScreenGrabber`, change masks / ROI helpers. | Implemented (GDI, Ring-3). DXGI zero-copy capture designed. |
| `kairos-motion` | P1 — CPU hierarchical block-matching motion estimator with confidence, second-order prior, `OpticalFlowProvider` trait. | Implemented and measured (CPU reference). |
| `kairos-temporal` | P2 — confidence/occlusion-aware interpolation/extrapolation, ghosting guard, nearest-frame safety gate. | Implemented and measured. |
| `kairos-detail` | P3 — single luma high-pass detail transfer with centre-saliency prior and motion suppression. | Implemented and measured. |
| `kairos-governor` | P4 — predictive multi-signal governor v3 (EMA/p95, VRAM, queue, complexity, scene-change, thermal trend, semantic auto, dwell/ramp, bypass re-probe). | Implemented; exercised by synthetic semantic-stress harness and live loop. |
| `kairos-present` | P5 — MMCSS "Games" scheduling, `rtrb` SPSC queue, VRR-aware `Pacer`, telemetry snapshot/dashboard, frame-origin accounting. | Implemented. CASO/Flip-Discard swapchain and click-through overlay designed. |
| `kairos-gpu` | wgpu 22 compute pipeline: `flow_main` ×2 (A→B, B→A) and one fused `warp_main` pass; GPU timestamp queries; resident buffer cache. | Implemented and measured via `bench --gpu`. |
| `kairos-sidecar` | `KAIROS_SIDECAR_V1` header (magic `KSV1`, version, frame index, QPC ticks, view-projection matrices, depth metadata) and reader. | Protocol/reader implemented; OS shared-memory mapping and CLI wiring are integration points. |
| `kairos-cli` | The only binary (`kairos`): `info`, `bench`, `live`; composition root; hardware/telemetry JSON. | Implemented. |

`kairos-cli` depends on the CPU planes, `kairos-gpu`, serde, clap, crossterm, rayon and wgpu. It does **not** yet depend on `kairos-sidecar`; the sidecar is a library-level protocol for future engine integrations.

---

## 3. Core types and modes (`kairos-core`)

| Type | Purpose |
|---|---|
| `Frame` | RGB8 image (`width`, `height`, `data: Vec<u8>`), plus `origin` and `index`. |
| `FrameOrigin` | `Native`, `Interpolated`, `Extrapolated`, `Duplicated` — reported by telemetry. |
| `Stopwatch` | QPC-based timing; `elapsed_ms()` returns `f64` milliseconds. |
| `Config` | Resolution, mode, flow provider, flow scale, search radius, block size, confidence gate, detail strength, VRAM ceiling (2560 MB), multiplier, overlay flag. |
| `Mode` | `Competitive`, `Quality`, `Offline`, `Auto`. |
| `Synthesis` | `Interpolate` (t = 0.5) or `Extrapolate` (t = 1.5). |
| `SyntheticScene` | Closed-form continuous motion (pan + rotation + parallax); `render(t)` for any real `t`. |
| `quality` | `psnr`, `ssim`, `mean_abs_diff`, `temporal_flicker`. |

| Mode | Budget | Target refresh | Synthesis | Flow scale | Detail | Search radius | Multiplier (config) |
|---|---:|---:|---|---:|---:|---:|---:|
| Competitive | 4.2 ms | 240 Hz | Extrapolate | 0.35 | 0.55 | 2 | 2 |
| Quality | 8.3 ms | 120 Hz | Interpolate | 0.50 | 0.80 | 3 | 2 |
| Offline | 33.3 ms | 30 Hz | Interpolate | 0.50 | 0.90 | 3 | 2 |
| Auto | 8.3 ms at runtime (declared 4.2 policy, 240 Hz class) | capped at 120 Hz in live | Starts as Quality; Competitive after fast-input dwell | 0.50 → adaptive | 0.80 (Full state) | 3 | 2 |

The analytic scene is central to the methodology: because `render(t)` is defined for *any* real time, ground truth can be produced at `t0 + t·dt` for the exact fractional `t` being synthesised, independent of the frames the synthesiser actually saw. Benchmark frames per run: 120; source timing 60 fps; benchmark multiplier 2×.

---

## 4. Plane specifications

### P0 — Intake (`kairos-intake`)

- `SyntheticSource::frame_at(t)` renders the analytic scene at integer frame times, giving the pipeline deterministic, reproducible input.
- `ScreenGrabber` uses GDI `BitBlt` + `GetDIBits` to copy the desktop into the RGB `Frame` layout. This is a working, user-mode capture path; it is not zero-copy.
- `change_mask` / `center_weighted_roi` helpers reduce work to the region that actually changed.

**Status:** IMPLEMENTED (GDI), MEASURED (synthetic in benchmarks). DXGI Desktop Duplication into a shared texture is **DESIGNED**.

### P1 — Motion (`kairos-motion`)

- `MotionEstimator` downsamples to a flow grid scaled by `Config::flow_scale`, running block matching over `Config::search_radius` with block size `Config::block`.
- The SAD search uses early termination once a candidate cannot beat the current best, roughly halving candidate cost.
- Forward and backward passes are compared for consistency; a photometric residual adds a second confidence term. A second-order velocity prior blends the measured field with the previous pair's field. Result: `MotionEstimate { flow, conf, complexity, mean_conf, ... }`.
- **Provider abstraction:** `OpticalFlowProvider { name(), estimate() }`; `MotionEstimator` implements it as `cpu_reference_block_match`. `flow_provider` accepts `ffx` (default, `ffx_wgsl_hierarchical`) or `tiled` (`tiled_fp16_shared_memory`); the chosen label is parsed from the CLI and recorded in live telemetry JSON. In v3.0.0 both kinds resolve to the same block-matching estimator, and the GPU benchmark runs a single WGSL pipeline — dedicated FFX WGSL / tiled-FP16 dispatch and NVIDIA OFA are **DESIGNED**.

**Status:** MEASURED (CPU reference and wgpu SAD kernel).

### P2 — Temporal (`kairos-temporal`)

- `TemporalFabric::synthesize(a, b, est, t, synthesis, seed)` produces a frame at fractional time `t`.
- For each pixel it samples the flow, computes the warp position from both sides, and blends the warped colours by a time weight `wb`.
- Interpolation uses `wb = t`; extrapolation uses a clamped weight `0.5 + 0.5·(t−1)` in `[0.5, 0.85]` so prediction never runs away from the newest frame. Displacement is clamped.
- A **ghosting guard** compares the two warped colours and snaps toward the nearest real frame when they disagree.
- A **safety gate** uses confidence; low-confidence pixels use only the nearest real frame. If the whole frame is unreliable, `used_fallback` is set.

**Status:** MEASURED.

### P3 — Detail (`kairos-detail`)

- `DetailFabric::refine(frame, motion_level, enabled)` computes a single luma plane, a 5-tap cross blur, and a high-pass `luma − blur`.
- The high-pass is scaled by a separable centre-saliency prior and suppressed under motion, then added back to all three channels ("detail transfer").
- Deliberately cheap: the earlier per-channel 3×3 unsharp was ~2.5× more expensive and was replaced after profiling.

**Status:** MEASURED (CPU) and fused into the GPU `warp_main` pass.

### P4 — Governor (`kairos-governor`)

Inputs (`InputSignals`): `mouse_velocity` (px/s), `mouse_acceleration` (px/s²), `apm`, `scene_change_rate` (0–1), `gpu_temp_c`, `gpu_power_w`, `vram_used_mb`; plus per-frame `latency_ms`, `motion_complexity`, `queue_depth`, `dt_ms`, `now_ms`.

**Deadline tracking**
- EMA: `ema = 0.85·ema + 0.15·latency_ms` (α = 0.15).
- Rolling p95 over a 240-sample window; `p95 > budget` raises pressure.
- Consecutive-miss counter increments when a single frame exceeds budget, resets otherwise.

**States:** `FULL → REDUCED → MINIMAL → BYPASS`.
- Under soft pressure (`p95 > budget`, VRAM > 95% of 2560 MB, queue depth > 2, complexity > 0.92, scene-change spike, or thermal pressure): flow scale steps down by 0.05 (0.08 for scene/thermal spikes, floor 0.25) and state advances one step; cooldown = 6 samples.
- **Hard bypass:** `p95 > 1.8 × budget`, VRAM above budget, queue depth > 5, two consecutive deadline misses, or extreme thermal (temperature ≥ 90 °C under thermal pressure) → `BYPASS`.
- **Recovery:** after cooldown, sustained headroom (`p95 < 0.7 × budget`, VRAM < 80% budget, queue depth ≤ 1, no thermal pressure) for > 20 samples upgrades one state and adds +0.03 flow scale (capped at base).
- **90-frame re-probe:** after 90 bypassed frames the governor returns to `MINIMAL` with `flow_scale = max(0.4 × base, 0.25)` so bypass can never be permanent.

**Thermal trend:** temperature samples at ~750 ms (10-sample FIFO); a linear slope over the window is converted to °C/min. Thermal pressure if `temp ≥ 85 °C`, slope > 6 °C/min, or power > 95 W.

**Semantic auto mode** (only when configured mode is `Auto`):
- Fast-input criteria: velocity > 900 px/s **or** acceleration > 6000 px/s² **or** APM > 180 **or** scene-change > 0.35 → accumulate 500 ms → switch Quality → Competitive (`t_target = 1.5`, `t_current = max(t_current, 1.2)` on entry).
- Calm criteria: velocity < 120 px/s **and** acceleration < 1200 px/s² **and** APM < 60 **and** scene-change < 0.08 → accumulate 2000 ms → switch back to Quality (`t = 0.5`).
- Competitive timestep ramps from 1.2 → 1.5 over 100 ms; non-competitive modes emit `t = 0.5`.

**Safety multiplier bounds**
- Decision multiplier: 2× in Competitive (strict ceiling), 3× in Quality/Offline; `extreme_flick` (velocity > 2200 px/s or acceleration > 18000 px/s²) or ≥ 2 consecutive misses → 1× native, bypass.
- `run_detail` is enabled only in `FULL`.

**Status:** IMPLEMENTED; logic validated by the synthetic semantic-stress harness and the live CPU loop. Real WM_INPUT mouse hooks and NVML polling are **DESIGNED** (telemetry uses `nvidia-smi` subprocess sampling and default/synthetic signals).

### P5 — Presentation (`kairos-present`)

- `enter_game_mode()` requests MMCSS "Games" scheduling via `AvSetMmThreadCharacteristicsW`.
- `Pacer` targets a refresh rate with QPC deadlines and drops stale frames rather than queueing them.
- `frame_queue_parts(capacity)` returns an `rtrb` SPSC producer/consumer pair.
- `Telemetry` accumulates EMA/p95 latency, frame origins, drops, queue depth, GPU temperature/clock/utilization, VRAM budget, and a `dashboard()` string; `snapshot()` serialises for JSON.

**Status:** IMPLEMENTED. A CASO / Flip-Discard swapchain path and the transparent click-through HUD overlay (`--overlay`) are **DESIGNED**; the flag is parsed and recorded but no layered window is rendered in v3.0.0.

### GPU compute plane (`kairos-gpu`, wgpu 22 / Vulkan)

- Picks the highest-performance adapter and requests timestamp-query features when the adapter supports them (it does on the test RTX 3050 6GB Laptop GPU: `timestamp_supported = true`).
- Pipeline (`synth.wgsl`):
  1. `flow_main` — reduced-resolution SAD block matching, dispatched twice (A→B and B→A), entirely on the GPU.
  2. `warp_main` — **one fused pass**: forward/backward consistency, occlusion/ghosting guard, interpolation or extrapolation warp, and luma high-pass detail transfer.
- Host path per synthesized frame: pack textures, upload to GPU, dispatch, read back the RGB output. Upload and readback are included in `e2e_latency_ms` and excluded from `gpu_kernel_ms`.
- Timestamps: `write_timestamp` events 0–3 bracket the three dispatches; results are mapped back and converted with `queue.get_timestamp_period()`.
- The benchmark harness (`bench --gpu`) runs the 5-case matrix at 120 frames/run and records stage means (`flow_fwd_ms`, `flow_bwd_ms`, `warp_ms`, `upload_ms`, `readback_ms`) alongside latency distributions and quality metrics.

**Status:** MEASURED. The zero-copy hand-off (DXGI shared handles → wgpu texture import with fence/keyed-mutex sync) is **DESIGNED**, not measured.

---

## 5. The live control loop (`kairos-cli/src/live.rs`)

1. A capture thread (synthetic or GDI screen) pushes frames toward the synthesis thread at ~60 Hz cadence.
2. The loop **drains to the newest** frame — aggressive draining keeps latency bounded under load.
3. It estimates motion with the **CPU reference** estimator, synthesises at the governor's `t_value` (or fixed `t = 0.5` / mode default), refines detail, and samples `Governor::sample_v3` with measured latency, GPU VRAM/temperature, complexity, queue depth, `InputSignals`, frame interval and time.
4. If the governor says bypass (`!run_synth`), the loop duplicates the previous frame with origin `Duplicated`; otherwise it runs synthesis (interpolation/extrapolation per active mode).
5. The pacer waits for the next display deadline or records a drop if the source frame is already stale.
6. GPU telemetry (`nvidia-smi` subprocess) is refreshed every 60 iterations; the dashboard redraws periodically; `--semantic-stress` injects deterministic fast-input bursts (1.2 s burst / 2.4 s calm).

**Important boundary:** the live loop is the integration test for queue, governor, pacer, capture, telemetry and semantic switching. It runs the **CPU reference** synthesis path in v3.0.0, not `kairos-gpu`. Live telemetry is therefore never GPU pipeline performance evidence; GPU numbers come from `bench --gpu`.

---

## 6. Latency and memory model

- **Budget:** `1000 / (target_hz · multiplier)` with intentional headroom — 4.2 ms Competitive, 8.3 ms Quality, 33.3 ms Offline; the live `Auto` governor is constructed with the 8.3 ms budget and a 240 Hz-class target capped at 120 Hz.
- **VRAM ceiling:** 2560 MB. The CPU reference allocates no GPU memory, so benchmark VRAM delta is 0–84 MB; `bench --gpu` reports per-process VRAM deltas (0–84 MB observed in the v3 campaign). Live telemetry samples **system-wide** VRAM (~3.7 GB used on the test laptop), which already exceeds the 2560 MB engine budget — the governor honestly treats that as VRAM pressure.
- **Measured v3 GPU kernel means (120 frames/run):** 0.645 ms (720p Competitive) → 2.157 ms (1080p Quality); p95 max 3.832 ms. All inside mode budgets.
- **Measured end-to-end means:** 11.03 ms (720p Competitive) → 24.94 ms (1080p Quality). Host pack/upload (≈ 7–15.9 ms) and readback (≈ 3.9–8.9 ms) dominate; kernel compute is < 10% of E2E on the 1080p cases.
- **Next target (DESIGNED):** zero-copy capture and presentation (DXGI shared handles, CASO-aware flip presentation) to remove the upload/readback wall.

---

## 7. Failure modes and safeguards

| Failure | Detection | Response |
|---|---|---|
| Occlusion / disocclusion | Low fwd–bwd and photometric confidence | Safety gate → nearest real frame |
| Colour disagreement | Ghosting guard diff | Snap blend toward nearest frame |
| Extrapolation overshoot | Displacement clamp | Clamp displacement and blend weight |
| Latency overrun | EMA/p95 vs budget; consecutive misses | Degrade FULL → REDUCED → MINIMAL → BYPASS; two misses → 1× native |
| VRAM pressure | System/process VRAM vs 2560 MB ceiling | Degrade → bypass before hard ceiling |
| Thermal pressure | ≥ 85 °C, slope > 6 °C/min, power > 95 W | Step down flow scale; hard bypass at ≥ 90 °C with pressure |
| Scene-change spike | `scene_change_rate > 0.60` or delta > 0.35 | Step down 0.08; reset good streak |
| Extreme input flick | velocity > 2200 px/s or acceleration > 18000 px/s² | Immediate 1× native bypass |
| Capture stall | Empty queue | Duplicate previous frame, sleep 1 ms |
| Permanent bypass | 90 bypassed frames | Re-probe at MINIMAL with reduced flow scale |
| Optical provider misconfiguration | Unknown `--provider` string | Falls back to `ffx` (`ffx_wgsl_hierarchical`) label |

---

## 8. Extension points

- **Learned / vendor flow:** implement `OpticalFlowProvider` (e.g., RIFE/IFRNet/RAFT ONNX, NVIDIA Optical Flow SDK) and route the estimator through the trait; the governor and presentation planes are unchanged.
- **GPU provider dispatch:** map `FlowProviderKind` to distinct WGSL kernels (FFX-inspired hierarchical vs tiled FP16 shared-memory); the trait and config already exist.
- **Zero-copy capture / presentation:** replace `ScreenGrabber` with DXGI Desktop Duplication behind the same method signature; replace CPU readback with shared-texture presentation.
- **Engine integration:** wire `kairos-sidecar` (`KAIROS_SIDECAR_V1`) to a named shared-memory region (`Local\KAIROS_SIDECAR_V1`) consumed by Godot/Unity/Unreal plugins.
- **Detail model:** swap the luma high-pass for a distilled ONNX/FP16 network.
- **Policies:** add modes as `Config` presets; the governor consumes the budget generically.

---

## 9. Reproducibility

- `bin/kairos.exe info` — hardware, adapters, budgets, design boundaries.
- `bin/kairos.exe bench --gpu --frames 120 --out benchmarks/results_v3_gpu.json` — v3 GPU matrix (or `run_gpu_bench.bat`).
- `bin/kairos.exe bench --frames 120 --out benchmarks/results.json` — v1 CPU reference baseline (archived under `v1_cpu_reference/`).
- `bin/kairos.exe live --mode auto --source screen --seconds 15 --out benchmarks/live_v3_auto.json` (or `run_live_gpu.bat`).
- `bin/kairos.exe live --mode auto --source synthetic --seconds 12 --semantic-stress --out benchmarks/live_v3_semantic_stress.json` (or `run_auto_semantic_test.bat`).
- `python tools/make_charts.py && python tools/make_docs.py` — regenerate all five figures, the dossier (DOCX) and the 13-slide deck (PPTX) directly from the JSON artifacts.

The tooling never hard-codes performance numbers: `make_charts.py` and `make_docs.py` read `benchmarks/results.json`, `results_v2_gpu.json`, `results_v3_gpu.json`, `live_v3_auto.json` and `live_v3_semantic_stress.json`, so the documents cannot claim numbers the harness did not produce.

---

## 10. What is deliberately *not* here (v3.0.0 boundaries)

- No kernel driver, no DLL injection, no anti-cheat interaction, no game-process hooks.
- No measured zero-copy DXGI capture or CASO swapchain; the shipped live loop is CPU-reference synthesis with GDI capture.
- No learned VFI model or vendor optical-flow binding; PSNR/SSIM are reported on analytic synthetic scenes, not real games.
- No HDR-aware synthesis or per-title game profiles (roadmap items).
- No OS shared-memory mapping for the sidecar yet; protocol/reader exist as a library.

See the provenance ledger in the research dossier (`docs/KAIROS-Research-Dossier.pdf`, §7) and [`README.md`](../README.md) for the full MEASURED / IMPLEMENTED / DESIGNED mapping.
