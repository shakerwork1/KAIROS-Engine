#!/usr/bin/env python
"""Generate the KAIROS research dossier (.docx) and presentation (.pptx).

Visual system: "instrument-panel editorial" (see design_system.md).
All performance figures are drawn from benchmarks/results.json so the prose can
never drift from the measured artifact.
"""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor as DocxRGB

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches as PInches, Pt as PPt

BASE = Path(__file__).resolve().parents[1]
RESULTS = BASE / "benchmarks" / "results.json"
CHARTS = BASE / "docs" / "charts"
DOCX_OUT = BASE / "docs" / "KAIROS-Research-Dossier.docx"
PPTX_OUT = BASE / "docs" / "KAIROS-Presentation.pptx"

# ---- palette ---------------------------------------------------------------
INK = "14171A"
PAPER = "F4EFE6"
PAPER_HI = "FBF8F1"
AMBER = "E8A33D"
TEAL = "3FB6A8"
CORAL = "E4572E"
SLATE = "5C6670"
GRID = "CFC6B8"
C_INK = RGBColor(0x14, 0x17, 0x1A)
C_PAPER = RGBColor(0xF4, 0xEF, 0xE6)
C_PAPER_HI = RGBColor(0xFB, 0xF8, 0xF1)
C_AMBER = RGBColor(0xE8, 0xA3, 0x3D)
C_TEAL = RGBColor(0x3F, 0xB6, 0xA8)
C_CORAL = RGBColor(0xE4, 0x57, 0x2E)
C_SLATE = RGBColor(0x5C, 0x66, 0x70)
C_MUTED = RGBColor(0xD8, 0xD2, 0xC6)

SERIF = "Georgia"
MONO = "Consolas"


def load():
    with open(RESULTS, "r", encoding="utf-8") as fh:
        return json.load(fh)


DATA = load()
HW = DATA["hardware"]
RUNS = DATA["runs"]


def rlabel(r):
    return f'{r["resolution"].replace("x", "×")} · {r["mode"].title()}'


def case_line(r):
    lat = r["latency_ms"]
    q = r["quality"]
    return (f'{r["resolution"]:>9}  {r["mode"].title():<11} {r["synthesis"]:<12} '
            f'{lat["mean"]:6.2f} ms  p95 {lat["p95"]:6.2f}  PSNR {q["psnr_db"]:5.2f}  '
            f'SSIM {q["ssim"]:.3f}  out {r["effective_output_fps"]:5.1f} fps')


# ===========================================================================
# DOCX helpers
# ===========================================================================
def rgb(hexstr):
    return DocxRGB(int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


def set_run_font(run, name=SERIF, size=11, color=INK, bold=False, italic=False):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), name)


def char_spacing(run, twentieths=40):
    rpr = run._element.get_or_add_rPr()
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:val"), str(twentieths))
    rpr.append(sp)


def para_border(paragraph, color=AMBER, size=12, edge="bottom"):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    e = OxmlElement(f"w:{edge}")
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(size))
    e.set(qn("w:space"), "6")
    e.set(qn("w:color"), color)
    pbdr.append(e)


def shade_cell(cell, color):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcpr.append(shd)


def cell_margins(cell, top=60, bottom=60, left=90, right=90):
    tcpr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("bottom", bottom), ("start", left), ("end", right)):
        e = OxmlElement(f"w:{tag}")
        e.set(qn("w:w"), str(val))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tcpr.append(mar)


def table_borders(table, color=GRID):
    tbl = table._tbl
    tblpr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        borders.append(e)
    tblpr.append(borders)


def repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader")
    e.set(qn("w:val"), "true")
    trpr.append(e)


def docx_table(doc, headers, rows, widths=None, mono_cols=True, size=8.2):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table_borders(table)
    hdr = table.rows[0]
    repeat_header(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.text = ""
        shade_cell(c, INK)
        cell_margins(c)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h.upper())
        set_run_font(run, MONO, size - 0.4, PAPER, bold=True)
        char_spacing(run, 20)
    for ri, row in enumerate(rows):
        cells = table.add_row().cells
        for i, val in enumerate(row):
            c = cells[i]
            c.text = ""
            shade_cell(c, PAPER_HI if ri % 2 == 0 else PAPER)
            cell_margins(c)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(str(val))
            set_run_font(run, MONO if mono_cols else SERIF, size, INK)
    if widths:
        for i, w in enumerate(widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)
    return table


def add_page_field(paragraph):
    run = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)


def h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(8)
    para_border(p, AMBER, 14)
    run = p.add_run(text)
    set_run_font(run, SERIF, 19, INK, bold=True)
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(text)
    set_run_font(run, SERIF, 13.5, INK, bold=True)
    return p


def kicker(doc, text, color=CORAL):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text.upper())
    set_run_font(run, MONO, 8.3, color, bold=True)
    char_spacing(run, 60)
    return p


def body(doc, text, size=10.8, after=6, italic=False, color=INK, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.32
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    set_run_font(run, SERIF, size, color, italic=italic)
    return p


def bullet(doc, text, color=INK, size=10.4):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.25
    run = p.add_run(text)
    set_run_font(run, SERIF, size, color)
    return p


def mono_block(doc, lines):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    ppr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "EEE7DA")
    ppr.append(shd)
    for i, line in enumerate(lines):
        run = p.add_run(line)
        set_run_font(run, MONO, 8.8, INK)
        if i < len(lines) - 1:
            run.add_break()


def caption(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(text)
    set_run_font(run, MONO, 8.0, SLATE)
    return p


def add_figure(doc, filename, width_cm=16.2):
    path = CHARTS / filename
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(path), width=Cm(width_cm))


