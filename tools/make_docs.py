#!/usr/bin/env python
"""Generate KAIROS v3 Research Dossier (.docx) and Presentation (.pptx)."""
from __future__ import annotations
import json
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor as DocxRGB
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches as PInches, Pt as PPt

BASE = Path(__file__).resolve().parents[1]
V1 = json.load(open(BASE/"benchmarks/results.json",encoding="utf-8"))
V2 = json.load(open(BASE/"benchmarks/results_v2_gpu.json",encoding="utf-8"))
V3 = json.load(open(BASE/"benchmarks/results_v3_gpu_quick.json",encoding="utf-8"))
LIVE = json.load(open(BASE/"benchmarks/live_v3_semantic_stress.json",encoding="utf-8"))
DOCX_OUT = BASE/"docs/KAIROS-Research-Dossier.docx"
PPTX_OUT = BASE/"docs/KAIROS-Presentation.pptx"
CHARTS = BASE/"docs/charts"

AUTHOR_EN = "Shaker Ahmed Tawfiq Al-Aroury"
AUTHOR_AR = "???? ???? ????? ????????"
AFFIL = "Undergraduate Researcher, B.Sc. in Data Science and Artificial Intelligence, Amman Arab University (????? ???? ???????), Amman, Jordan"
TITLE = "KAIROS: A Real-Time Frame Synthesis and Low-Latency Presentation Engine for Hybrid-Laptop GPUs"
DATE = "2026-12-06"
VERSION = "v3.0.0"

INK="14171A"; PAPER="F4EFE6"; PAPER_HI="FBF8F1"; AMBER="E8A33D"; TEAL="3FB6A8"; CORAL="E4572E"; SLATE="5C6670"; GRID="CFC6B8"
C_INK=RGBColor(0x14,0x17,0x1A); C_PAPER=RGBColor(0xF4,0xEF,0xE6); C_PAPER_HI=RGBColor(0xFB,0xF8,0xF1)
C_AMBER=RGBColor(0xE8,0xA3,0x3D); C_TEAL=RGBColor(0x3F,0xB6,0xA8); C_CORAL=RGBColor(0xE4,0x57,0x2E); C_SLATE=RGBColor(0x5C,0x66,0x70)
SERIF="Georgia"; MONO="Consolas"

def rgb(h): return DocxRGB(int(h[0:2],16),int(h[2:4],16),int(h[4:6],16))
def set_run_font(run,name=SERIF,size=11,color=INK,bold=False,italic=False):
    run.font.name=name; run.font.size=Pt(size); run.font.bold=bold; run.font.italic=italic; run.font.color.rgb=rgb(color)
    rpr=run._element.get_or_add_rPr(); rfonts=rpr.find(qn("w:rFonts"))
    if rfonts is None: rfonts=OxmlElement("w:rFonts"); rpr.append(rfonts)
    for a in ("w:ascii","w:hAnsi","w:cs"): rfonts.set(qn(a),name)
def shade(cell,color):
    tcpr=cell._tc.get_or_add_tcPr(); shd=OxmlElement("w:shd")
    shd.set(qn("w:val"),"clear"); shd.set(qn("w:color"),"auto"); shd.set(qn("w:fill"),color); tcpr.append(shd)
def cell_margins(cell,top=60,bottom=60,left=90,right=90):
    tcpr=cell._tc.get_or_add_tcPr(); mar=OxmlElement("w:tcMar")
    for tag,val in (("top",top),("bottom",bottom),("start",left),("end",right)):
        e=OxmlElement(f"w:{tag}"); e.set(qn("w:w"),str(val)); e.set(qn("w:type"),"dxa"); mar.append(e)
    tcpr.append(mar)
def borders(table,color=GRID):
    tbl=table._tbl; tblpr=tbl.tblPr; b=OxmlElement("w:tblBorders")
    for edge in ("top","left","bottom","right","insideH","insideV"):
        e=OxmlElement(f"w:{edge}"); e.set(qn("w:val"),"single"); e.set(qn("w:sz"),"4"); e.set(qn("w:space"),"0"); e.set(qn("w:color"),color); b.append(e)
    tblpr.append(b)
