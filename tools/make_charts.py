#!/usr/bin/env python
"""Generate KAIROS v3 benchmark figures (v1 CPU vs v2 GPU vs v3 GPU).

Design: instrument-panel editorial (see design_system.md). Provenance is
stamped on every figure and every figure reads only from tracked JSON
artifacts in ``benchmarks/``:
  * results.json                    (v1 CPU reference)
  * results_v2_gpu.json             (v2 GPU, 120 frames/run)
  * results_v3_gpu.json             (v3 GPU, 120 frames/run)
  * live_v3_auto.json               (v3 live auto, screen capture, 15 s)
  * live_v3_semantic_stress.json    (v3 live auto, synthetic stress, 12 s)
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parents[1]
BENCH = BASE / "benchmarks"
OUT = BASE / "docs" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

V1 = BENCH / "results.json"
V2 = BENCH / "results_v2_gpu.json"
V3 = BENCH / "results_v3_gpu.json"
LIVE_AUTO = BENCH / "live_v3_auto.json"
LIVE_STRESS = BENCH / "live_v3_semantic_stress.json"

INK = "#14171A"; PAPER = "#F4EFE6"; PAPER_HI = "#FBF8F1"
AMBER = "#E8A33D"; TEAL = "#3FB6A8"; CORAL = "#E4572E"; SLATE = "#5C6670"; GRID = "#CFC6B8"
AMBER_DARK = "#8A5510"; TEAL_DARK = "#1D6B63"; CORAL_DARK = "#A93A18"

available = {f.name for f in font_manager.fontManager.ttflist}
SERIF = next((f for f in ("Georgia", "Cambria", "DejaVu Serif") if f in available), "DejaVu Serif")
MONO = next((f for f in ("Consolas", "Cascadia Mono", "DejaVu Sans Mono") if f in available), "DejaVu Sans Mono")

plt.rcParams.update({
    "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
    "font.family": "serif", "font.serif": [SERIF, "DejaVu Serif"],
    "font.monospace": [MONO, "DejaVu Sans Mono"],
    "text.color": INK, "axes.edgecolor": INK, "axes.labelcolor": INK, "axes.titlecolor": INK,
    "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
    "savefig.dpi": 220, "figure.dpi": 120,
})

CASES = ["720p Competitive", "720p Quality", "1080p Competitive", "1080p Quality", "720p Offline"]
BUDGETS = {"720p Competitive": 4.2, "720p Quality": 8.3, "1080p Competitive": 4.2, "1080p Quality": 8.3, "720p Offline": 33.3}


def load(path: Path) -> dict:
    with open(path, "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


V1D, V2D, V3D = load(V1), load(V2), load(V3)
AUTO, STRESS = load(LIVE_AUTO), load(LIVE_STRESS)


def key_of(run: dict) -> str:
    return f"{'720p' if run['width'] == 1280 else '1080p'} {run['mode'].title()}"


def map_runs(data: dict, path: str) -> dict:
    out = {}
    for run in data["runs"]:
        cur = run
        for part in path.split("."):
            cur = cur[part]
        out[key_of(run)] = cur
    return out


def header(fig, title: str, stamp: str, subtitle: str | None = None, top: float | None = None):
    fig.text(0.012, 0.982, stamp.upper(), ha="left", va="top", fontsize=7.6,
             fontfamily=MONO, fontweight="bold", color=CORAL_DARK if "DESIGNED" in stamp else SLATE)
    fig.text(0.012, 0.948, title, ha="left", va="top", fontsize=15.5,
             fontfamily=SERIF, fontweight="bold", color=INK)
    if subtitle:
        fig.text(0.012, 0.908, subtitle, ha="left", va="top", fontsize=8.6,
                 fontfamily=SERIF, color=SLATE, style="italic")


def footer(fig, text: str, y: float = 0.014):
    fig.text(0.012, y, text, ha="left", va="bottom", fontsize=6.9,
             fontfamily=MONO, color=SLATE)


def save(fig, name: str):
    path = OUT / name
    fig.savefig(path, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)
    # Flatten to opaque RGB: matplotlib writes RGBA PNGs whose alpha channel makes
    # Microsoft Word's PDF layout spin indefinitely when embedded in the dossier.
    from PIL import Image
    with Image.open(path) as im:
        im.convert("RGB").save(path, "PNG", optimize=True)
    print(f"  chart: {path.name}")
    return path


def style_axes(ax):
    ax.spines["left"].set_color(INK)
    ax.spines["bottom"].set_color(INK)
    ax.tick_params(axis="both", labelsize=8, length=3)


def chart_latency():
    v1 = map_runs(V1D, "latency_ms.mean")
    v2k = map_runs(V2D, "gpu_kernel_ms.mean")
    v3k = map_runs(V3D, "gpu_kernel_ms.mean")
    v3e = map_runs(V3D, "e2e_latency_ms.mean")
    x = list(range(len(CASES)))
    fig, ax = plt.subplots(figsize=(11.0, 5.9))
    w = 0.26
    bars = [
        ([v1[c] for c in CASES], -w, SLATE, "v1 CPU pipeline mean"),
        ([v2k[c] for c in CASES], 0.0, TEAL, "v2 GPU kernel mean"),
        ([v3k[c] for c in CASES], w, AMBER, "v3 GPU kernel mean"),
    ]
    for vals, off, color, label in bars:
        ax.bar([i + off for i in x], vals, w * 0.92, color=color, edgecolor=INK, linewidth=0.55, label=label, zorder=3)
        for i, v in enumerate(vals):
            ax.text(i + off, v * 1.13, f"{v:.2f}", ha="center", va="bottom", fontsize=6.6,
                    fontfamily=MONO, color=INK, zorder=4)
    for i, c in enumerate(CASES):
        ax.hlines(BUDGETS[c], i - 0.40, i + 0.40, colors=CORAL, linewidth=1.7, linestyle=(0, (4, 2)), zorder=5)
        ax.text(i + 0.41, BUDGETS[c] * 1.08, f"budget {BUDGETS[c]:g} ms", va="bottom", ha="left",
                fontsize=6.2, fontfamily=MONO, color=CORAL_DARK,
                bbox=dict(facecolor=PAPER, edgecolor="none", pad=0.6))
    ax.set_yscale("log")
    ax.set_ylim(0.3, 140)
    ax.set_yticks([0.5, 1, 2, 5, 10, 20, 50, 100])
    ax.set_yticklabels(["0.5", "1", "2", "5", "10", "20", "50", "100"], fontfamily=MONO, fontsize=7.4)
    ax.set_xticks(x)
    ax.set_xticklabels([c.replace(" ", "\n") for c in CASES], fontsize=8.4)
    ax.set_ylabel("latency (ms, log scale)", fontsize=8.8)
    ax.axhline(0, color=INK, linewidth=0.8)
    ax.legend(frameon=False, loc="upper left", fontsize=7.6, ncol=3, bbox_to_anchor=(0.0, 1.08))
    style_axes(ax)
    header(fig, "Latency across generations",
           "MEASURED · v1 CPU reference · v2 GPU · v3 GPU (120 frames/run)",
           "Bars: mean latency. v1 is the full CPU pipeline; v2/v3 are timestamped GPU kernels. Dashed coral = per-mode deadline budget.")
    fig.subplots_adjust(left=0.075, right=0.985, top=0.775, bottom=0.115)
    footer(fig, "RTX 3050 6GB Laptop GPU (Vulkan) · v1: results.json · v2: results_v2_gpu.json · v3: results_v3_gpu.json")
    return save(fig, "01_latency_budget.png")


def chart_quality():
    v1p, v2p, v3p = (map_runs(d, "quality.psnr_db") for d in (V1D, V2D, V3D))
    v1s, v2s, v3s = (map_runs(d, "quality.ssim") for d in (V1D, V2D, V3D))
    x = list(range(len(CASES)))
    w = 0.26
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 5.3), gridspec_kw={"wspace": 0.22})
    for ax, series, ylim, ylabel, title in [
        (ax1, [(v1p, SLATE, "v1 CPU"), (v2p, TEAL, "v2 GPU"), (v3p, AMBER, "v3 GPU")], (24, 37.5), "PSNR (dB)", "Reconstruction PSNR (higher is better)"),
        (ax2, [(v1s, SLATE, "v1 CPU"), (v2s, TEAL, "v2 GPU"), (v3s, AMBER, "v3 GPU")], (0.965, 1.004), "SSIM", "Structural similarity (higher is better)"),
    ]:
        for off, (vals, color, label) in zip((-w, 0.0, w), series):
            ax.bar([i + off for i in x], [vals[c] for c in CASES], w * 0.92, color=color,
                   edgecolor=INK, linewidth=0.5, label=label, zorder=3)
        ax.set_ylim(*ylim)
        ax.set_xticks(x)
        ax.set_xticklabels([c.replace(" ", "\n") for c in CASES], fontsize=7.3)
        ax.set_ylabel(ylabel, fontsize=8.6)
        ax.set_title(title, loc="left", fontsize=9.4, fontfamily=SERIF, fontweight="bold", pad=8)
        ax.legend(frameon=False, fontsize=7.0, ncol=3, loc="upper left", bbox_to_anchor=(0.0, 1.0))
        style_axes(ax)
    for i, c in enumerate(CASES):
        ax1.text(i + w, v3p[c] + 0.25, f"{v3p[c]:.1f}", ha="center", fontsize=6.2, fontfamily=MONO)
        ax2.text(i + w, v3s[c] + 0.0012, f"{v3s[c]:.3f}", ha="center", fontsize=6.0, fontfamily=MONO)
    header(fig, "Quality is preserved while compute moves to the GPU",
           "MEASURED · analytic ground truth at exact fractional t",
           "Interpolation t = 0.5, extrapolation t = 1.5. v3 matches v2 fidelity at a fraction of kernel time; v1 CPU reference is shown for scale.")
    fig.subplots_adjust(left=0.065, right=0.985, top=0.76, bottom=0.125)
    footer(fig, "Sources: results.json · results_v2_gpu.json · results_v3_gpu.json (120 frames/run, RTX 3050 6GB Laptop GPU, Vulkan).")
    return save(fig, "02_reconstruction_quality.png")


def chart_v3_breakdown():
    runs = V3D["runs"]
    labels = [key_of(r).replace(" ", "\n") for r in runs]
    fwd = [r.get("flow_fwd_ms", 0.0) for r in runs]
    bwd = [r.get("flow_bwd_ms", 0.0) for r in runs]
    warp = [r.get("warp_ms", 0.0) for r in runs]
    totals = [r["gpu_kernel_ms"]["mean"] for r in runs]
    x = list(range(len(runs)))
    fig, ax = plt.subplots(figsize=(11.0, 5.6))
    ax.bar(x, fwd, 0.56, color=AMBER, edgecolor=INK, linewidth=0.5, label="flow forward (GPU)", zorder=3)
    ax.bar(x, bwd, 0.56, bottom=fwd, color=TEAL, edgecolor=INK, linewidth=0.5, label="flow backward (GPU)", zorder=3)
    bottom = [a + b for a, b in zip(fwd, bwd)]
    ax.bar(x, warp, 0.56, bottom=bottom, color=SLATE, edgecolor=INK, linewidth=0.5, label="fused warp + confidence + detail (GPU)", zorder=3)
    for i, (r, total) in enumerate(zip(runs, totals)):
        ax.text(i, total + 0.10, f"Σ stages {sum([fwd[i], bwd[i], warp[i]]):.2f} ms\nmean {total:.3f} ms",
                ha="center", va="bottom", fontsize=6.9, fontfamily=MONO, fontweight="bold", linespacing=1.25)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylabel("GPU kernel time (ms)", fontsize=8.8)
    ax.set_ylim(0, max(totals) * 1.38)
    ax.legend(frameon=False, fontsize=7.4, ncol=3, loc="upper left", bbox_to_anchor=(0.0, 1.075))
    style_axes(ax)
    header(fig, "v3 GPU kernel stage breakdown",
           "MEASURED · wgpu/Vulkan GPU timestamp queries",
           "Kernel-only timings: two SAD flow dispatches and one fused warp/detail pass. Host upload/readback are excluded here (see E2E table).")
    fig.subplots_adjust(left=0.075, right=0.985, top=0.765, bottom=0.12)
    footer(fig, "Source: benchmarks/results_v3_gpu.json · RTX 3050 6GB Laptop GPU, Vulkan, timestamps on · all cases sit well inside their 4.2–33.3 ms budgets.")
    return save(fig, "03_phase_breakdown.png")


def chart_throughput():
    v1_out = map_runs(V1D, "effective_output_fps")
    v2_kfps = {k: (2000.0 / map_runs(V2D, "gpu_kernel_ms.mean")[k]) for k in CASES}
    v3_kfps = {k: (2000.0 / map_runs(V3D, "gpu_kernel_ms.mean")[k]) for k in CASES}
    v3_efps = {k: (2000.0 / map_runs(V3D, "e2e_latency_ms.mean")[k]) for k in CASES}
    x = list(range(len(CASES)))
    w = 0.20
    fig, ax = plt.subplots(figsize=(11.0, 5.6))
    series = [
        ([v1_out[c] for c in CASES], -1.5 * w, SLATE, "v1 CPU effective output (measured)"),
        ([v2_kfps[c] for c in CASES], -0.5 * w, TEAL, "v2 GPU kernel-only ceiling (×2)"),
        ([v3_kfps[c] for c in CASES], 0.5 * w, AMBER, "v3 GPU kernel-only ceiling (×2)"),
        ([v3_efps[c] for c in CASES], 1.5 * w, "#C97A2B", "v3 end-to-end incl. transfer (×2)"),
    ]
    for vals, off, color, label in series:
        ax.bar([i + off for i in x], vals, w * 0.9, color=color, edgecolor=INK, linewidth=0.5, label=label, zorder=3)
        for i, v in enumerate(vals):
            ax.text(i + off, v * 1.1, f"{v:.0f}", ha="center", va="bottom", fontsize=6.0,
                    fontfamily=MONO, rotation=90)
    ax.axhline(60, color=CORAL, linewidth=1.3, linestyle=(0, (5, 3)), zorder=4)
    ax.text(len(CASES) - 0.48, 66, "60 fps source", ha="right", fontsize=6.9, fontfamily=MONO, color=CORAL_DARK)
    ax.set_yscale("log")
    ax.set_ylim(20, 9000)
    ax.set_yticks([30, 60, 120, 240, 480, 1000, 2000, 4000])
    ax.set_yticklabels(["30", "60", "120", "240", "480", "1k", "2k", "4k"], fontfamily=MONO, fontsize=7.4)
    ax.set_xticks(x)
    ax.set_xticklabels([c.replace(" ", "\n") for c in CASES], fontsize=8.3)
    ax.set_ylabel("effective output frames per second (log)", fontsize=8.8)
    ax.legend(frameon=False, fontsize=7.2, ncol=2, loc="upper left", bbox_to_anchor=(0.0, 1.085))
    style_axes(ax)
    header(fig, "Throughput potential and the transfer bottleneck",
           "MEASURED · derived from measured latencies (2000 / latency_ms for 2× synthesis)",
           "Kernel-only bars show compute headroom. The gap to end-to-end frames exposes host upload/readback — the target of the designed single-copy path.")
    fig.subplots_adjust(left=0.08, right=0.985, top=0.76, bottom=0.12)
    footer(fig, "v1: measured effective_output_fps · v2/v3 kernel and e2e derived from results_v2_gpu.json / results_v3_gpu.json.")
    return save(fig, "04_throughput.png")


def chart_governor():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 5.3), gridspec_kw={"wspace": 0.22})
    cats = ["Native", "Interpolated", "Extrapolated", "Duplicated"]
    colors = [SLATE, TEAL, AMBER, CORAL]
    for ax, run, title, sub in [
        (ax1, AUTO, "Live screen run · auto mode",
         f"{AUTO['snapshot']['frames']} frames, {AUTO['snapshot']['uptime_s']:.0f} s, {AUTO['resolution']}, source: {AUTO['source']}"),
        (ax2, STRESS, "Semantic flapping stress · auto mode",
         f"{STRESS['snapshot']['frames']} frames, {STRESS['snapshot']['uptime_s']:.0f} s, {STRESS['resolution']}, synthetic stress"),
    ]:
        snap = run["snapshot"]
        vals = [snap["origin_native"], snap["origin_interpolated"], snap["origin_extrapolated"], snap["origin_duplicated"]]
        bars = ax.bar(cats, vals, 0.62, color=colors, edgecolor=INK, linewidth=0.55, zorder=3)
        total = max(1, sum(vals))
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + total * 0.015, f"{v}", ha="center", va="bottom",
                    fontsize=7.4, fontfamily=MONO, fontweight="bold")
        ax.set_ylim(0, total * 1.32)
        ax.set_ylabel("frames by origin", fontsize=8.4)
        ax.set_xticks(range(4))
        ax.set_xticklabels(["Native", "Interp.", "Extrap.", "Dupl."], fontsize=7.8)
        ax.text(0.0, 1.115, title, transform=ax.transAxes, fontsize=9.8, fontfamily=SERIF,
                fontweight="bold", color=INK, va="bottom", ha="left")
        ax.text(0.0, 1.045, sub, transform=ax.transAxes, fontsize=6.9, fontfamily=MONO,
                color=SLATE, va="bottom", ha="left")
        ax.text(0.02, 0.975,
                f"in {snap['input_fps']:.1f} / out {snap['output_fps']:.1f} fps\n"
                f"switches {run['mode_switches']} · final {run['active_mode_final']}\n"
                f"governor {run['governor_final_state']} · bypass {run['governor_bypass_rate']:.2f}\n"
                f"dropped {snap['dropped']} · t_final {run['t_final']:.2f}",
                transform=ax.transAxes, ha="left", va="top", fontsize=6.7, fontfamily=MONO,
                color=INK, linespacing=1.45,
                bbox=dict(boxstyle="square,pad=0.45", facecolor=PAPER_HI, edgecolor=GRID, linewidth=0.8))
        style_axes(ax)
    header(fig, "Governor telemetry under the live CPU-reference loop",
           "MEASURED · live auto + semantic stress harness",
           "Strict budgets (4.2 / 8.3 ms) keep the CPU reference loop in bypass; dwell/ramp logic still switches Quality to Competitive once per run.")
    fig.subplots_adjust(left=0.065, right=0.985, top=0.695, bottom=0.125)
    footer(fig, "Sources: live_v3_auto.json (screen, 15 s) · live_v3_semantic_stress.json (synthetic, 12 s). Live GPU path is DESIGNED.")
    return save(fig, "05_governor_telemetry.png")


def main():
    print("KAIROS v3 chart generation")
    files = [chart_latency(), chart_quality(), chart_v3_breakdown(), chart_throughput(), chart_governor()]
    # Remove legacy figure name if present so the manifest and folder stay in sync.
    legacy = OUT / "05_gpu_projection.png"
    if legacy.exists():
        legacy.unlink()
    manifest = {
        "version": "v3.0.0",
        "author": "Shaker Ahmed Tawfiq Al-Aroury (شاكر أحمد توفيق العاروري)",
        "sources": [
            "benchmarks/results.json",
            "benchmarks/results_v2_gpu.json",
            "benchmarks/results_v3_gpu.json",
            "benchmarks/live_v3_auto.json",
            "benchmarks/live_v3_semantic_stress.json",
        ],
        "files": [p.name for p in files],
        "provenance": "MEASURED where labels indicate; no synthetic performance numbers. DESIGNED items are labelled in prose and never charted as measurements.",
    }
    (OUT / "chart_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("  chart: chart_manifest.json")


if __name__ == "__main__":
    main()