# ===========================================================================
# DOCX build
# ===========================================================================
def build_docx():
    doc = Document()

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = SERIF
    normal.font.size = Pt(10.8)
    normal.font.color.rgb = rgb(INK)
    normal.paragraph_format.space_after = Pt(6)

    sec = doc.sections[0]
    sec.page_height = Cm(29.7)
    sec.page_width = Cm(21.0)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(1.9)
    sec.left_margin = Cm(2.1)
    sec.right_margin = Cm(2.1)

    # footer
    footer = sec.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = fp.add_run("KAIROS · Research Dossier · v1.0.0   ·   ")
    set_run_font(run, MONO, 7.5, SLATE)
    add_page_field(fp)

    # ------------------------------------------------------------------ cover
    kicker(doc, "Research Dossier · 2026 · KAIROS Engine v1.0.0")
    t = doc.add_paragraph()
    t.paragraph_format.space_before = Pt(4)
    t.paragraph_format.space_after = Pt(0)
    run = t.add_run("KAIROS")
    set_run_font(run, SERIF, 54, INK, bold=True)
    sub = doc.add_paragraph()
    sub.paragraph_format.space_after = Pt(6)
    run = sub.add_run("Motion Synthesis at the Speed of Perception")
    set_run_font(run, SERIF, 17, AMBER, italic=True)
    para_border(sub, AMBER, 18)

    # cover banner
    banner = doc.add_table(rows=1, cols=1)
    banner.autofit = False
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.rows[0].cells[0]
    bc.width = Cm(16.6)
    shade_cell(bc, INK)
    cell_margins(bc, top=260, bottom=260, left=320, right=320)
    bc.text = ""
    p0 = bc.paragraphs[0]
    p0.paragraph_format.space_after = Pt(6)
    r = p0.add_run("Real-time temporal frame synthesis and latency governance for the "
                   "displays used by AI coding agents.")
    set_run_font(r, SERIF, 13, PAPER, italic=True)
    p1 = bc.add_paragraph()
    p1.paragraph_format.space_after = Pt(0)
    r = p1.add_run("A six-plane engine — intake, motion, temporal, detail, governance, "
                   "presentation — built in Rust, measured end-to-end on a consumer laptop RTX GPU.")
    set_run_font(r, SERIF, 10, "D8D2C6")

    body(doc, "")
    kicker(doc, "Provenance key", color=TEAL)
    body(doc,
         "MEASURED — produced by this build on this machine and reproducible from the "
         "commands in the appendix.  IMPLEMENTED — real code paths verified at runtime "
         "(GPU probe, capture, governor, telemetry).  DESIGNED — architecture or a "
         "performance model that was not executed on GPU hardware in this study. Every "
         "figure and table below is labelled with one of these three states so a "
         "projection is never mistaken for a measurement.", after=10)

    meta = docx_table(
        doc,
        ["Field", "Value"],
        [
            ["Project", "KAIROS (Καιρός) — the opportune moment"],
            ["Version", DATA["version"]],
            ["Timestamp (UTC)", DATA["timestamp_utc"]],
            ["CPU", f'{HW["cpu"]} · {HW["logical_cores"]} logical cores'],
            ["Memory", f'{HW["ram_gb"]:.1f} GB'],
            ["Operating system", HW["os"]],
            ["GPU", f'{HW["gpu"]["name"]} · {HW["gpu"]["total_mb"]:.0f} MB'],
            ["Driver / CUDA", f'{HW["gpu"]["driver"]} / {HW["gpu"]["cuda"]}'],
            ["Toolchain", "Rust 1.100.1 · wgpu 22.1 · windows-sys 0.59 · rtrb 0.3"],
            ["Artifacts", "benchmarks/results.json · docs/charts/*.png · this dossier · deck"],
        ],
        widths=[4.2, 12.4],
        mono_cols=False,
        size=9,
    )

    doc.add_page_break()

    # --------------------------------------------------------------- contents
    h1(doc, "Contents")
    contents = [
        "1. Executive summary",
        "2. The problem: the gap between rendered and perceived",
        "3. Architecture: six planes, one frame budget",
        "4. Modes and synthesis policy",
        "5. Safety, governance, and the honesty of falling back",
        "6. Implementation status ledger",
        "7. Benchmark methodology",
        "8. Measured results",
        "9. Analysis: reading the numbers",
        "10. The GPU performance envelope (designed)",
        "11. Limitations and threats to validity",
        "12. Roadmap",
        "13. Reproducibility appendix",
    ]
    for item in contents:
        body(doc, item, size=10.6, after=3)

    body(doc,
         "A note on scope: this document reports a correctness-first CPU reference of the "
         "KAIROS pipeline, the runtime subsystems that are genuinely live (adapter probe, "
         "screen capture, governor, telemetry, pacing), and a clearly-labelled design model "
         "for the GPU execution path. It does not claim measured sub-millisecond GPU kernels.",
         after=4, italic=True, color=SLATE, size=9.6)

    # ------------------------------------------------------ executive summary
    doc.add_page_break()
    h1(doc, "1 · Executive summary")
    body(doc,
         "Displays increasingly refresh faster than renderers can produce frames, and the "
         "gap is most visible exactly where it hurts: cursor motion, camera pans, and the "
         "scrolling text an AI coding agent streams onto a developer's screen. KAIROS treats "
         "the interval between two rendered frames as a material to be synthesised rather "
         "than a hole to be ignored. It estimates dense motion, warps the neighbouring "
         "frames to an arbitrary fractional time, restores local detail, and governs the "
         "whole pipeline against a hard per-frame latency budget — degrading, never "
         "hallucinating, when the budget cannot be met.")
    body(doc,
         "This dossier reports the v1.0.0 engine: eight Rust crates, a reproducible "
         "five-case benchmark, a live telemetry loop with a lock-free frame queue and MMCSS "
         "scheduling, and a GPU adapter probe that enumerates the discrete RTX 3050 on both "
         "Vulkan and DX12. The headline finding is deliberately double-edged. On the CPU "
         "reference, reconstruction quality is solid — PSNR between "
         f'{min(r["quality"]["psnr_db"] for r in RUNS):.2f} and '
         f'{max(r["quality"]["psnr_db"] for r in RUNS):.2f} dB and SSIM between '
         f'{min(r["quality"]["ssim"] for r in RUNS):.3f} and '
         f'{max(r["quality"]["ssim"] for r in RUNS):.3f} against analytic ground truth — '
         "but per-frame latency is an order of magnitude above the competitive budget. The "
         "governor does the honest thing: it detects the overrun and bypasses synthesis to "
         "protect the user's latency. Closing that gap is the job of the GPU path, whose "
         "envelope we model explicitly in §10.")

    h2(doc, "Key measured results (120 frames per run)")
    docx_table(
        doc,
        ["Case", "Synth", "Mean ms", "p95 ms", "PSNR dB", "SSIM", "Out fps"],
        [[rlabel(r), r["synthesis"], f'{r["latency_ms"]["mean"]:.2f}',
          f'{r["latency_ms"]["p95"]:.2f}', f'{r["quality"]["psnr_db"]:.2f}',
          f'{r["quality"]["ssim"]:.3f}', f'{r["effective_output_fps"]:.1f}'] for r in RUNS],
        widths=[4.6, 2.6, 2.0, 1.9, 2.0, 1.7, 1.9],
        size=8.6,
    )
    caption(doc, "MEASURED · CPU reference pipeline on "
                 f'{HW["cpu"]} / {HW["gpu"]["name"]}. Effective output assumes the 2× '
                 "temporal multiplier. Budgets (4.2 / 8.3 / 33.3 ms) are the product targets; "
                 "the reference is over budget in every case, which is why the governor "
                 "reports BYPASS.")

    h2(doc, "What is real in this build")
    bullet(doc, "A complete, warning-free Rust workspace (8 crates) that compiles and runs on Windows 11.")
    bullet(doc, "A live wgpu probe enumerating the RTX 3050 6GB on Vulkan and DX12, with compute-workgroup limits.")
    bullet(doc, "Working GDI screen capture (BitBlt + GetDIBits) into the pipeline's RGB frame format.")
    bullet(doc, "A closed-loop governor, MMCSS 'Games' scheduling request, lock-free rtrb queue, and QPC pacer.")
    bullet(doc, "A reproducible benchmark that computes true analytic PSNR/SSIM at fractional timesteps.")

    # --------------------------------------------------------------- problem
    doc.add_page_break()
    h1(doc, "2 · The problem: the gap between rendered and perceived")
    body(doc,
         "A 60 Hz renderer produces a new image every 16.7 ms. A 240 Hz display wants one "
         "every 4.2 ms. The renderer cannot simply 'go faster'; frame-time is dominated by "
         "the application's own scene, not by the display. The result is that most of the "
         "display's refreshes show either the same frame again (judder) or a blur where the "
         "eye expects continuous motion. This is felt most sharply not in cinematic content "
         "but in the high-contrast, text-dense motion of a coding session: a cursor sweep, a "
         "fast scroll, a window drag.")
    body(doc,
         "KAIROS reframes the problem. Instead of asking the renderer for more frames, it "
         "asks what the frames it already produced imply about the moments in between. Two "
         "operations matter. Interpolation places a synthetic frame between two real ones "
         "(used when the newest frame is already available and latency is not critical, as "
         "in quality and offline modes). Extrapolation predicts beyond the newest frame, "
         "trading a little accuracy for the lower latency that competitive play demands. The "
         "engine supports both behind one policy object, so the same machinery serves a "
         "twitch shooter and a video export.")

    h2(doc, "Latency budget arithmetic")
    body(doc,
         "For a target refresh R and a temporal multiplier m, the synthesiser must complete "
         "within roughly 1000/(R·m) milliseconds to stay ahead of the display, minus capture "
         "and presentation overhead. KAIROS encodes these as explicit budgets rather than "
         "implicit hopes: 4.2 ms for competitive, 8.3 ms for quality, and 33.3 ms for "
         "offline. The governor compares a rolling estimate and a tail percentile against the "
         "budget; if the tail cannot be held, it degrades the pipeline stepwise before it "
         "ever risks a stutter.")
    mono_block(doc, [
        "target 240 Hz, multiplier 2  ->  budget ≈ 1000 / (240 × 2) = 2.1 ms  (engine uses 4.2 ms headroom)",
        "target 120 Hz, multiplier 2  ->  budget ≈ 1000 / (120 × 2) = 4.2 ms  (engine uses 8.3 ms headroom)",
        "target  30 Hz, multiplier 2  ->  budget ≈ 1000 / ( 30 × 2) = 16.7 ms (engine uses 33.3 ms headroom)",
    ])
    caption(doc, "IMPLEMENTED · Budget constants and derivation. Headroom is intentional: it "
                 "absorbs capture jitter and presentation scheduling without violating the "
                 "display deadline.")

    # ------------------------------------------------------------ architecture
    doc.add_page_break()
    h1(doc, "3 · Architecture: six planes, one frame budget")
    body(doc,
         "KAIROS is organised as six planes that map one-to-one onto crates. Each plane has a "
         "single responsibility and a narrow interface, which keeps the experimental motion "
         "and temporal code swappable while the governance and presentation layers stay "
         "stable. The name is deliberate: Καιρός is the opportune moment — the right instant "
         "to act — which is precisely what a temporal synthesiser must decide.")
    docx_table(
        doc,
        ["Plane", "Crate", "Responsibility", "State"],
        [
            ["P0 Intake", "kairos-intake", "Capture frames (synthetic or GDI screen), change mask / ROI", "IMPLEMENTED"],
            ["P1 Motion", "kairos-motion", "Dense block-matching flow, smoothing, fwd/bwd + photometric confidence", "MEASURED"],
            ["P2 Temporal", "kairos-temporal", "Confidence/occlusion-aware warp, ghosting guard, safety gate", "MEASURED"],
            ["P3 Detail", "kairos-detail", "Saliency/motion-adaptive luma high-pass detail transfer", "MEASURED"],
            ["P4 Governor", "kairos-governor", "Closed-loop latency/VRAM state machine with hysteresis", "IMPLEMENTED"],
            ["P5 Present", "kairos-present", "MMCSS guard, QPC pacer, rtrb queue, telemetry dashboard", "IMPLEMENTED"],
            ["Core", "kairos-core", "Frames, QPC timing, config/modes, metrics, analytic scene", "IMPLEMENTED"],
            ["CLI", "kairos-cli", "info / bench / live orchestration, hardware + wgpu probe", "IMPLEMENTED"],
        ],
        widths=[2.7, 3.0, 8.2, 2.7],
        size=8.2,
    )
    caption(doc, "Crate map. 'State' reflects the honesty ledger: MEASURED planes are exercised "
                 "in the benchmark; IMPLEMENTED subsystems are exercised at runtime but are not "
                 "the subject of the quality/latency figures.")

    h2(doc, "Dataflow")
    body(doc,
         "A capture thread produces frames into a single-producer/single-consumer ring. The "
         "synthesis thread drains to the newest frame (draining aggressively is what keeps "
         "latency low under load), estimates motion from the previous and current frames, "
         "warps to the requested fractional time, refines detail, and hands the result to the "
         "pacer. The pacer enforces the target refresh and drops stale frames rather than "
         "queueing them. The governor observes every frame's end-to-end time and its own "
         "recent percentile, and can command the synthesis thread to run at reduced flow "
         "scale, at minimal quality, or not at all.")
    body(doc,
         "Two design choices are worth calling out. First, the safety gate in P2 is not a "
         "cosmetic clamp: when confidence collapses or the extrapolation displacement would "
         "exceed a sane bound, the plane returns the nearest real frame and flags the output "
         "as a fallback. A synthesised frame that is wrong is worse than a duplicated frame "
         "that is late. Second, the governor is allowed to lose. If the budget cannot be met, "
         "bypassing is the correct outcome, and the benchmark is designed to show exactly "
         "that rather than to hide it.")

    # ----------------------------------------------------------------- modes
    doc.add_page_break()
    h1(doc, "4 · Modes and synthesis policy")
    body(doc,
         "Modes are presets over a single configuration object, so a mode is not a separate "
         "code path but a point in a continuous policy space. The differences that matter are "
         "the direction of synthesis, the flow resolution, the search radius, and the budget.")
    docx_table(
        doc,
        ["Mode", "Synthesis", "t", "Budget", "Flow scale", "Search", "Target"],
        [
            ["Competitive", "Extrapolate", "1.5", "4.2 ms", "0.35", "r=2", "240 Hz"],
            ["Quality", "Interpolate", "0.5", "8.3 ms", "0.50", "r=3", "120 Hz"],
            ["Offline", "Interpolate", "0.5", "33.3 ms", "0.50", "r=3", "30 Hz"],
        ],
        widths=[3.0, 3.0, 1.4, 2.4, 2.6, 1.6, 2.4],
        size=9,
    )
    caption(doc, "IMPLEMENTED · Mode presets. Extrapolation uses a clamped blend toward the "
                 "newest frame (0.5–0.85) to keep prediction honest; interpolation blends at "
                 "the exact fractional t. The multiplier is 2× in all modes.")
    body(doc,
         "Competitive mode is deliberately conservative on flow resolution and search radius "
         "because extrapolation punishes large, wrong displacements far more than "
         "interpolation does. Quality mode spends more compute on a larger search window and "
         "a finer flow grid. Offline mode shares quality's accuracy settings but has a budget "
         "loose enough that the governor should not need to intervene, which makes it the "
         "cleanest measurement of the synthesis path itself.")

    # --------------------------------------------------------------- safety
    h1(doc, "5 · Safety, governance, and the honesty of falling back")
    body(doc,
         "The most important claim in this document is not a latency number; it is that the "
         "engine is designed to be trusted with a developer's primary display. That means "
         "hard limits, user-mode-only operation, and a governor that treats the latency "
         "budget as inviolable.")
    docx_table(
        doc,
        ["State", "Trigger", "Action"],
        [
            ["FULL", "EMA and p95 comfortably under budget", "Full flow scale and detail"],
            ["Reduced", "EMA approaching budget", "Lower flow scale; cheaper search"],
            ["Minimal", "p95 over budget", "Minimum flow scale; detail suppressed"],
            ["Bypass", "Sustained overrun", "Duplicate nearest frame; no synthesis"],
        ],
        widths=[2.6, 6.6, 7.4],
        size=8.8,
    )
    caption(doc, "IMPLEMENTED · Governor hysteresis. Upgrades require sustained headroom so the "
                 "pipeline does not oscillate between states.")
    bullet(doc, "Hardware ceiling: synthesis is not permitted to exceed a 2560 MB VRAM budget; the governor tracks VRAM and degrades before the ceiling is reached.")
    bullet(doc, "Ring 3 only: no kernel driver, no anti-cheat surface, no privileged memory access. Capture is GDI; the GPU is probed through wgpu, not hooked.")
    bullet(doc, "Thermal deference: the laptop profile privileges sustained clocks and a quiet fan curve over peak burst; MMCSS 'Games' is requested but never assumed.")
    bullet(doc, "No silent hallucination: the P2 safety gate and the ghosting guard fall back to the nearest real frame when confidence is low.")
    body(doc,
         "This is why the benchmark's governor report — BYPASS in every case — is a feature "
         "of the study rather than an embarrassment. The CPU reference cannot meet a "
         "GPU-class budget, and the governor, correctly, refuses to pretend otherwise. A "
         "system that reported success here would be lying.", italic=True)

    # ---------------------------------------------------------------- ledger
    doc.add_page_break()
    h1(doc, "6 · Implementation status ledger")
    body(doc,
         "Research prose drifts from code unless it is forced not to. The ledger below is the "
         "contract this dossier is written against; where a claim is not MEASURED, it says so.")
    docx_table(
        doc,
        ["State", "Items"],
        [
            ["MEASURED", "End-to-end CPU-reference latency, PSNR/SSIM vs analytic ground truth, "
                         "throughput, temporal flicker, fallback rate, per-stage timing profile"],
            ["IMPLEMENTED", "Rust workspace; GDI capture; wgpu adapter probe (RTX 3050 on Vulkan + DX12); "
                            "governor; MMCSS request; QPC pacer; rtrb queue; telemetry dashboard; "
                            "info/bench/live CLI; JSON artifacts"],
            ["DESIGNED", "Zero-copy DXGI desktop duplication; hardware optical flow (NVIDIA OF SDK / "
                         "Optical Flow Accelerator); FP16 GPU warp and detail kernels; SPSC GPU queue; "
                         "the projected latency envelope in §10"],
        ],
        widths=[3.0, 13.6],
        size=8.6,
    )
    caption(doc, "The three-state ledger used as a recurring provenance device throughout this document.")

    # ------------------------------------------------------------ methodology
    h1(doc, "7 · Benchmark methodology")
    body(doc,
         "The benchmark is intentionally harder than a demo. Instead of rendering two frames "
         "and eyeballing the result, it uses an analytic scene with continuous closed-form "
         "motion and renders ground truth at the exact fractional timestep being synthesised. "
         "That makes PSNR and SSIM true reconstruction errors of the synthesis operation "
         "rather than proxies for 'does it look okay'.")
    bullet(doc, "Scene: panning, rotation, and parallax motion with deterministic seed; each run draws fresh frames at 60 fps timesteps.")
    bullet(doc, "Ground truth: the scene is sampled at t0 + t·dt for the mode's t (0.5 interpolate, 1.5 extrapolate), independent of the synthesised pixels.")
    bullet(doc, "Warmup: the first four frames of each run are discarded so allocator and cache effects do not contaminate the tail.")
    bullet(doc, "Statistics: mean, median, p95, p99, min, max, and standard deviation per case, from 120 frames.")
    bullet(doc, "Environment: GPU and CPU telemetry are sampled around, not during, the timed loop, so the measurement probe does not perturb the tail it is measuring.")
    bullet(doc, "Reproducibility: one command regenerates benchmarks/results.json, and tools/make_charts.py regenerates every figure from it.")
    mono_block(doc, [
        "cargo build --release",
        "kairos bench --out benchmarks/results.json",
        "python tools/make_charts.py",
        "python tools/make_docs.py",
    ])
    caption(doc, "MEASURED · Reproducibility commands. Timestamps and hardware are captured into "
                 "the JSON so an artifact can be traced to a specific machine and run.")

    # --------------------------------------------------------------- results
    doc.add_page_break()
    h1(doc, "8 · Measured results")
    body(doc,
         f'All figures below are from {DATA["frames_per_run"]} frames per case on '
         f'{HW["cpu"]} with {HW["ram_gb"]:.1f} GB RAM and an {HW["gpu"]["name"]} '
         f'(driver {HW["gpu"]["driver"]}, CUDA {HW["gpu"]["cuda"]}). The CPU reference is '
         "single-process and uses Rayon across logical cores for the per-pixel stages.")

    h2(doc, "8.1 Latency against budget")
    add_figure(doc, "01_latency_budget.png")
    caption(doc, "Figure 1 · MEASURED. Mean and p95 per-frame latency against the mode budget "
                 "(coral rule). Every case exceeds its budget, which is the expected result for "
                 "a CPU reference and the trigger for the governor's BYPASS state.")

    h2(doc, "8.2 Reconstruction quality")
    add_figure(doc, "02_reconstruction_quality.png")
    caption(doc, "Figure 2 · MEASURED. PSNR and SSIM against analytic ground truth at the exact "
                 "fractional timestep. SSIM is uniformly high because the warped content is "
                 "structurally faithful even where absolute pixel error is large.")

    h2(doc, "8.3 Throughput")
    add_figure(doc, "04_throughput.png")
    caption(doc, "Figure 3 · MEASURED. Input throughput and the effective 2× output rate. The "
                 "reference does not reach the 60 fps source rate at any resolution, which is "
                 "the quantitative case for moving P1–P3 onto the GPU.")

    h2(doc, "8.4 Where the time goes")
    add_figure(doc, "03_phase_breakdown.png")
    caption(doc, "Figure 4 · MEASURED (profiled 60-frame pass). Motion estimation and per-pixel "
                 "warping dominate; the rewritten detail plane is a single luma high-pass and "
                 "now costs a small fraction of the frame.")

    # --------------------------------------------------------------- analysis
    doc.add_page_break()
    h1(doc, "9 · Analysis: reading the numbers")
    body(doc,
         "Three conclusions follow from the measurements, and they point in the same "
         "direction.")
    h2(doc, "9.1 Quality is already sufficient; latency is not")
    body(doc,
         f'PSNR in the high twenties and SSIM around {min(r["quality"]["ssim"] for r in RUNS):.3f} '
         "mean the warped frames are structurally close to ground truth even when absolute "
         "colour error is large — which is exactly the regime where a downstream detail pass "
         "and human perception do their best work. Temporal flicker is low "
         f'({min(r["quality"]["temporal_flicker"] for r in RUNS):.3f}–'
         f'{max(r["quality"]["temporal_flicker"] for r in RUNS):.3f} mean absolute difference '
         "between consecutive outputs), so the synthesis is temporally stable. The problem is "
         "not that the frames are wrong; it is that they arrive too slowly.")
    h2(doc, "9.2 The reference is compute- and bandwidth-bound in the expected places")
    body(doc,
         "The per-stage profile confirms that block-matching flow and per-pixel bilinear "
         "warping are the cost centres, which is precisely what a GPU is for: both are "
         "embarrassingly data-parallel, both are bandwidth-friendly when frames stay in VRAM, "
         "and both have mature hardware or SDK implementations. The detail plane, once "
         "reduced to a single luma high-pass added back to all three channels, is no longer a "
         "bottleneck — a useful lesson that the cheapest quality win was an algorithmic "
         "simplification, not a faster inner loop.")
    h2(doc, "9.3 The governor is the product")
    body(doc,
         "The most valuable behaviour in the benchmark is the one that looks like failure: "
         "BYPASS in every case. It demonstrates that the closed-loop governor measures what "
         "actually happened, compares it to a real deadline, and protects the user when the "
         "implementation cannot keep its promise. Any system that can be trusted on a "
         "developer's primary display must be able to say 'no' — and this one does, loudly, "
         "in the artifact.")

    # -------------------------------------------------------------- projection
    h1(doc, "10 · The GPU performance envelope (designed)")
    body(doc,
         "The projection below is a design model, not a measurement. It assumes the RTX 3050's "
         "adapter-probed compute limits, hardware optical flow (NVIDIA Optical Flow SDK / "
         "Optical Flow Accelerator), fused FP16 warp and detail kernels, and frames that "
         "remain resident in VRAM end to end. Under those assumptions the pipeline fits "
         "inside the competitive budget with headroom for capture and presentation.")
    add_figure(doc, "05_gpu_projection.png")
    caption(doc, "Figure 5 · DESIGNED MODEL, not measured. A roofline estimate of the GPU path. "
                 "It is included to make the performance argument explicit and falsifiable, not "
                 "to claim a result that this build did not produce.")
    docx_table(
        doc,
        ["Component", "Assumption", "Provenance"],
        [
            ["Optical flow", "Hardware OFA / SDK at HD resolution", "DESIGNED"],
            ["Temporal warp", "Fused bilinear warp in FP16 compute shader", "DESIGNED"],
            ["Detail transfer", "Single-pass luma high-pass on GPU", "DESIGNED"],
            ["Transfer", "Zero-copy DXGI; no host round-trip", "DESIGNED"],
            ["Adapter limits", "Vulkan/DX12 compute WG 1024×1024×1024 / 768", "IMPLEMENTED (probed)"],
        ],
        widths=[3.4, 9.4, 3.8],
        size=8.8,
    )
    caption(doc, "The only MEASURED/IMPLEMENTED row is the adapter limits, which come from the "
                 "live wgpu probe. Everything else is a design target.")

    # ------------------------------------------------------------- limitations
    doc.add_page_break()
    h1(doc, "11 · Limitations and threats to validity")
    bullet(doc, "CPU reference, not GPU execution. The reported latency is the cost of a portable, correctness-first implementation and is not representative of the designed GPU path.")
    bullet(doc, "Analytic scene. PSNR/SSIM are measured against a synthetic scene with continuous motion; real game captures contain disocclusion, transparency, and UI that stress the confidence model differently.")
    bullet(doc, "Laptop power state. The host is a laptop on the Balanced power plan; absolute latencies will vary with thermals and background load, which is why percentiles and the exact hardware are recorded alongside the means.")
    bullet(doc, "Subpixel ground truth vs discrete capture. The benchmark's ground truth is analytic; a production system must accept the quantisation of real capture, which can only lower the achievable PSNR.")
    bullet(doc, "Governor bypass. Because the reference is over budget, the governor bypasses in every measured case; this validates the safety logic but does not exercise the full-quality synthesis path under a met budget.")
    bullet(doc, "No anti-cheat interaction was tested. The design deliberately stays in Ring 3 and avoids injection, but compatibility with specific titles is out of scope for this study.")

    # ----------------------------------------------------------------- roadmap
    h1(doc, "12 · Roadmap")
    docx_table(
        doc,
        ["Horizon", "Work", "Why"],
        [
            ["Next", "Zero-copy DXGI desktop duplication into VRAM", "Removes the host round-trip that dominates the GPU path"],
            ["Next", "Hardware optical flow via NVIDIA OF SDK / OFA", "Replaces block matching; the single largest latency win"],
            ["Next", "FP16 compute-shader warp + detail", "Fuses P2/P3 and keeps frames on-device"],
            ["Then", "Distilled detail network (ONNX → FP16)", "Raises perceptual quality in disocclusions"],
            ["Then", "Per-title adaptive policies and anti-cheat-safe presentation", "Widen compatibility without privileged code"],
            ["Later", "Cross-vendor flow (AMD/Intel) and HDR-aware synthesis", "Portability beyond a single GPU vendor"],
        ],
        widths=[2.4, 7.6, 6.6],
        size=8.8,
    )
    caption(doc, "Sequenced so each step is independently measurable against the same benchmark.")

    # --------------------------------------------------------- reproducibility
    h1(doc, "13 · Reproducibility appendix")
    body(doc,
         "Everything in this dossier can be regenerated from the repository. The commands "
         "below assume the KAIROS workspace root.")
    mono_block(doc, [
        "cargo build --release",
        ".\\target\\release\\kairos.exe info",
        ".\\target\\release\\kairos.exe bench --out benchmarks/results.json",
        ".\\target\\release\\kairos.exe live --source synthetic --seconds 8 --out benchmarks/live_telemetry.json",
        "python tools/make_charts.py",
        "python tools/make_docs.py",
    ])
    caption(doc, "MEASURED · The benchmark and live loop write JSON; the two Python tools read "
                 "that JSON and regenerate every figure and both documents.")

    h2(doc, "Artifacts")
    docx_table(
        doc,
        ["Path", "Contents"],
        [
            ["benchmarks/results.json", "Hardware, wgpu adapters, five measured runs"],
            ["benchmarks/live_telemetry.json", "Live loop snapshot and governor behaviour"],
            ["docs/charts/*.png", "Five figures (four measured, one designed model)"],
            ["docs/KAIROS-Research-Dossier.docx", "This document"],
            ["docs/KAIROS-Presentation.pptx", "Companion deck"],
            ["design_system.md", "Visual identity and provenance grammar"],
        ],
        widths=[7.4, 9.2],
        size=8.8,
    )

    body(doc, "")
    para_border(doc.add_paragraph(), AMBER, 14)
    body(doc,
         "KAIROS · Καιρός · “the opportune moment.” Measure the gap; then close it.",
         size=12, italic=True, color=AMBER, align="center")

    doc.save(DOCX_OUT)
    print(f"  docx: {DOCX_OUT.name}  ({DOCX_OUT.stat().st_size / 1024:.0f} KB)")


