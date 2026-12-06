#!/usr/bin/env python
"""Generate KAIROS v3 benchmark figures (v1 CPU vs v2 GPU vs v3 GPU kernel).

Design: instrument-panel editorial. Provenance stamped on every figure.
"""
from __future__ import annotations
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parents[1]
V1 = BASE / "benchmarks" / "results.json"
V2 = BASE / "benchmarks" / "results_v2_gpu.json"
V3 = BASE / "benchmarks" / "results_v3_gpu_quick.json"
LIVE = BASE / "benchmarks" / "live_v3_semantic_stress.json"
OUT = BASE / "docs" / "charts"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#14171A"; PAPER = "#F4EFE6"; PAPER_HI = "#FBF8F1"
AMBER = "#E8A33D"; TEAL = "#3FB6A8"; CORAL = "#E4572E"; SLATE = "#5C6670"; GRID = "#CFC6B8"
VIOLET = "#6B7FD7"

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
    "savefig.dpi": 220, "savefig.bbox": "tight", "figure.dpi": 120,
})

def load(p):
    with open(p, "r", encoding="utf-8") as fh: return json.load(fh)

def case_label(run):
    res = run["resolution"].replace("x", "p\n").replace("1280p\n720", "720p").replace("1920p\n1080", "1080p")
    # simpler
    res = "720p" if run["width"] == 1280 else "1080p"
    return f"{res}\n{run['mode'].title()}"

def style_title(ax, title, stamp, subtitle=None):
    ax.set_title(title, fontsize=14, fontweight="bold", fontfamily=SERIF, loc="left", pad=36)
    ax.text(0.0, 1.14, stamp, transform=ax.transAxes, fontsize=7.8, fontfamily=MONO,
            fontweight="bold", color=CORAL if "DESIGNED" in stamp else SLATE)
    if subtitle:
        ax.text(0.0, 1.07, subtitle, transform=ax.transAxes, fontsize=8.2,
                fontfamily=SERIF, color=SLATE, style="italic")

def stamp_caption(fig, text):
    fig.text(0.5, -0.03, text, ha="center", va="top", fontsize=7.2, fontfamily=MONO, color=SLATE)

def save(fig, name):
    path = OUT / name
    fig.tight_layout(rect=[0, 0.03, 1, 0.95])
    fig.savefig(path)
    plt.close(fig)
    print(f"  chart: {path.name}")
    return path

V1D = load(V1); V2D = load(V2); V3D = load(V3)
try:
    LIVED = load(LIVE)
except Exception:
    LIVED = {}

CASES = ["720p Competitive","720p Quality","1080p Competitive","1080p Quality","720p Offline"]
def key_of(r):
    res = "720p" if r["width"]==1280 else "1080p"
    return f"{res} {r['mode'].title()}"

def map_runs(data, field_path):
    out = {}
    for r in data["runs"]:
        k = key_of(r)
        cur = r
        for p in field_path.split("."):
            cur = cur[p]
        out[k] = cur
    return out

v1_mean = map_runs(V1D, "latency_ms.mean")
v1_p95 = map_runs(V1D, "latency_ms.p95")
v2_k = map_runs(V2D, "gpu_kernel_ms.mean")
v2_e2e = map_runs(V2D, "e2e_latency_ms.mean")
v3_k = map_runs(V3D, "gpu_kernel_ms.mean")
v3_e2e = map_runs(V3D, "e2e_latency_ms.mean")

