# Changelog

All notable changes to KAIROS are recorded here. The project is a research
artifact and engine; the engine source (`crates/`, `Cargo.toml`, `Cargo.lock`,
`bin/kairos.exe`, `v1_cpu_reference/`, `run_*.bat`) is unchanged in the
documentation/publishing release described below — only documentation,
website, evidence packaging and document tooling changed.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versions follow [Semantic Versioning](https://semver.org/).

## [3.0.0] — 2026-12-28 (research publication & documentation release)

### Added
- **Bilingual research website** (`docs/index.html`, `docs/assets/`) served by
  GitHub Pages at <https://shakerwork1.github.io/KAIROS-Engine/>: Arabic-first
  RTL with an English LTR toggle, measured benchmark tables, five regenerated
  charts, live telemetry, papers ledger, artifact downloads, quick start and
  citation. Design system documented in `design_system.md` §9.
- **Research register** `docs/RESEARCH_PAPERS.md` — bilingual (AR/EN) curated
  bibliography: 12 core papers, 10 neural-architecture paradigms, extended
  bibliography, reading paths, verification ledger and KAIROS positioning.
- **BibTeX bibliography** `docs/references.bib` — 35 entries, every identifier
  verified via arXiv/Crossref (Dec 2026).
- **Archived Arabic source papers** `docs/papers/KAIROS_Research_Papers_AR.pdf`
  (original two-page dossier) with a verification note in
  `docs/papers/README.md`.
- **Research dossier** `docs/KAIROS-Research-Dossier.docx` and PDF (13 pages)
  and **presentation** `docs/KAIROS-Presentation.pptx` and PDF (13 slides),
  generated from tracked benchmark JSON by `tools/make_docs.py`.
- **Portable package** `KAIROS_v3.0.0_Portable_Windows_x64.zip` attached to the
  GitHub Release, with `README_PORTABLE.md` inside and in the repository.
- **Metadata:** `codemeta.json`, `.zenodo.json`, completed `CITATION.cff`
  (Arabic affiliation, repo URL, homepage, keywords, references).
- **Five benchmark figures** generated from JSON in `docs/charts/` plus
  `chart_manifest.json`: latency across generations and budgets, reconstruction
  quality, v3 kernel stage breakdown, throughput vs host transfer, and governor
  live telemetry.

### Changed
- **Official v3.0.0 evidence** now uses the full 120-frame-per-case runs of
  2026-12-07 (`benchmarks/results_v3_gpu.json`) and the newer live telemetry
  runs (`live_v3_auto.json`, `live_v3_semantic_stress.json`); quick 60-frame
  runs are superseded and excluded from documents.
- **`README.md`** fully rewritten: bilingual AR/EN, author/affiliation,
  v1/v2/v3 tables, live telemetry with honest interpretation, provenance
  ledger, papers, reproducibility, limitations, roadmap and citation.
- **`docs/ARCHITECTURE.md`** rewritten for v3.0.0: ten crates, six planes plus
  GPU compute and sidecar, exact governor thresholds, measured versus designed
  boundaries, corrected glyphs.
- **`tools/make_charts.py`** rewritten to read only tracked JSON artifacts and
  emit five figures + manifest (replaces the old projection chart).
- **`tools/make_docs.py`** rewritten to generate both DOCX and PPTX from the
  JSON artifacts, with tables for v1/v2/v3, stage breakdown, live telemetry,
  figures, provenance ledger, threats to validity and 35 references.
- Repaired corrupted `????` Arabic text in `README.md` and `CITATION.cff`.

### Corrected
- Three erroneous arXiv identifiers in the Arabic source dossier were replaced
  with verified records:
  - ExtraSS: `arXiv:2311.09725` (particle physics) → `DOI:10.1145/3610548.3618224`.
  - BiFormer: `arXiv:2304.04393` (condensed-matter physics) →
    `arXiv:2304.02225` (full CVPR title).
  - Neural Supersampling: `arXiv:2007.00171` (Boolean-network control) →
    `DOI:10.1145/3386569.3392376`.
  - ExtraNet (listed without identifier) → `DOI:10.1145/3478513.3480531`.
- The original Arabic PDF is preserved unmodified for archival purposes; the
  corrections are applied in all derived documents.

### Engine
- No changes to engine source or binary in this release. All v3.0.0 engine
  capabilities (wgpu/Vulkan compute pipeline, predictive governor v3, live
  control loop, sidecar protocol) are the same code that produced the measured
  artifacts.

## [3.0.0] — 2026-12-06 (engine v3)

### Engine highlights (from the v3 campaign)
- **wgpu 22 / Vulkan compute pipeline:** `flow_main` (dispatched twice, A→B and
  B→A) plus a single fused `warp_main` pass (consistency, occlusion/ghosting
  guard, warp, luma detail), timed with GPU timestamp queries.
- **Predictive multi-signal governor v3:** EMA/p95 deadline tracking (240-sample
  window), VRAM/queue/complexity/scene-change/thermal pressure, states
  `FULL → REDUCED → MINIMAL → BYPASS`, 90-frame re-probe, multiplier caps and
  semantic auto switching with 500 ms / 2000 ms dwell and 1.2 → 1.5 ramp over
  100 ms.
- **Measured speed-up:** kernel means 0.645–2.157 ms, 1.21×–4.99× faster than
  v2 at identical PSNR/SSIM; E2E means 11.03–24.94 ms.
- **OpticalFlowProvider trait** and **`KAIROS_SIDECAR_V1`** (`KSV1`) protocol
  header + reader.

## [2.0.0] — 2026-12-06

- First wgpu/Vulkan compute synthesis path (`flow_main` + warp), GPU timestamp
  instrumentation, GPU benchmark harness (`bench --gpu`).
- Kernel means 1.467–8.174 ms; E2E 12.97–36.60 ms; baseline for v3.

## [1.0.0] — 2026-12-05

- CPU reference engine (archived under `v1_cpu_reference/`), deterministic
  analytic synthetic scene, six-plane architecture, initial governor and CLI.
- Full-pipeline means 22.93–55.14 ms; PSNR 27.34–27.91 dB, SSIM 0.977–0.979.

[3.0.0]: https://github.com/shakerwork1/KAIROS-Engine/releases/tag/v3.0.0
