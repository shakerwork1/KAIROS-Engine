# KAIROS v3.0.0 — Portable Windows x64 Package

This archive is a self-contained snapshot of the **KAIROS v3.0.0** research
release for Windows 10/11 x64. Nothing in this package needs to be installed:
the prebuilt CLI binary, launchers, benchmark evidence, documents and document
tooling are all included.

> **No Rust toolchain is required to run the engine.** The `bin\kairos.exe`
> binary is the same v3.0.0 build used to produce every tracked JSON artifact
> in `benchmarks\`.

## What is inside

| Path | Contents |
|---|---|
| `bin\kairos.exe` | Packaged Windows x64 CLI (`info`, `bench`, `live`) |
| `run_info.bat` | Print hardware, adapters, budgets and design boundaries |
| `run_gpu_bench.bat` | Reproduce the v3 GPU matrix (5 cases × 120 frames) |
| `run_live_gpu.bat` | Live control loop, screen capture, auto mode (15 s) |
| `run_auto_semantic_test.bat` | Deterministic semantic-stress harness (12 s) |
| `crates\`, `Cargo.toml`, `Cargo.lock`, `v1_cpu_reference\` | Full engine source (untouched by the research release; rebuild with `cargo build --release -p kairos-cli`) |
| `benchmarks\` | Official tracked JSON runs — v1 CPU, v2 GPU, v3 GPU, live auto, live semantic stress |
| `docs\` | Research dossier (PDF + DOCX), 13-slide deck (PDF + PPTX), Arabic source papers PDF, `RESEARCH_PAPERS.md`, `references.bib`, `ARCHITECTURE.md`, five charts, and the bilingual research website (`index.html` + `assets\`) |
| `tools\` | `make_charts.py` and `make_docs.py` — regenerate figures and documents directly from the JSON artifacts |
| `design_system.md` | Paper and web design system (instrument-panel editorial) |
| `README.md`, `README_PORTABLE.md`, `CHANGELOG.md`, `CITATION.cff`, `codemeta.json`, `.zenodo.json`, `LICENSE` | Documentation and citation metadata |

Excluded from this archive: `.git\`, `target\`, local caches and IDE state.
The repository history, issues and releases remain at
<https://github.com/shakerwork1/KAIROS-Engine>.

## Quick start (PowerShell or Command Prompt)

```bat
:: 1) Hardware, adapters, budgets, design boundaries
bin\kairos.exe info

:: 2) Full v3 GPU benchmark (5 cases x 120 frames, RTX 3050 class)
bin\kairos.exe bench --gpu --frames 120 --out benchmarks\results_v3_gpu.json

:: 3) Live auto-mode screen run (CPU reference path, 15 s)
bin\kairos.exe live --mode auto --source screen --seconds 15 --out benchmarks\live_v3_auto.json

:: 4) Semantic flapping stress test (synthetic, 12 s)
bin\kairos.exe live --mode auto --source synthetic --seconds 12 --semantic-stress --out benchmarks\live_v3_semantic_stress.json

:: 5) Regenerate charts and documents from the JSON evidence
python tools\make_charts.py
python tools\make_docs.py
```

The `.bat` launchers wrap the same commands. A Vulkan-capable GPU is required
for `bench --gpu` (the test campaign used an NVIDIA GeForce RTX 3050 6GB
Laptop GPU, Vulkan, driver 621.24, Windows 11 Pro x86_64). `live` runs the CPU
reference synthesis path and samples `nvidia-smi` for telemetry; see
`README.md` for the honest reading of live telemetry versus GPU benchmark
numbers.

## Document tooling (optional)

`tools\make_charts.py` requires Python 3.11+ and `matplotlib`.
`tools\make_docs.py` additionally requires `python-docx` and `python-pptx`.
PDF exports in `docs\` were produced from the DOCX/PPTX with Microsoft
Word/PowerPoint; rerunning `make_docs.py` regenerates the DOCX and PPTX, and
the shipped PDFs remain valid as published.

The scripts never hard-code benchmark numbers: they read
`benchmarks\results.json`, `benchmarks\results_v2_gpu.json`,
`benchmarks\results_v3_gpu.json`, `benchmarks\live_v3_auto.json` and
`benchmarks\live_v3_semantic_stress.json`, so prose cannot drift from the
measured artifacts.

## Verifying the download

From the directory where you extracted this archive, compare the checksum of
each file with the values published on the release page:

```powershell
Get-FileHash -Algorithm SHA256 .\bin\kairos.exe
```

The release notes list SHA-256 digests for `KAIROS_v3.0.0_Portable_Windows_x64.zip`
and the packaged binary. This archive contains no installer, no background
service and no network listener.

## Provenance and boundaries (short form)

- **MEASURED:** GPU-timestamped kernel means 0.645–2.157 ms for 720p/1080p
  Competitive/Quality/Offline (120 frames/run), 1.21×–4.99× faster than v2 at
  identical PSNR/SSIM; E2E means 11.03–24.94 ms including host upload/readback;
  v1 CPU reference 22.93–55.14 ms.
- **IMPLEMENTED:** six functional planes + wgpu compute crate + sidecar
  protocol/reader + CLI; predictive governor v3; integrated live loop on the
  CPU reference path.
- **DESIGNED (not in this build):** DXGI zero-copy capture, CASO/Flip-Discard
  presentation, transparent HUD overlay, dedicated FFX WGSL / tiled-FP16 GPU
  provider dispatch, NVIDIA Optical Flow SDK / NVML bindings, real `WM_INPUT`
  hooks, OS shared-memory mapping for the sidecar.
- **Synthetic benchmark scenes only:** PSNR/SSIM are measured against an
  analytic continuous-time scene, not real gameplay.
- **Cosmetic legacy note:** `bin\kairos.exe info` prints `????` on the author
  line because the legacy build embedded placeholder characters; the engine
  source and binary were deliberately not modified in this documentation
  release. All documents and metadata carry the correct name.

## License and citation

MIT © 2026 Shaker Ahmed Tawfiq Al-Aroury (شاكر أحمد توفيق العاروري),
Amman Arab University. See `LICENSE` and `CITATION.cff`. For citation details
see `README.md` or the project page <https://shakerwork1.github.io/KAIROS-Engine/>.