def chart_latency():
    x = list(range(len(CASES)))
    fig, ax = plt.subplots(figsize=(10.8, 5.6))
    w = 0.24
    ax.bar([i-w for i in x], [v1_mean[c] for c in CASES], w, color=SLATE, edgecolor=INK, linewidth=0.5, label="v1 CPU mean (measured)", zorder=3)
    ax.bar([i for i in x], [v2_k[c] for c in CASES], w, color=TEAL, edgecolor=INK, linewidth=0.5, label="v2 GPU kernel mean (measured)", zorder=3)
    ax.bar([i+w for i in x], [v3_k[c] for c in CASES], w, color=AMBER, edgecolor=INK, linewidth=0.5, label="v3 GPU kernel mean (measured)", zorder=3)
    for arr, off in [([v1_mean[c] for c in CASES], -w), ([v2_k[c] for c in CASES], 0), ([v3_k[c] for c in CASES], w)]:
        for i,v in enumerate(arr):
            ax.text(i+off, v + (1.5 if v>10 else 0.25), f"{v:.2f}", ha="center", va="bottom", fontsize=6.5, fontfamily=MONO)
    budgets = [4.2,8.3,4.2,8.3,33.3]
    for i,b in enumerate(budgets):
        ax.hlines(b, i-0.42, i+0.42, colors=CORAL, linewidth=1.8, zorder=5)
    ax.text(0.99,0.98,"coral rule = mode budget", transform=ax.transAxes, ha="right", va="top", fontsize=7, fontfamily=MONO, color=CORAL)
    ax.set_xticks(x); ax.set_xticklabels([c.replace(" ","\n") for c in CASES], fontsize=8.5)
    ax.set_ylabel("latency (ms, log-friendly scale shown linear)", fontfamily=SERIF)
    ax.set_ylim(0, max(v1_mean.values())*1.22)
    ax.legend(frameon=False, loc="upper left", fontsize=7.8, ncol=2)
    style_title(ax, "Latency across generations (kernel / CPU reference)", "MEASURED ? v1 CPU reference, v2 GPU, v3 GPU (quick bench)",
                "v1 is full CPU pipeline mean; v2/v3 bars show GPU kernel mean. v3 e2e is higher due upload/readback (see report).")
    stamp_caption(fig, "RTX 3050 6GB Laptop GPU (Vulkan). v1: benchmarks/results.json. v2: benchmarks/results_v2_gpu.json. v3: benchmarks/results_v3_gpu_quick.json.")
    return save(fig, "01_latency_budget.png")

def chart_quality():
    v1_psnr = map_runs(V1D, "quality.psnr_db"); v2_psnr = map_runs(V2D, "quality.psnr_db"); v3_psnr = map_runs(V3D, "quality.psnr_db")
    v1_ssim = map_runs(V1D, "quality.ssim"); v2_ssim = map_runs(V2D, "quality.ssim"); v3_ssim = map_runs(V3D, "quality.ssim")
    fig, (ax1, ax2) = plt.subplots(1,2, figsize=(11.2,4.9))
    x=list(range(len(CASES))); w=0.24
    ax1.bar([i-w for i in x],[v1_psnr[c] for c in CASES],w,color=SLATE,edgecolor=INK,linewidth=0.5,label="v1 CPU")
    ax1.bar([i for i in x],[v2_psnr[c] for c in CASES],w,color=TEAL,edgecolor=INK,linewidth=0.5,label="v2 GPU")
    ax1.bar([i+w for i in x],[v3_psnr[c] for c in CASES],w,color=AMBER,edgecolor=INK,linewidth=0.5,label="v3 GPU")
    ax1.set_xticks(x); ax1.set_xticklabels([c.replace(" ","\n") for c in CASES], fontsize=7)
    ax1.set_ylabel("PSNR (dB)"); ax1.set_ylim(20,38)
    ax1.legend(frameon=False, fontsize=7, ncol=3, loc="upper left")
    style_title(ax1,"Reconstruction PSNR","MEASURED ? 3 generations")
    ax2.bar([i-w for i in x],[v1_ssim[c] for c in CASES],w,color=SLATE,edgecolor=INK,linewidth=0.5,label="v1 CPU")
    ax2.bar([i for i in x],[v2_ssim[c] for c in CASES],w,color=TEAL,edgecolor=INK,linewidth=0.5,label="v2 GPU")
    ax2.bar([i+w for i in x],[v3_ssim[c] for c in CASES],w,color=AMBER,edgecolor=INK,linewidth=0.5,label="v3 GPU")
    ax2.set_xticks(x); ax2.set_xticklabels([c.replace(" ","\n") for c in CASES], fontsize=7)
    ax2.set_ylabel("SSIM"); ax2.set_ylim(0.95,1.0)
    ax2.legend(frameon=False, fontsize=7, ncol=3, loc="lower left")
    style_title(ax2,"Structural similarity (SSIM)","MEASURED ? 3 generations")
    stamp_caption(fig, "Ground truth: analytic continuous-time scene at exact fractional t (interpolate 0.5 / extrapolate 1.5). Higher is better.")
    return save(fig, "02_reconstruction_quality.png")

