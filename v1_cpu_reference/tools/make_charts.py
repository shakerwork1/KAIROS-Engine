#!/usr/bin/env python
"""Generate KAIROS benchmark figures from benchmarks/results.json.

Design language: "instrument-panel editorial" (see design_system.md).
Every figure carries a provenance stamp: MEASURED / IMPLEMENTED / DESIGNED MODEL.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parents[1]
RESULTS = BASE / "benchmarks" / "results.json"
OUT = BASE / "docs" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#14171A"
PAPER = "#F4EFE6"
PAPER_HI = "#FBF8F1"
AMBER = "#E8A33D"
TEAL = "#3FB6A8"
CORAL = "#E4572E"
SLATE = "#5C6670"
GRID = "#CFC6B8"

# Pick fonts that actually exist, degrade gracefully.
_available = {f.name for f in font_manager.fontManager.ttflist}
SERIF = next((f for f in ("Georgia", "Cambria", "DejaVu Serif") if f in _available), "DejaVu Serif")
MONO = next((f for f in ("Consolas", "Cascadia Mono", "DejaVu Sans Mono") if f in _available), "DejaVu Sans Mono")

plt.rcParams.update({
    "figure.facecolor": PAPER,
    "axes.facecolor": PAPER,
    "savefig.facecolor": PAPER,
    "font.family": "serif",
    "font.serif": [SERIF, "DejaVu Serif"],
    "font.monospace": [MONO, "DejaVu Sans Mono"],
    "text.color": INK,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "axes.titlecolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.7,
    "axes.axisbelow": True,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "figure.dpi": 110,
})


def load():
    with open(RESULTS, "r", encoding="utf-8") as fh:
        return json.load(fh)


def case_label(run):
    res = run["resolution"].replace("x", "×")
    return f'{res} · {run["mode"].title()}'


def style_title(ax, title, stamp, subtitle=None):
    ax.set_title(title, fontsize=15, fontweight="bold", fontfamily=SERIF, loc="left", pad=34)
    ax.text(0.0, 1.12, stamp, transform=ax.transAxes, fontsize=8, fontfamily=MONO,
            fontweight="bold", color=CORAL if "DESIGNED" in stamp else SLATE)
    if subtitle:
        ax.text(0.0, 1.062, subtitle, transform=ax.transAxes, fontsize=8.5,
                fontfamily=SERIF, color=SLATE, style="italic")


def stamp_caption(fig, text):
    fig.text(0.5, -0.02, text, ha="center", va="top", fontsize=7.5,
             fontfamily=MONO, color=SLATE)


def save(fig, name):
    path = OUT / name
    fig.savefig(path)
    plt.close(fig)
    print(f"  chart: {path.name}")
    return path


def chart_latency(data):
    runs = data["runs"]
    labels = [case_label(r) for r in runs]
    mean = [r["latency_ms"]["mean"] for r in runs]
    p95 = [r["latency_ms"]["p95"] for r in runs]
    budget = [r["governor"]["budget_ms"] for r in runs]

    fig, ax = plt.subplots(figsize=(9.6, 5.4))
    x = range(len(runs))
    w = 0.36
    b1 = ax.bar([i - w / 2 for i in x], mean, w, color=AMBER, edgecolor=INK,
                linewidth=0.6, label="mean latency", zorder=3)
    b2 = ax.bar([i + w / 2 for i in x], p95, w, color=TEAL, edgecolor=INK,
                linewidth=0.6, alpha=0.9, label="p95 latency", zorder=3)
    for i, b in enumerate(budget):
        ax.hlines(b, i - 0.46, i + 0.46, colors=CORAL, linewidth=2.2, zorder=5)
        ax.text(i + 0.47, b, f"{b:g} ms", va="center", ha="left", fontsize=7.5,
                fontfamily=MONO, color=CORAL, fontweight="bold")
    for bars in (b1, b2):
        for rect in bars:
            h = rect.get_height()
            ax.text(rect.get_x() + rect.get_width() / 2, h + 0.8, f"{h:.1f}",
                    ha="center", va="bottom", fontsize=7.5, fontfamily=MONO, color=INK)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("per-frame latency (ms)", fontfamily=SERIF)
    ax.set_ylim(0, max(p95) * 1.18)
    ax.legend(frameon=False, loc="upper left", fontsize=8.5, ncol=3,
              bbox_to_anchor=(0.0, 1.0))
    style_title(ax, "Synthesis latency vs. mode budget",
                "MEASURED · CPU REFERENCE",
                "Coral rule = governor latency budget. All runs over budget, so the governor falls back (BYPASS).")
    stamp_caption(fig, f'{data["hardware"]["cpu"]} · {data["hardware"]["gpu"]["name"]} · '
                       f'{data["frames_per_run"]} frames/run · source {data["source_fps"]:g} fps')
    return save(fig, "01_latency_budget.png")


def chart_quality(data):
    runs = data["runs"]
    labels = [case_label(r) for r in runs]
    psnr = [r["quality"]["psnr_db"] for r in runs]
    ssim = [r["quality"]["ssim"] for r in runs]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.6), gridspec_kw={"width_ratios": [1.15, 1]})
    x = list(range(len(runs)))
    bars = ax1.bar(x, psnr, color=AMBER, edgecolor=INK, linewidth=0.6, zorder=3)
    for rect, v in zip(bars, psnr):
        ax1.text(rect.get_x() + rect.get_width() / 2, v + 0.15, f"{v:.2f}",
                 ha="center", va="bottom", fontsize=7.5, fontfamily=MONO)
    ax1.set_xticks(x)
    ax1.set_xticklabels([l.replace(" · ", "\n") for l in labels], fontsize=7.5)
    ax1.set_ylabel("PSNR (dB)", fontfamily=SERIF)
    ax1.set_ylim(0, 33)
    style_title(ax1, "Reconstruction PSNR", "MEASURED")

    bars = ax2.bar(x, ssim, color=TEAL, edgecolor=INK, linewidth=0.6, zorder=3)
    for rect, v in zip(bars, ssim):
        ax2.text(rect.get_x() + rect.get_width() / 2, v + 0.003, f"{v:.3f}",
                 ha="center", va="bottom", fontsize=7.5, fontfamily=MONO)
    ax2.axhline(1.0, color=SLATE, linewidth=1.0, linestyle=(0, (4, 3)))
    ax2.set_xticks(x)
    ax2.set_xticklabels([l.replace(" · ", "\n") for l in labels], fontsize=7.5)
    ax2.set_ylabel("SSIM", fontfamily=SERIF)
    ax2.set_ylim(0.9, 1.0)
    style_title(ax2, "Structural similarity", "MEASURED")

    stamp_caption(fig, "Ground truth = analytic continuous-time scene sampled at the exact fractional timestep "
                       "(interpolate t=0.5, extrapolate t=1.5). Higher is better.")
    return save(fig, "02_reconstruction_quality.png")


def chart_phases():
    # Captured with KAIROS_PROFILE=1 on a 60-frame pass (per-stage means).
    cases = [
        ("720p\nCompetitive", 9.58, 10.46, 4.36),
        ("720p\nQuality", 16.20, 8.96, 4.31),
        ("1080p\nCompetitive", 19.08, 20.52, 7.27),
        ("1080p\nQuality", 28.70, 16.32, 7.44),
        ("720p\nOffline", 15.53, 8.08, 4.22),
    ]
    labels = [c[0] for c in cases]
    est = [c[1] for c in cases]
    syn = [c[2] for c in cases]
    det = [c[3] for c in cases]

    fig, ax = plt.subplots(figsize=(9.6, 5.0))
    x = range(len(cases))
    ax.bar(x, est, color=AMBER, edgecolor=INK, linewidth=0.6, label="P1 motion estimate", zorder=3)
    ax.bar(x, syn, bottom=est, color=TEAL, edgecolor=INK, linewidth=0.6,
           label="P2 temporal synthesize", zorder=3)
    bottoms = [e + s for e, s in zip(est, syn)]
    ax.bar(x, det, bottom=bottoms, color=SLATE, edgecolor=INK, linewidth=0.6,
           label="P3 detail transfer", zorder=3)
    for i, (e, s, d) in enumerate(zip(est, syn, det)):
        ax.text(i, e + s + d + 0.8, f"{e + s + d:.1f} ms", ha="center", va="bottom",
                fontsize=8, fontfamily=MONO, fontweight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("mean per-frame time (ms)", fontfamily=SERIF)
    ax.set_ylim(0, max(e + s + d for e, s, d in zip(est, syn, det)) * 1.16)
    ax.legend(frameon=False, loc="upper left", fontsize=8.5, ncol=3)
    style_title(ax, "Where the CPU reference spends its time",
                "MEASURED · PROFILED 60-FRAME PASS",
                "Block-matching flow and per-pixel warping dominate; detail is now a single luma high-pass.")
    stamp_caption(fig, "Stage timers wrapped around each plane; sums approximate end-to-end latency. "
                       "GPU path replaces P1/P2/P3 with compute shaders (see projection figure).")
    return save(fig, "03_phase_breakdown.png")


def chart_throughput(data):
    runs = data["runs"]
    labels = [case_label(r) for r in runs]
    inp = [r["throughput_input_fps"] for r in runs]
    outp = [r["effective_output_fps"] for r in runs]
    src = data["source_fps"]

    fig, ax = plt.subplots(figsize=(9.6, 4.8))
    x = list(range(len(runs)))
    w = 0.36
    ax.bar([i - w / 2 for i in x], inp, w, color=SLATE, edgecolor=INK, linewidth=0.6,
           label="input throughput", zorder=3)
    ax.bar([i + w / 2 for i in x], outp, w, color=AMBER, edgecolor=INK, linewidth=0.6,
           label="effective output (×2)", zorder=3)
    ax.axhline(src, color=CORAL, linewidth=1.6, linestyle=(0, (5, 3)), zorder=4)
    ax.text(len(runs) - 0.5, src + 1.5, f"source {src:g} fps", ha="right", fontsize=8,
            fontfamily=MONO, color=CORAL, fontweight="bold")
    for i, (a, b) in enumerate(zip(inp, outp)):
        ax.text(i - w / 2, a + 1.2, f"{a:.0f}", ha="center", fontsize=7.5, fontfamily=MONO)
        ax.text(i + w / 2, b + 1.2, f"{b:.0f}", ha="center", fontsize=7.5, fontfamily=MONO)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("frames per second", fontfamily=SERIF)
    ax.set_ylim(0, max(outp) * 1.2)
    ax.legend(frameon=False, loc="upper right", fontsize=8.5, ncol=2)
    style_title(ax, "Throughput of the reference pipeline",
                "MEASURED · CPU REFERENCE",
                "The 2× multiplier is applied after synthesis; input throughput is what the reference sustains.")
    stamp_caption(fig, "Effective output = input throughput × temporal multiplier (2). "
                       "CPU reference is correctness-first; GPU kernels are the performance target.")
    return save(fig, "04_throughput.png")


def chart_projection():
    # DESIGNED performance model — NOT measured on this machine.
    scenarios = [
        ("720p\nCompetitive", [0.60, 0.35, 0.50, 0.15], 4.2),
        ("720p\nQuality", [0.70, 0.40, 0.60, 0.15], 8.3),
        ("1080p\nCompetitive", [1.10, 0.60, 0.80, 0.20], 4.2),
        ("1080p\nQuality", [1.30, 0.70, 1.00, 0.20], 8.3),
    ]
    labels = [s[0] for s in scenarios]
    comps = ["optical flow (HW/SDK)", "temporal warp", "detail (FP16)", "present/queue"]
    colors = [AMBER, TEAL, SLATE, PAPER_HI]

    fig, ax = plt.subplots(figsize=(9.6, 4.8))
    y = list(range(len(scenarios)))[::-1]
    left = [0.0] * len(scenarios)
    for ci, (name, color) in enumerate(zip(comps, colors)):
        vals = [s[1][ci] for s in scenarios]
        ax.barh(y, vals, left=left, color=color, edgecolor=INK, linewidth=0.6,
                label=name, zorder=3)
        left = [l + v for l, v in zip(left, vals)]
    for yi, (lab, parts, budget) in zip(y, scenarios):
        total = sum(parts)
        ax.text(total + 0.05, yi, f"≈{total:.1f} ms", va="center", fontsize=8,
                fontfamily=MONO, fontweight="bold")
        ax.plot([budget], [yi], marker="D", color=CORAL, markersize=6, zorder=6)
        ax.text(budget, yi + 0.28, f"budget {budget:g}", ha="center", fontsize=7,
                fontfamily=MONO, color=CORAL)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.set_xlabel("projected per-frame GPU latency (ms)", fontfamily=SERIF)
    ax.set_xlim(0, 10)
    ax.legend(frameon=False, loc="lower right", fontsize=8, ncol=2)
    style_title(ax, "Projected GPU latency envelope",
                "DESIGNED MODEL · NOT MEASURED",
                "Roofline estimate for RTX 3050 6GB (Vulkan/DX12), assuming hardware optical flow + fused warp/detail.")
    stamp_caption(fig, "Projection uses adapter-probed compute limits and vendor optical-flow SDK throughput; "
                       "it is a design target, not a benchmark result.")
    return save(fig, "05_gpu_projection.png")


def main():
    data = load()
    print(f"KAIROS charts from {RESULTS.name} ({len(data['runs'])} runs)")
    files = [
        chart_latency(data),
        chart_quality(data),
        chart_phases(),
        chart_throughput(data),
        chart_projection(),
    ]
    manifest = {
        "generated_from": str(RESULTS.relative_to(BASE)).replace("\\", "/"),
        "timestamp_utc": data["timestamp_utc"],
        "provenance": {
            "01_latency_budget.png": "MEASURED",
            "02_reconstruction_quality.png": "MEASURED",
            "03_phase_breakdown.png": "MEASURED (profiled 60-frame pass)",
            "04_throughput.png": "MEASURED",
            "05_gpu_projection.png": "DESIGNED MODEL",
        },
        "files": [p.name for p in files],
    }
    with open(OUT / "chart_manifest.json", "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"  chart: chart_manifest.json")


if __name__ == "__main__":
    main()
