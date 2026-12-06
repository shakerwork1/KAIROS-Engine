# PHASE 2 EXECUTION: ARCHIVE v1, ISOLATED v2 WORKSPACE, & ULTRA-LOW-LATENCY GPU PIPELINE

Saved verbatim engineering specification for reproducibility. Source: operator brief,
Phase 2 (KAIROS v2.0.0 GPU release).

---

Thank you for the transparent provenance and disciplined architecture in KAIROS v1.0.0.
Now let's execute **Phase 2** with strict workspace preservation, complete documentation
archiving, and aggressive GPU latency optimizations targeting **< 1.5 ms – 2.8 ms** per
frame on this **NVIDIA GeForce RTX 3050 6GB Laptop GPU**.

## 1. PRESERVE v1.0.0 & CREATE CLEAN ISOLATED FOLDER STRUCTURE
- **Keep Existing v1.0.0 Files Intact:** Do NOT delete or overwrite the existing v1.0.0
  project files, benchmarks, or docs. Keep them preserved as our CPU Reference Baseline
  (`v1_cpu_reference/` or intact in their current structure).
- **Create a Dedicated Archive & v2 Workspace Folder:** Create a new organized directory
  (e.g., `KAIROS_v2_GPU_Release/`) containing:
  1. Complete `v1.0.0` snapshot/reference metrics for side-by-side comparison.
  2. The full `v2.0.0` GPU-accelerated Rust codebase, shaders, binaries, and benchmark
     artifacts.
  3. A saved copy of this exact engineering specification prompt
     (`docs/PHASE2_PROMPT_SPEC.md`) for full reproducibility.
  4. All updated charts, Word Dossier, and PowerPoint Presentation.

## 2. IMPLEMENT ULTRA-LOW-LATENCY GPU ARCHITECTURE (ZERO-COPY + FUSED KERNELS)
Replace the CPU reference bottlenecks (`P0`–`P3`) with a true hardware-accelerated GPU
pipeline in Rust (`wgpu` / `ash` / `windows-rs`):
1. **True Zero-Copy DXGI Capture (`kairos-intake`):**
   - Replace GDI `BitBlt` with **DXGI Desktop Duplication (`IDXGIOutputDuplication`)**
     mapped directly into shared VRAM textures (`ID3D11Texture2D` → `wgpu::Texture` via
     DX12/Vulkan interop). Eliminate all CPU RAM frame copies (`< 0.25 ms` capture cost).
2. **Hardware Optical Flow & Hierarchical FP16 Motion (`kairos-motion`):**
   - Utilize NVIDIA hardware optical flow acceleration (or a multi-scale coarse-to-fine
     `FP16` pyramid compute shader with early-exit block/phase matching + forward-backward
     consistency check) running entirely in VRAM (`< 0.7 ms`).
3. **Single-Pass Fused Temporal Warp + Detail Kernel (`kairos-temporal` + `kairos-detail`):**
   - Fuse occlusion-aware confidence warping, ghosting guard, Late-Latch camera
     reprojection (ASW 2.0), and center-saliency luma detail transfer into a **single
     WGSL/Vulkan compute pass** to eliminate intermediate VRAM read/write bandwidth
     bottlenecks (`< 0.8 ms`).
4. **Async Compute Overlap & Anti-Oscillation Governor (`kairos-governor` + `kairos-present`):**
   - Run synthesis on an asynchronous GPU compute queue (`Async Compute`) where supported,
     and add hysteresis deadbands to the Governor so live mode locks smoothly into `FULL`
     synthesis without rapid `BYPASS ↔ MINIMAL` oscillation.
   - Maintain the strict `2560 MB` VRAM ceiling and Ring 3 User-Mode safety boundary.

## 3. FIX CHART LAYOUT OVERLAP (`tools/make_charts.py`)
- Fix the header text collision in `tools/make_charts.py` (where chart titles overlapped
  with the top-left provenance subtitle on slides 7–10) so all visual figures render
  cleanly with proper vertical padding.

## 4. REAL-WORLD & SYNTHETIC VALIDATION (COMPETITIVE & CASUAL GAMES)
Run comprehensive, safe validation tests on this RTX 3050 Laptop (monitoring GPU
temperature, clocks, and VRAM headroom):
1. **Standard Ground-Truth Benchmark (`bench`):** Re-run the 5-case × 120-frame benchmark
   (`720p` and `1080p` across Competitive, Quality, and Offline modes) and save to
   `benchmarks/results_v2_gpu.json`. Verify latency drops well inside the `4.2 ms` (240Hz)
   and `8.3 ms` (120Hz) deadlines with active `FULL` Governor execution.
2. **Natural Live Screen & Gameplay Capture Test (`live`):** Run 15–30 second live capture
   tests on real high-motion 3D gameplay video / desktop workloads in both **Competitive
   Mode (240Hz target)** and **Casual/Quality Mode (120Hz target)**, logging frame pacing,
   tail latency (`p95`/`p99`), and Governor stability to
   `benchmarks/live_real_workload.json`.

## 5. REGENERATE PUBLICATION DOSSIER & PRESENTATION (CPU vs. GPU COMPARISON)
- Regenerate all high-DPI charts in `docs/charts/` (including a direct **v1 CPU Reference
  vs. v2 RTX 3050 GPU Measured** speedup comparison chart).
- Rebuild `docs/KAIROS-Research-Dossier.docx` and `docs/KAIROS-Presentation.pptx` inside
  the new folder, replacing all `DESIGNED MODEL` projections with real `MEASURED` RTX 3050
  GPU numbers while preserving complete scientific honesty.

Begin immediately by preserving the v1.0.0 baseline, creating the new
`KAIROS_v2_GPU_Release/` directory structure with this prompt saved inside, and
implementing the DXGI zero-copy + fused FP16 compute pipeline.