def chart_v3_breakdown():
    # v3 kernel breakdown from results_v3_gpu_quick
    labels=[]; fwd=[]; bwd=[]; warp=[]
    for r in V3D["runs"]:
        labels.append(case_label(r).replace("\n"," "))
        fwd.append(r.get("flow_fwd_ms",0)); bwd.append(r.get("flow_bwd_ms",0)); warp.append(r.get("warp_ms",0))
    fig, ax = plt.subplots(figsize=(10.2,5.0))
    x=list(range(len(labels)))
    ax.bar(x,fwd,color=AMBER,edgecolor=INK,linewidth=0.5,label="flow forward (GPU)",zorder=3)
    ax.bar(x,bwd,bottom=fwd,color=TEAL,edgecolor=INK,linewidth=0.5,label="flow backward (GPU)",zorder=3)
    bottom=[a+b for a,b in zip(fwd,bwd)]
    ax.bar(x,warp,bottom=bottom,color=SLATE,edgecolor=INK,linewidth=0.5,label="fused warp/detail (GPU)",zorder=3)
    for i,(a,b,c) in enumerate(zip(fwd,bwd,warp)):
        ax.text(i,a+b+c+0.12,f"{a+b+c:.2f} ms",ha="center",fontsize=7.5,fontfamily=MONO,fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels([l.replace(" ","\n") for l in labels], fontsize=8)
    ax.set_ylabel("GPU kernel time (ms)"); ax.set_ylim(0, max(a+b+c for a,b,c in zip(fwd,bwd,warp))*1.25)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper left")
    style_title(ax,"v3 GPU kernel stage breakdown","MEASURED ? v3 GPU (wgpu/Vulkan timestamps)",
                "Forward/backward SAD flow + fused warp/detail. Does not include host upload/readback.")
    stamp_caption(fig,"Source: benchmarks/results_v3_gpu_quick.json (RTX 3050 6GB Laptop GPU, Vulkan).")
    return save(fig, "03_phase_breakdown.png")

def chart_throughput():
    v1_out = map_runs(V1D, "effective_output_fps")
    v2_e2e = {k:(1000.0/map_runs(V2D,"e2e_latency_ms.mean")[k])*2 for k in CASES}
    v3_e2e = {k:(1000.0/map_runs(V3D,"e2e_latency_ms.mean")[k])*2 for k in CASES}
    v2_kfps = {k:(1000.0/map_runs(V2D,"gpu_kernel_ms.mean")[k])*2 for k in CASES}
    v3_kfps = {k:(1000.0/map_runs(V3D,"gpu_kernel_ms.mean")[k])*2 for k in CASES}
    fig, ax = plt.subplots(figsize=(10.8,5.0))
    x=list(range(len(CASES))); w=0.18
    ax.bar([i-2*w for i in x],[v1_out[c] for c in CASES],w,color=SLATE,edgecolor=INK,linewidth=0.5,label="v1 CPU effective out",zorder=3)
    ax.bar([i-w for i in x],[v2_kfps[c] for c in CASES],w,color=TEAL,edgecolor=INK,linewidth=0.5,label="v2 GPU kernel-only x2 potential",zorder=3,alpha=0.55)
    ax.bar([i for i in x],[v3_kfps[c] for c in CASES],w,color=AMBER,edgecolor=INK,linewidth=0.5,label="v3 GPU kernel-only x2 potential",zorder=3,alpha=0.55)
    ax.bar([i+w for i in x],[v3_e2e[c] for c in CASES],w,color="#C97A2B",edgecolor=INK,linewidth=0.5,label="v3 E2E x2 (incl. transfer)",zorder=3)
    ax.axhline(60, color=CORAL, linewidth=1.4, linestyle=(0,(5,3)))
    ax.text(len(CASES)-0.4,62,"60 fps source",ha="right",fontsize=7,fontfamily=MONO,color=CORAL)
    ax.set_xticks(x); ax.set_xticklabels([c.replace(" ","\n") for c in CASES], fontsize=8)
    ax.set_ylabel("frames per second (effective x2)"); ax.set_yscale('log')
    ax.legend(frameon=False, fontsize=6.8, ncol=2, loc="upper right")
    style_title(ax,"Throughput / FPS potential (log scale)","MEASURED ? computed from measured latencies",
                "Kernel-only shows compute headroom; E2E includes upload/readback. Log scale used due wide range.")
    stamp_caption(fig,"v1 uses measured CPU pipeline; v2/v3 derived as 2000/latency_ms. E2E includes host transfer overhead.")
    return save(fig, "04_throughput.png")

def chart_governor():
    # semantic stress telemetry visualization
    fig, (ax1, ax2) = plt.subplots(1,2, figsize=(11.0,4.8))
    # left: mode/timeline concept from recorded result
    snap = LIVED.get("snapshot", {})
    labels = ["Native","Interpolated","Extrapolated","Duplicated"]
    vals = [snap.get("origin_native",0), snap.get("origin_interpolated",0), snap.get("origin_extrapolated",0), snap.get("origin_duplicated",0)]
    colors=[SLATE, TEAL, AMBER, CORAL]
    ax1.bar(labels, vals, color=colors, edgecolor=INK, linewidth=0.5, zorder=3)
    for i,v in enumerate(vals): ax1.text(i, v+5, str(v), ha="center", fontsize=8, fontfamily=MONO)
    ax1.set_ylabel("frame count"); ax1.set_xticklabels(labels, rotation=15, ha="right", fontsize=8)
    style_title(ax1,"Semantic stress frame-origin mix","MEASURED ? live_v3_semantic_stress.json",
                f"auto mode, {snap.get('frames','?')} frames, mode_switches={LIVED.get('mode_switches','?')}, final={LIVED.get('active_mode_final','?')}")
    # right: governor/latency summary
    metrics = ["EMA ms","p95 ms","Bypass %","Switches","t final"]
    mvals = [snap.get("ema_ms",0), snap.get("p95_ms",0), LIVED.get("governor_bypass_rate",0)*100, LIVED.get("mode_switches",0), LIVED.get("t_final",0)]
    bars=ax2.bar(metrics, mvals, color=[TEAL,AMBER,CORAL,SLATE,VIOLET], edgecolor=INK, linewidth=0.5, zorder=3)
    for i,v in enumerate(mvals):
        fmt = f"{v:.2f}" if isinstance(v,float) else str(v)
        if metrics[i]=="Bypass %": fmt=f"{v:.1f}%"
        if metrics[i]=="t final": fmt=f"{v:.2f}"
        ax2.text(i, v + max(mvals)*0.03 + 0.01, fmt, ha="center", fontsize=8, fontfamily=MONO)
    ax2.set_ylabel("value")
    style_title(ax2,"Governor / dwell telemetry","MEASURED ? semantic stress (synthetic)",
                "Dwell: 500ms->Competitive, 2000ms->Quality, ramp 1.2->1.5/100ms.")
    stamp_caption(fig,"Source: benchmarks/live_v3_semantic_stress.json (auto, synthetic, semantic_stress). Bypass is honest governor safety behavior.")
    return save(fig, "05_gpu_projection.png")

def main():
    print("KAIROS v3 chart generation")
    files = [chart_latency(), chart_quality(), chart_v3_breakdown(), chart_throughput(), chart_governor()]
    manifest = {
        "version": "v3.0.0",
        "author": "Shaker Ahmed Tawfiq Al-Aroury (???? ???? ????? ????????)",
        "sources": ["benchmarks/results.json","benchmarks/results_v2_gpu.json","benchmarks/results_v3_gpu_quick.json","benchmarks/live_v3_semantic_stress.json"],
        "files": [p.name for p in files],
        "provenance": "MEASURED where chart labels indicate; no synthetic performance numbers."
    }
    (OUT/"chart_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("  chart: chart_manifest.json")

if __name__ == "__main__":
    main()