# ===========================================================================
# PPTX helpers
# ===========================================================================
def px(slide):
    return slide.shapes


def bg(slide, color=C_INK):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def box(slide, x, y, w, h):
    tb = slide.shapes.add_textbox(PInches(x), PInches(y), PInches(w), PInches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    return tb


def text(slide, x, y, w, h, s, size=16, color=C_PAPER, font=SERIF, bold=False,
         italic=False, align=PP_ALIGN.LEFT, spacing=1.05, anchor=MSO_ANCHOR.TOP):
    tb = box(slide, x, y, w, h)
    tf = tb.text_frame
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = s
    r.font.name = font
    r.font.size = PPt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb


def card(slide, x, y, w, h, fill=C_PAPER, line=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PInches(x), PInches(y),
                                 PInches(w), PInches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = PPt(0.75)
    try:
        shp.adjustments[0] = 0.045
    except Exception:
        pass
    shp.shadow.inherit = False
    return shp


def rule(slide, x, y, w, h, color=C_AMBER):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PInches(x), PInches(y),
                                 PInches(w), PInches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def content_slide(prs, kicker, title, provenance="IMPLEMENTED", accent=C_AMBER):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg(slide, C_INK)
    text(slide, 0.7, 0.5, 12.0, 0.3, kicker.upper(), 11, accent, MONO, bold=True)
    text(slide, 0.66, 0.82, 12.0, 0.9, title, 32, C_PAPER, SERIF, bold=True)
    rule(slide, 0.7, 1.62, 1.4, 0.05, accent)
    text(slide, 0.7, 7.06, 12.0, 0.3,
         f"KAIROS · v1.0.0 · {provenance}", 8.5, C_SLATE, MONO)
    return slide


def bullets(slide, x, y, w, h, items, size=13, color=C_INK, gap=0.62, bullet_color=C_AMBER):
    for i, it in enumerate(items):
        yy = y + i * gap
        rule(slide, x, yy + 0.11, 0.16, 0.16, bullet_color)
        text(slide, x + 0.28, yy, w - 0.28, 0.6, it, size, color, SERIF, spacing=1.05)


def stat_card(slide, x, y, w, h, big, label, note, accent=C_AMBER):
    card(slide, x, y, w, h, C_PAPER)
    text(slide, x + 0.3, y + 0.22, w - 0.6, 0.9, big, 34, accent, SERIF, bold=True)
    text(slide, x + 0.3, y + 1.05, w - 0.6, 0.4, label.upper(), 10.5, C_SLATE, MONO, bold=True)
    text(slide, x + 0.3, y + 1.4, w - 0.6, h - 1.5, note, 11, C_INK, SERIF, spacing=1.05)


def add_chart(slide, filename, x=0.55, y=1.78, w=8.9):
    path = CHARTS / filename
    slide.shapes.add_picture(str(path), PInches(x), PInches(y), width=PInches(w))


def callout(slide, x, y, w, h, title, items, accent=C_AMBER):
    card(slide, x, y, w, h, C_PAPER)
    text(slide, x + 0.28, y + 0.24, w - 0.56, 0.5, title.upper(), 11, accent, MONO, bold=True)
    yy = y + 0.78
    for it in items:
        text(slide, x + 0.28, yy, w - 0.56, 0.7, it, 11.5, C_INK, SERIF, spacing=1.05)
        yy += 0.8


# ===========================================================================
# PPTX build
# ===========================================================================
def build_pptx():
    prs = Presentation()
    prs.slide_width = PInches(13.333)
    prs.slide_height = PInches(7.5)

    avg_psnr = sum(r["quality"]["psnr_db"] for r in RUNS) / len(RUNS)
    avg_ssim = sum(r["quality"]["ssim"] for r in RUNS) / len(RUNS)

    # ---- 1 title
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, C_INK)
    text(s, 0.8, 0.9, 12.0, 0.4, "KAIROS  ·  v1.0.0  ·  RESEARCH ENGINE",
         12, C_AMBER, MONO, bold=True)
    text(s, 0.72, 1.35, 12.0, 1.6, "KAIROS", 66, C_PAPER, SERIF, bold=True)
    rule(s, 0.8, 3.02, 2.2, 0.07, C_AMBER)
    text(s, 0.8, 3.22, 11.5, 0.9, "Motion Synthesis at the Speed of Perception",
         26, C_AMBER, SERIF, italic=True)
    text(s, 0.8, 4.18, 10.8, 1.1,
         "Real-time temporal frame synthesis and latency governance for the displays used by "
         "AI coding agents.", 15, C_MUTED, SERIF, spacing=1.12)
    rule(s, 0.8, 6.28, 11.7, 0.02, C_SLATE)
    text(s, 0.8, 6.42, 12.0, 0.4,
         f'MEASURED ON  {HW["cpu"]}  ·  {HW["gpu"]["name"]}  ·  {DATA["timestamp_utc"]}',
         9.5, C_SLATE, MONO)

    # ---- 2 the gap
    s = content_slide(prs, "The problem", "You feel 8 ms. Displays demand 4.", "MEASURED · DESIGNED")
    text(s, 0.7, 1.95, 5.2, 2.6,
         "A renderer emits a frame every 16.7 ms; a 240 Hz panel asks for one every 4.2 ms. "
         "The eye reads the missing moments as judder and blur — worst of all in the "
         "text-dense motion of a coding session.", 15, C_PAPER, SERIF, spacing=1.2)
    stat_card(s, 6.2, 1.9, 2.15, 3.4, "240", "Hz target", "Display refresh we are trying to satisfy without a faster renderer.", C_AMBER)
    stat_card(s, 8.5, 1.9, 2.15, 3.4, "4.2", "ms budget", "Competitive per-frame synthesis deadline, encoded, not hoped for.", C_TEAL)
    stat_card(s, 10.8, 1.9, 2.15, 3.4, "2×", "multiplier", "One synthetic frame per real frame, governed against the deadline.", C_CORAL)
    text(s, 0.7, 5.75, 12.0, 0.9,
         "KAIROS treats the interval between real frames as material to synthesise — not a hole to ignore.",
         16, C_AMBER, SERIF, italic=True)

    # ---- 3 architecture
    s = content_slide(prs, "Architecture", "Six planes, one frame budget.", "IMPLEMENTED · MEASURED")
    planes = [
        ("P0", "INTAKE", "GDI screen capture or analytic synthetic source; change mask / ROI.", C_TEAL),
        ("P1", "MOTION", "Dense block-matching flow, smoothing, fwd/bwd + photometric confidence.", C_AMBER),
        ("P2", "TEMPORAL", "Confidence/occlusion-aware warp, ghosting guard, safety gate.", C_AMBER),
        ("P3", "DETAIL", "Saliency- and motion-adaptive luma high-pass detail transfer.", C_AMBER),
        ("P4", "GOVERNOR", "Closed-loop latency/VRAM state machine with hysteresis.", C_TEAL),
        ("P5", "PRESENT", "MMCSS guard, QPC pacer, rtrb queue, telemetry dashboard.", C_TEAL),
    ]
    for i, (tag, name, desc, ac) in enumerate(planes):
        col = i % 3
        row = i // 3
        x = 0.7 + col * 4.12
        y = 1.95 + row * 2.28
        card(s, x, y, 3.86, 2.0, C_PAPER)
        rule(s, x, y, 0.5, 0.05, ac)
        text(s, x + 0.26, y + 0.2, 1.2, 0.5, tag, 15, ac, MONO, bold=True)
        text(s, x + 0.9, y + 0.22, 2.8, 0.4, name, 12, C_SLATE, MONO, bold=True)
        text(s, x + 0.26, y + 0.72, 3.4, 1.1, desc, 11.5, C_INK, SERIF, spacing=1.08)
    text(s, 0.7, 6.5, 12.0, 0.4,
         "capture → estimate → warp → refine → govern → pace    ·    eight Rust crates under one workspace",
         11, C_SLATE, MONO)

    # ---- 4 modes
    s = content_slide(prs, "Policy", "Three modes, one governor.", "IMPLEMENTED")
    modes = [
        ("COMPETITIVE", "Extrapolate · t=1.5", ["4.2 ms budget", "Flow scale 0.35", "Search r=2", "Target 240 Hz"], C_CORAL),
        ("QUALITY", "Interpolate · t=0.5", ["8.3 ms budget", "Flow scale 0.50", "Search r=3", "Target 120 Hz"], C_AMBER),
        ("OFFLINE", "Interpolate · t=0.5", ["33.3 ms budget", "Flow scale 0.50", "Search r=3", "Target 30 Hz"], C_TEAL),
    ]
    for i, (name, sub, items, ac) in enumerate(modes):
        x = 0.7 + i * 4.12
        card(s, x, 1.95, 3.86, 3.9, C_PAPER)
        rule(s, x + 0.28, 2.2, 0.5, 0.06, ac)
        text(s, x + 0.3, 2.38, 3.3, 0.5, name, 16, C_INK, SERIF, bold=True)
        text(s, x + 0.3, 2.86, 3.3, 0.4, sub, 11, ac, MONO, bold=True)
        yy = 3.4
        for it in items:
            text(s, x + 0.3, yy, 3.3, 0.4, it, 12, C_INK, SERIF)
            yy += 0.55
    text(s, 0.7, 6.3, 12.0, 0.5,
         "Extrapolation trades a little accuracy for latency; interpolation spends compute on accuracy. Same machinery, different point in policy space.",
         12, C_SLATE, SERIF, italic=True)

    # ---- 5 safety
    s = content_slide(prs, "Safety", "Falling back is a feature, not a failure.", "IMPLEMENTED")
    card(s, 0.7, 1.9, 6.05, 4.4, C_PAPER)
    text(s, 1.0, 2.15, 5.5, 0.4, "GOVERNOR STATES", 11, C_AMBER, MONO, bold=True)
    states = [("FULL", "under budget"), ("REDUCED", "EMA near budget"),
              ("MINIMAL", "p95 over budget"), ("BYPASS", "sustained overrun")]
    yy = 2.65
    for st, cond in states:
        text(s, 1.0, yy, 1.7, 0.4, st, 13, C_INK, MONO, bold=True)
        text(s, 2.7, yy, 3.8, 0.4, cond, 12.5, C_SLATE, SERIF)
        yy += 0.72
    text(s, 1.0, 5.55, 5.4, 0.6, "Upgrades require sustained headroom, so the pipeline never oscillates.", 10.5, C_SLATE, SERIF, italic=True)
    card(s, 6.95, 1.9, 5.65, 4.4, C_PAPER)
    text(s, 7.25, 2.15, 5.1, 0.4, "INVARIANTS", 11, C_TEAL, MONO, bold=True)
    bullets(s, 7.25, 2.65, 5.05, 3.4, [
        "VRAM ceiling 2560 MB; degrade before the edge.",
        "Ring 3 only: no driver, no injection, no anti-cheat surface.",
        "Thermal deference over peak burst; MMCSS requested, never assumed.",
        "Low confidence → nearest real frame, never a silent hallucination.",
    ], size=11.5, gap=0.82)

    # ---- 6 ledger
    s = content_slide(prs, "Honesty", "We label every claim.", "PROVENANCE LEDGER")
    cols = [
        ("MEASURED", C_AMBER, ["Latency mean / p95 / p99", "PSNR & SSIM vs analytic truth",
                               "Throughput, flicker, fallback", "Per-stage timing profile"]),
        ("IMPLEMENTED", C_TEAL, ["Rust workspace, 8 crates", "GDI capture; wgpu adapter probe",
                                 "Governor, MMCSS, pacer, queue", "info / bench / live CLI"]),
        ("DESIGNED", C_CORAL, ["Zero-copy DXGI duplication", "Hardware optical flow (OFA/SDK)",
                               "FP16 GPU warp & detail", "Projected latency envelope"]),
    ]
    for i, (name, ac, items) in enumerate(cols):
        x = 0.7 + i * 4.12
        card(s, x, 1.95, 3.86, 4.0, C_PAPER)
        rule(s, x + 0.28, 2.2, 0.5, 0.06, ac)
        text(s, x + 0.3, 2.38, 3.3, 0.5, name, 16, ac, SERIF, bold=True)
        yy = 2.98
        for it in items:
            text(s, x + 0.3, yy, 3.35, 0.6, "—  " + it, 11, C_INK, SERIF, spacing=1.05)
            yy += 0.66
    text(s, 0.7, 6.25, 12.0, 0.5,
         "A projection is never presented as a measurement. This is the contract the dossier is written against.",
         12, C_SLATE, SERIF, italic=True)

    # ---- 7 latency chart
    s = content_slide(prs, "Results · latency", "Measured against the budget.", "MEASURED · CPU REFERENCE")
    add_chart(s, "01_latency_budget.png")
    callout(s, 9.62, 1.85, 3.25, 4.6, "Read this honestly", [
        "Every case exceeds its budget.",
        "The governor detects it and returns BYPASS.",
        "This is the safety system working, not a hidden failure.",
        "The GPU path is the fix — see the model.",
    ], C_CORAL)

    # ---- 8 quality
    s = content_slide(prs, "Results · quality", "Structurally faithful frames.", "MEASURED")
    add_chart(s, "02_reconstruction_quality.png")
    callout(s, 9.62, 1.85, 3.25, 4.0, "The takeaway", [
        f"Mean PSNR ≈ {avg_psnr:.1f} dB",
        f"Mean SSIM ≈ {avg_ssim:.3f}",
        "Flicker is low; synthesis is stable.",
        "Accuracy is not the bottleneck — latency is.",
    ], C_AMBER)

    # ---- 9 phases
    s = content_slide(prs, "Results · profile", "Where the time actually goes.", "MEASURED · PROFILED")
    add_chart(s, "03_phase_breakdown.png")
    callout(s, 9.62, 1.85, 3.25, 4.2, "Engineering notes", [
        "Flow + warp dominate.",
        "Both are ideal GPU workloads.",
        "Detail is now a single luma high-pass.",
        "Cheapest win was algorithmic, not micro-optimised.",
    ], C_TEAL)

    # ---- 10 projection
    s = content_slide(prs, "The GPU envelope", "The path to real-time — modelled, not claimed.",
                      "DESIGNED MODEL · NOT MEASURED", C_CORAL)
    add_chart(s, "05_gpu_projection.png")
    callout(s, 9.62, 1.85, 3.25, 4.2, "Design target", [
        "Hardware optical flow + fused FP16 warp.",
        "Frames stay in VRAM end to end.",
        "Fits 4.2 / 8.3 ms budgets with headroom.",
        "Falsifiable: each step re-measured.",
    ], C_CORAL)

    # ---- 11 limits
    s = content_slide(prs, "Limits & next", "What this study does not prove.", "THREATS TO VALIDITY")
    bullets(s, 0.8, 1.95, 5.7, 4.4, [
        "Latency is CPU reference, not GPU execution.",
        "Ground truth is analytic; real capture is harder.",
        "Laptop thermals and background load vary.",
        "Governor bypass means full-quality path is untested under a met budget.",
        "No anti-cheat compatibility testing was performed.",
    ], size=13, color=C_PAPER, gap=0.82, bullet_color=C_CORAL)
    card(s, 6.95, 1.9, 5.65, 4.5, C_PAPER)
    text(s, 7.25, 2.15, 5.1, 0.4, "ROADMAP", 11, C_AMBER, MONO, bold=True)
    text(s, 7.25, 2.68, 5.05, 3.5,
         "1.  Zero-copy DXGI into VRAM\n\n"
         "2.  Hardware optical flow (OFA / SDK)\n\n"
         "3.  Fused FP16 warp + detail shaders\n\n"
         "4.  Distilled detail network in disocclusions\n\n"
         "5.  Cross-vendor flow and HDR-aware synthesis",
         12, C_INK, SERIF, spacing=1.1)

    # ---- 12 close
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, C_INK)
    text(s, 0.8, 1.0, 12.0, 0.4, "REPRODUCE", 12, C_TEAL, MONO, bold=True)
    text(s, 0.75, 1.4, 12.0, 0.9, "One command. One artifact.", 34, C_PAPER, SERIF, bold=True)
    rule(s, 0.8, 2.35, 1.8, 0.06, C_AMBER)
    text(s, 0.85, 2.75, 11.6, 2.4,
         "cargo build --release\n"
         ".\\target\\release\\kairos.exe info\n"
         ".\\target\\release\\kairos.exe bench --out benchmarks/results.json\n"
         ".\\target\\release\\kairos.exe live --source synthetic --seconds 8\n"
         "python tools\\make_charts.py\n"
         "python tools\\make_docs.py",
         13, C_PAPER, MONO, spacing=1.5)
    text(s, 0.8, 5.85, 12.0, 0.9, "Measure the gap. Then close it.", 22, C_AMBER, SERIF, italic=True)
    text(s, 0.8, 7.02, 12.0, 0.3,
         f'KAIROS · v1.0.0 · {HW["gpu"]["name"]} · {DATA["timestamp_utc"]}',
         8.5, C_SLATE, MONO)

    prs.save(PPTX_OUT)
    print(f"  pptx: {PPTX_OUT.name}  ({PPTX_OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    print("KAIROS document generation")
    build_docx()
    build_pptx()
    print("done")