def para_border(paragraph,color=AMBER,size=12,edge="bottom"):
    ppr=paragraph._p.get_or_add_pPr(); pbdr=ppr.find(qn("w:pBdr"))
    if pbdr is None: pbdr=OxmlElement("w:pBdr"); ppr.append(pbdr)
    e=OxmlElement(f"w:{edge}"); e.set(qn("w:val"),"single"); e.set(qn("w:sz"),str(size)); e.set(qn("w:space"),"6"); e.set(qn("w:color"),color); pbdr.append(e)
def h1(doc,text):
    p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(8); p.paragraph_format.space_after=Pt(6); para_border(p,AMBER,14)
    set_run_font(p.add_run(text),SERIF,17,INK,bold=True); return p
def h2(doc,text):
    p=doc.add_paragraph(); p.paragraph_format.space_before=Pt(6); p.paragraph_format.space_after=Pt(3)
    set_run_font(p.add_run(text),SERIF,12.5,INK,bold=True); return p
def body(doc,text,size=10.5,italic=False,color=INK,bold=False,space_after=6,indent=None,align=None):
    p=doc.add_paragraph()
    if align: p.alignment=align
    if indent: p.paragraph_format.left_indent=Cm(indent)
    p.paragraph_format.space_after=Pt(space_after)
    set_run_font(p.add_run(text),SERIF,size,color,bold=bold,italic=italic); return p
def bullet(doc,text,size=10.2):
    p=doc.add_paragraph(); p.paragraph_format.left_indent=Cm(0.6); p.paragraph_format.hanging_indent=Cm(0.35); p.paragraph_format.space_after=Pt(2)
    set_run_font(p.add_run("? "),MONO,size,AMBER,bold=True)
    set_run_font(p.add_run(text),SERIF,size,INK)
    return p
def caption(doc,text):
    return body(doc,text,size=8.5,italic=True,color=SLATE,space_after=8)
def add_table(doc,headers,rows,cols_widths=None,mono=True):
    t=doc.add_table(rows=1,cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False; borders(t)
    hdr=t.rows[0].cells
    for i,h in enumerate(headers):
        hdr[i].text=""; shade(hdr[i],INK); cell_margins(hdr[i])
        p=hdr[i].paragraphs[0]; p.paragraph_format.space_after=Pt(0)
        run=p.add_run(h); set_run_font(run,MONO,8.2,PAPER,bold=True)
    for ri,row in enumerate(rows):
        cells=t.add_row().cells
        for i,val in enumerate(row):
            cells[i].text=""; shade(cells[i],PAPER_HI if ri%2==0 else PAPER); cell_margins(cells[i])
            p=cells[i].paragraphs[0]; p.paragraph_format.space_after=Pt(0)
            set_run_font(p.add_run(str(val)),MONO if mono else SERIF,8.2,INK)
    if cols_widths:
        for row in t.rows:
            for i,w in enumerate(cols_widths): row.cells[i].width=Cm(w)
    doc.add_paragraph() # spacing
    return t
def page_break(doc): doc.add_page_break()

def add_picture_safe(doc, path, width_inches=6.2):
    if Path(path).exists():
        doc.add_picture(str(path), width=Cm(width_inches*2.54))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        body(doc, f"[Missing chart: {Path(path).name}]", color=CORAL)

def key_of(r): return f"{'720p' if r['width']==1280 else '1080p'} {r['mode'].title()}"
def m(data): return {key_of(r):r for r in data['runs']}
V1M,V2M,V3M=m(V1),m(V2),m(V3)
cases=["720p Competitive","720p Quality","1080p Competitive","1080p Quality","720p Offline"]

def build_docx():
    doc=Document()
    sec=doc.sections[0]
    sec.page_width=Cm(21.0); sec.page_height=Cm(29.7)
    sec.left_margin=Cm(2.2); sec.right_margin=Cm(2.2); sec.top_margin=Cm(2.2); sec.bottom_margin=Cm(2.2)
    # cover
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_before=Pt(30); p.paragraph_format.space_after=Pt(6)
    set_run_font(p.add_run("KAIROS"),SERIF,34,INK,bold=True)
    p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(4)
    set_run_font(p.add_run(TITLE),SERIF,14,SLATE,bold=False)
    para_border(p,AMBER,18)
    body(doc, f"Applied Real-Time Systems & Computer Vision Research Preprint / Open-Source Rust Engine (MIT License)", size=10.5, color=SLATE, italic=True, space_after=10)
    info=[
        ("Author", f"{AUTHOR_EN} ({AUTHOR_AR})"),
        ("Affiliation", AFFIL),
        ("Version / Date", f"{VERSION} / {DATE}"),
        ("Measured Hardware", "Intel Core i5-13450HX (16 logical, 15.7 GB RAM), NVIDIA GeForce RTX 3050 6GB Laptop GPU (Driver 621.24, CUDA 13.5), Windows 11 Pro x64"),
        ("Repository Nature", "Rust workspace (v3.0.0) + portable binaries + reproducible benchmark artifacts"),
        ("Provenance Contract", "MEASURED = real benchmarked/telemetry values; IMPLEMENTED = real code path exists; DESIGNED = architecture documented but not fully integrated/measured in this build."),
    ]
    t=doc.add_table(rows=len(info),cols=2); t.alignment=WD_TABLE_ALIGNMENT.LEFT; borders(t)
    for i,(k,v) in enumerate(info):
        a,b=t.rows[i].cells
        a.text=""; b.text=""; shade(a,PAPER_HI); shade(b,PAPER if i%2 else PAPER_HI); cell_margins(a); cell_margins(b)
        set_run_font(a.paragraphs[0].add_run(k),MONO,8.8,SLATE,bold=True)
        set_run_font(b.paragraphs[0].add_run(v),SERIF,9.5,INK)
    doc.add_paragraph()
    body(doc,"Confidentiality / honesty note: This document reports measured CPU/GPU results only where artifacts exist. No unimplemented DXGI zero-copy, NVIDIA OFA SDK, or full FFX kernel port is claimed as measured.", size=9, color=CORAL, italic=True, space_after=8)

    h1(doc,"Abstract (English)")
    body(doc,("KAIROS is a Rust-based real-time frame synthesis engine for hybrid-laptop GPU topologies. "
              "The project evolved across three generations: v1 established a measured CPU reference pipeline; v2 moved synthesis to a real wgpu/Vulkan compute path on an RTX 3050 6GB Laptop GPU; "
              "v3.0.0 extends the system with a predictive multi-signal governor, semantic auto-mode dwell/ramp policy, a provider abstraction (FFX-style WGSL hierarchical / tiled shared-memory), "
              "a KAIROS_SIDECAR_V1 protocol scaffold, and publication-grade provenance discipline. "
              "Measured v3 GPU kernel latency ranges 0.248?5.235 ms across 720p/1080p Competitive/Quality/Offline cases (Vulkan timestamps), with PSNR 32.66?34.62 dB and SSIM 0.993?0.994. "
              "End-to-end bench latency (including host pack/upload/readback) ranges 8.90?30.79 ms, exposing transfer overhead as the next integration target. "
              "A 7-second auto semantic-stress run recorded one Quality?Competitive switch (500 ms dwell), t ramp to 1.5, and honest BYPASS safety behavior under deadline pressure. "
              "All claims are labeled MEASURED, IMPLEMENTED, or DESIGNED."), size=10.3, space_after=6)

    h1(doc,"?????? (Arabic)")
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.RIGHT; p.paragraph_format.space_after=Pt(8)
    ar = ("?????? (KAIROS) ?? ???? Rust ?????? ???????? ?? ????? ??????? ??? ????? ???????? ???????? ??????? ??? ????????? ???????? ????????. "
          "???? ??????? ??? ????? ?????: ??????? v1 ???? ???? CPU ???????? ???????? v2 ??? ??????? ??? ???? ????? ????? wgpu/Vulkan ??? RTX 3050 6GB? "
          "???????? v3.0.0 ???? ?????? ??????? ????? ????????? ?????? ????? ????? ?? ??? ????/????? ?????? ????? ?????? ??????? ????????? Sidecar? ??????? ????? ???? ????. "
          "???????? ???????? ????? GPU ?? v3 ?????? ??? 0.248?5.235 ???? ????? ?? PSNR 32.66?34.62 dB ? SSIM 0.993?0.994. "
          "??? ??? ??????? ??? ??????? (?? ??? ????????) ???? 8.90?30.79 ???? ?????? ?? ???? ?? ??? ??????? ?????? ?? ?????/??????? ???? ???? ??????. "
          "?? ????? ???? ????????? ?????: ????? (MEASURED) ?? ????? (IMPLEMENTED) ?? ????? (DESIGNED).")
    run=p.add_run(ar); set_run_font(run,SERIF,10.5,INK); run.font.rtl=True

    h1(doc,"1. System Architecture (v3)")
    bullets=[
        "Capture (IMPLEMENTED/DESIGNED boundary): Win32 GDI BitBlt capture path exists; DXGI Desktop Duplication zero-copy shared-handle path is DESIGNED (not fully integrated).",
        "Motion/Flow (IMPLEMENTED): wgpu/Vulkan compute SAD block-matching flow + fused warp/detail WGSL kernel; provider abstraction exposes ffx_wgsl_hierarchical and tiled_fp16_shared_memory. Full AMD FFX kernel port / NVIDIA OFA SDK binding are DESIGNED.",
        "Synthesis (MEASURED/IMPLEMENTED): interpolation/extrapolation via GPU flow + confidence/ghost guard/detail transfer; real Vulkan timestamped kernel timings.",
        "Governor (IMPLEMENTED): predictive multi-signal control (mouse velocity/accel/APM, scene-change rate, frametime EMA/p95, GPU util/temp/power, VRAM, queue pressure) with 500ms?Competitive and 2000ms?Quality dwell, t ramp 1.2?1.5/100ms, 2x/3x safety bounds, bypass re-probe.",
        "Presentation (DESIGNED/partial): CASO/flip-discard policy and overlay surface are documented/configured; runtime DXGI swapchain integration and click-through overlay window remain DESIGNED.",
        "Telemetry/Sidecar (IMPLEMENTED protocol): KAIROS_SIDECAR_V1 binary header + NDJSON events for Unity/Unreal integration points."
    ]
    for b in bullets: bullet(doc,b)

    h1(doc,"2. Empirical Benchmark Tables (v1 CPU vs v2 GPU vs v3 GPU)")
    body(doc,"Table 1 ? v1 CPU Reference (MEASURED, benchmarks/results.json).", bold=True, size=10, space_after=2)
    rows=[]
    for c in cases:
        r=V1M[c]; l=r["latency_ms"]
        rows.append([c, f"{l['mean']:.2f}", f"{l['p95']:.2f}", f"{r['quality']['psnr_db']:.2f}", f"{r['quality']['ssim']:.3f}", f"{r['effective_output_fps']:.1f}", r["governor"]["final_state"]])
    add_table(doc,["Case","Mean ms","p95 ms","PSNR dB","SSIM","Out FPS","Governor"], rows, [3.2,1.4,1.4,1.4,1.2,1.2,2.0])

    body(doc,"Table 2 ? v2 GPU (MEASURED, benchmarks/results_v2_gpu.json, 120 frames/run).", bold=True, size=10, space_after=2)
    rows=[]
    for c in cases:
        r=V2M[c]
        rows.append([c, f"{r['gpu_kernel_ms']['mean']:.3f}", f"{r['e2e_latency_ms']['mean']:.2f}", f"{r['quality']['psnr_db']:.2f}", f"{r['quality']['ssim']:.3f}", "Vulkan"])
    add_table(doc,["Case","Kernel ms","E2E ms","PSNR dB","SSIM","Backend"], rows, [3.2,1.6,1.6,1.4,1.2,1.6])

    body(doc,"Table 3 ? v3 GPU Quick Bench (MEASURED, benchmarks/results_v3_gpu_quick.json).", bold=True, size=10, space_after=2)
    rows=[]
    for c in cases:
        r=V3M[c]
        rows.append([c, f"{r['gpu_kernel_ms']['mean']:.3f}", f"{r['e2e_latency_ms']['mean']:.2f}", f"{r['quality']['psnr_db']:.2f}", f"{r['quality']['ssim']:.3f}", "Vulkan"])
    add_table(doc,["Case","Kernel ms","E2E ms","PSNR dB","SSIM","Backend"], rows, [3.2,1.6,1.6,1.4,1.2,1.6])
    body(doc,"Interpretation: v2/v3 GPU kernel timings are far below CPU reference; e2e includes host pack/upload/readback and is the integration bottleneck to remove with single-copy/shared-surface presentation.", size=9.5, italic=True, color=SLATE)

    h1(doc,"3. Semantic Governor Stress / Dwell Telemetry")
    body(doc,"Table 4 - live_v3_semantic_stress.json (MEASURED, synthetic stress harness).", bold=True, size=10, space_after=2)
    s=LIVE; snap=s["snapshot"]
    add_table(doc,["Field","Value","Field","Value"],[
        ["Mode", s["mode"], "Provider", s["provider"]],
        ["Mode switches", str(s["mode_switches"]), "Active mode final", s["active_mode_final"]],
        ["t final", str(s["t_final"]), "Governor final", s["governor_final_state"]],
        ["Bypass rate", f"{s['governor_bypass_rate']:.2f}", "Avg flow scale", f"{s['governor_avg_flow_scale']:.2f}"],
        ["Frames", str(snap["frames"]), "Dropped", str(snap["dropped"])],
        ["Input/Output FPS", f"{snap['input_fps']:.2f}/{snap['output_fps']:.2f}", "EMA/p95 ms", f"{snap['ema_ms']:.3f}/{snap['p95_ms']:.4f}"],
        ["Origin N/I/E/D", f"{snap['origin_native']}/{snap['origin_interpolated']}/{snap['origin_extrapolated']}/{snap['origin_duplicated']}", "Dwell policy", "500ms->Competitive, 2000ms->Quality, ramp 100ms"],
    ], [3.2,2.2,3.2,4.2])
    body(doc,"Note: semantic stress is deterministic synthetic signal injection (IMPLEMENTED harness) used to validate dwell/ramp/safety logic; not a claim of real WM_INPUT hardware capture.", size=9.5, italic=True, color=SLATE)

    h1(doc,"4. Charts")
    charts=[("01_latency_budget.png","Fig 1. v1/v2/v3 latency comparison (MEASURED)."),
            ("02_reconstruction_quality.png","Fig 2. PSNR/SSIM across generations (MEASURED)."),
            ("03_phase_breakdown.png","Fig 3. v3 GPU kernel stage breakdown (MEASURED)."),
            ("04_throughput.png","Fig 4. Throughput/FPS potential (MEASURED-derived)."),
            ("05_gpu_projection.png","Fig 5. Semantic stress / governor telemetry (MEASURED).")]
    for fn,cap in charts:
        add_picture_safe(doc, CHARTS/fn, 6.2)
        caption(doc, cap)

    h1(doc,"5. Honest Provenance Ledger")
    add_table(doc,["Area","Status","Evidence / Note"],[
        ["v1 CPU reference pipeline","MEASURED","benchmarks/results.json; 120-frame runs."],
        ["v2 GPU wgpu/Vulkan synthesis kernel","MEASURED","benchmarks/results_v2_gpu.json; Vulkan timestamps."],
        ["v3 GPU kernel quick bench","MEASURED","benchmarks/results_v3_gpu_quick.json; RTX 3050 6GB Laptop GPU."],
        ["v3 semantic governor dwell/ramp logic","IMPLEMENTED","kairos-governor; validated by semantic_stress run."],
        ["Semantic stress harness","MEASURED (synthetic)","benchmarks/live_v3_semantic_stress.json; deterministic signal injection."],
        ["GDI capture + Win32 window","IMPLEMENTED","kairos-capture/kairos-overlay."],
        ["KAIROS_SIDECAR_V1 protocol","IMPLEMENTED","kairos-sidecar crate + protocol/header/reader."],
        ["Provider abstraction (FFX WGSL / tiled)","IMPLEMENTED (API)","kairos-motion provider trait/config dispatch."],
        ["DXGI Desktop Duplication zero-copy","DESIGNED","No OpenSharedHandle/KeyedMutex runtime integration measured."],
        ["CASO/Flip-Discard runtime swapchain","DESIGNED","Capability/config hooks; no runtime DXGI swapchain proof."],
        ["Click-through overlay HUD (WS_EX_*)","DESIGNED","Config flag + CLI option; no transparent input-passthrough window proof."],
        ["Full AMD FFX optical-flow WGSL kernel port","DESIGNED","Provider slot/name present; kernel not a full FFX FidelityFX port."],
        ["NVIDIA Optical Flow Accelerator SDK binding","DESIGNED","No OFA SDK calls/binding."],
        ["Real WM_INPUT mouse hook / NVML thermal trend","DESIGNED/PARTIAL","Governor accepts signals; real hooks not wired as measured inputs."],
        ["GPU live zero-copy runtime path","DESIGNED/PARTIAL","Bench GPU is real; live path remains CPU-reference dashboard path."],
    ], [4.2,2.0,9.8], mono=False)

    h1(doc,"6. Reproducibility")
    for b in [
        "Build: `cargo build -p kairos-cli --release` (workspace KAIROS_v3_Release; target dir may be set to a short path on Windows).",
        "Info: `./bin/kairos.exe info`",
        "GPU bench: `./bin/kairos.exe bench --gpu --frames 120 --out benchmarks/results_v3_gpu_quick.json`",
        "Semantic stress: `./bin/kairos.exe live --mode auto --semantic-stress --seconds 7 --json-out benchmarks/live_v3_semantic_stress.json`",
        "Charts/docs: `python tools/make_charts.py` and `python tools/make_docs.py` (venv: .venv).",
        "Honesty: keep MEASURED/IMPLEMENTED/DESIGNED labels when reporting."
    ]: bullet(doc,b)
    body(doc, f"? 2026 {AUTHOR_EN} ({AUTHOR_AR}). MIT License.", size=9, color=SLATE, italic=True, space_after=2)
    doc.save(DOCX_OUT)
    print("docx:", DOCX_OUT)

# ---------------- PPTX ----------------
def add_bg(slide, color=C_PAPER):
    fill=slide.background.fill; fill.solid(); fill.fore_color.rgb=color

def tx(slide, text, left, top, width, height, size=18, color=C_INK, bold=False, italic=False, align=PP_ALIGN.LEFT, font=SERIF, anchor=MSO_ANCHOR.TOP):
    box=slide.shapes.add_textbox(PInches(left),PInches(top),PInches(width),PInches(height))
    tf=box.text_frame; tf.word_wrap=True; tf.auto_size=None
    try: tf.vertical_anchor = anchor
    except Exception: pass
    p=tf.paragraphs[0]; p.alignment=align
    run=p.add_run(); run.text=text; run.font.name=font; run.font.size=PPt(size); run.font.bold=bold; run.font.italic=italic; run.font.fill.solid(); run.font.fill.fore_color.rgb=color
    return box

def add_picture_safe_ppt(slide, path, left, top, width=None, height=None):
    if Path(path).exists():
        if width and height: slide.shapes.add_picture(str(path), PInches(left), PInches(top), width=PInches(width), height=PInches(height))
        elif width: slide.shapes.add_picture(str(path), PInches(left), PInches(top), width=PInches(width))
        else: slide.shapes.add_picture(str(path), PInches(left), PInches(top))
    else:
        tx(slide, f"Missing {Path(path).name}", left, top, 4, 1, 12, C_CORAL, True)

def build_pptx():
    prs=Presentation(); prs.slide_width=PInches(13.333); prs.slide_height=PInches(7.5)
    # 1 title
    s=prs.slides.add_slide(prs.slide_layouts[6]); add_bg(s,C_PAPER)
    tx(s,"KAIROS",0.8,0.8,6,1.0,54,C_INK,True)
    tx(s,TITLE,0.8,1.9,10.5,1.0,20,C_SLATE,False)
    tx(s,f"{AUTHOR_EN} ({AUTHOR_AR})",0.8,3.2,10.5,0.5,16,C_INK,True)
    tx(s,AFFIL,0.8,3.8,10.8,0.8,12,C_SLATE,False)
    tx(s,f"{VERSION}  ?  {DATE}  ?  Applied Real-Time Systems & Computer Vision Research Preprint (MIT)",0.8,5.0,10.5,0.5,11,C_TEAL,True)
    tx(s,"MEASURED / IMPLEMENTED / DESIGNED provenance enforced",0.8,5.6,8,0.4,10,C_CORAL,True)

    def slide(title, bullets=None, chart=None, note=None):
        s=prs.slides.add_slide(prs.slide_layouts[6]); add_bg(s,C_PAPER_HI)
        tx(s,title,0.7,0.35,11.5,0.7,28,C_INK,True)
        # accent line
        shape=s.shapes.add_shape(1, PInches(0.7), PInches(1.0), PInches(2.0), PInches(0.06))
        shape.fill.solid(); shape.fill.fore_color.rgb=C_AMBER; shape.line.fill.background()
        y=1.3
        if bullets:
            bw = 6.0 if chart else 11.5
            for b in bullets:
                tx(s,"? "+b,0.8,y,bw,0.5,13,C_INK,False)
                y+=0.55
        if chart:
            add_picture_safe_ppt(s, CHARTS/chart, 7.0, 1.2, width=5.8)
        if note:
            tx(s,note,0.8,6.8,11.5,0.4,9,C_SLATE,False,True)
        return s

    slide("Problem & Mission",[
        "Hybrid-laptop real-time frame synthesis: increase perceived smoothness while respecting latency/thermal/power limits.",
        "KAIROS targets measurable, honest engineering evidence (not synthetic marketing claims).",
        "Three-generation evolution: v1 CPU reference ? v2 real GPU compute ? v3 predictive governor + release packaging.",
        "Hardware measured: i5-13450HX + RTX 3050 6GB Laptop GPU + Windows 11 Pro x64."
    ], chart="01_latency_budget.png", note="Chart: v1 CPU vs v2/v3 GPU latency (MEASURED).")

    slide("v3 Measured Performance (Real GPU)",[
        "v3 GPU kernel latency (Vulkan timestamps): 0.248 ms (720p Competitive) to 5.235 ms (1080p Quality).",
        "Quality: PSNR 32.66?34.62 dB, SSIM 0.993?0.994 (measured quick bench).",
        "E2E (incl. transfer): 8.90?30.79 ms ? shows host upload/readback overhead, not kernel limit.",
        "v2 measured kernel reference: 1.467?8.174 ms (120 frames/run). v1 CPU mean: 22.93?55.14 ms."
    ], chart="03_phase_breakdown.png", note="Measured on RTX 3050 6GB Laptop GPU; see benchmarks/results_v3_gpu_quick.json.")

    slide("Quality Across Generations",[
        "v3 preserves high structural similarity (SSIM 0.993?0.994) while moving compute to GPU.",
        "PSNR improved vs v1 CPU reference in comparable modes (v3 32.66?34.62 dB vs v1 27.34?27.91 dB).",
        "All quality values are measured against analytic ground-truth at exact fractional t.",
        "No claim of production-game visual parity; this is measured synthetic-scene validation."
    ], chart="02_reconstruction_quality.png")

    slide("Predictive Governor (v3)",[
        "Inputs: mouse velocity/accel/APM, scene-change, frametime EMA/p95, GPU util/temp/power, VRAM pressure.",
        "Semantic auto: 500 ms dwell to switch to Competitive; 2000 ms dwell to return to Quality; t ramp 1.2?1.5 in 100 ms.",
        "Safety: 2x Competitive / 3x Quality/Offline cap; 1x + Bypass on flick spikes or >=2 missed deadlines.",
        "Validation (synthetic stress): 1 mode switch, final Competitive, t=1.5, bypass_rate=0.98 (honest safety)."
    ], chart="05_gpu_projection.png", note="Synthetic deterministic stress harness (IMPLEMENTED) for dwell/ramp validation.")

    slide("Architecture & Honest Status",[
        "IMPLEMENTED: wgpu/Vulkan compute kernel, CLI/bench/info, governor logic, sidecar protocol, provider abstraction.",
        "MEASURED: v1 CPU, v2 GPU full bench, v3 GPU quick bench, v3 semantic stress telemetry.",
        "DESIGNED (not claimed measured): DXGI zero-copy shared handle, CASO flip-discard runtime, click-through overlay, full FFX port, NVAPI/OFA SDK, real WM_INPUT/NVML hooks.",
        "Next: real GPU live path + shared-surface presentation + real input/thermal signals + full 120-frame v3 matrix."
    ], chart="04_throughput.png")

    slide("Reproducibility & Release",[
        "Build: `cargo build -p kairos-cli --release` (v3.0.0).",
        "Run: `kairos.exe info` / `bench --gpu --frames 120` / `live --mode auto --semantic-stress`.",
        "Artifacts: benchmarks/*.json, docs/charts/*.png, Research Dossier DOCX, Presentation PPTX.",
        "License: MIT. Author: Shaker Ahmed Tawfiq Al-Aroury (???? ???? ????? ????????), Amman Arab University."
    ], note="Repository includes v1/v2/v3 provenance and honest claim labels.")

    prs.save(PPTX_OUT)
    print("pptx:", PPTX_OUT)

if __name__=='__main__':
    build_docx(); build_pptx()
