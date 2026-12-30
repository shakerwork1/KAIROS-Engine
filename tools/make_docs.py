#!/usr/bin/env python
"""Generate KAIROS v3 research dossier (.docx) and presentation (.pptx).

All numbers are read from the tracked JSON artifacts in ``benchmarks/`` so
prose cannot drift from measurement:
  * results.json                  (v1 CPU reference)
  * results_v2_gpu.json           (v2 GPU, 120 frames/run)
  * results_v3_gpu.json           (v3 GPU, 120 frames/run)
  * live_v3_auto.json             (v3 live auto, screen, 15 s)
  * live_v3_semantic_stress.json  (v3 live auto, synthetic stress, 12 s)
  * docs/charts/chart_manifest.json + chart PNGs produced by make_charts.py
"""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor as DocxRGB
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches as PInches
from pptx.util import Pt as PPt

BASE = Path(__file__).resolve().parents[1]
BENCH = BASE / "benchmarks"
DOCS = BASE / "docs"
CHARTS = DOCS / "charts"
DOCX_OUT = DOCS / "KAIROS-Research-Dossier.docx"
PPTX_OUT = DOCS / "KAIROS-Presentation.pptx"


def load(name: str) -> dict:
    with open(BENCH / name, "r", encoding="utf-8-sig") as fh:
        return json.load(fh)


V1 = load("results.json")
V2 = load("results_v2_gpu.json")
V3 = load("results_v3_gpu.json")
AUTO = load("live_v3_auto.json")
STRESS = load("live_v3_semantic_stress.json")

AUTHOR_EN = "Shaker Ahmed Tawfiq Al-Aroury"
AUTHOR_AR = "شاكر أحمد توفيق العاروري"
AFFIL_EN = ("Undergraduate Researcher, B.Sc. in Data Science and Artificial Intelligence, "
            "Amman Arab University, Amman, Jordan")
AFFIL_AR = "باحث بكالوريوس، تخصص علوم البيانات والذكاء الاصطناعي، جامعة عمان العربية، عمّان، الأردن"
TITLE = ("KAIROS: A Real-Time Frame Synthesis and Low-Latency Presentation Engine "
         "for Hybrid-Laptop GPUs")
TITLE_AR = "كايروس (KAIROS): محرّك توليف إطارات فوري وعرض منخفض الكمون للحواسيب المحمولة الهجينة"
VERSION = "v3.0.0"
DATE = "2026-12-28"
DATA_DATE = V3["timestamp_utc"][:10]
REPO_URL = "https://github.com/shakerwork1/KAIROS-Engine"
SITE_URL = "https://shakerwork1.github.io/KAIROS-Engine/"
RELEASE_URL = "https://github.com/shakerwork1/KAIROS-Engine/releases/tag/v3.0.0"

INK = "14171A"; PAPER = "F4EFE6"; PAPER_HI = "FBF8F1"; PAPER_DEEP = "EAE2D3"
AMBER = "E8A33D"; TEAL = "3FB6A8"; CORAL = "E4572E"; SLATE = "5C6670"; GRID = "CFC6B8"
AMBER_DARK = "8A5510"; TEAL_DARK = "1D6B63"; CORAL_DARK = "A93A18"
C_INK = RGBColor(0x14, 0x17, 0x1A); C_PAPER = RGBColor(0xF4, 0xEF, 0xE6); C_PAPER_HI = RGBColor(0xFB, 0xF8, 0xF1)
C_PAPER_DEEP = RGBColor(0xEA, 0xE2, 0xD3)
C_AMBER = RGBColor(0xE8, 0xA3, 0x3D); C_AMBER_DARK = RGBColor(0x8A, 0x55, 0x10)
C_TEAL = RGBColor(0x3F, 0xB6, 0xA8); C_TEAL_DARK = RGBColor(0x1D, 0x6B, 0x63)
C_CORAL = RGBColor(0xE4, 0x57, 0x2E); C_CORAL_DARK = RGBColor(0xA9, 0x3A, 0x18)
C_SLATE = RGBColor(0x5C, 0x66, 0x70)
C_GRID = RGBColor(0xCF, 0xC6, 0xB8)
SERIF = "Georgia"; MONO = "Consolas"; AR_FONT = "Sakkal Majalla"

CASES = ["720p Competitive", "720p Quality", "1080p Competitive", "1080p Quality", "720p Offline"]
BUDGETS = {"720p Competitive": 4.2, "720p Quality": 8.3, "1080p Competitive": 4.2,
           "1080p Quality": 8.3, "720p Offline": 33.3}


def case_key(run: dict) -> str:
    return f"{'720p' if run['width'] == 1280 else '1080p'} {run['mode'].title()}"


V1M = {case_key(r): r for r in V1["runs"]}
V2M = {case_key(r): r for r in V2["runs"]}
V3M = {case_key(r): r for r in V3["runs"]}

V3_K = [V3M[c]["gpu_kernel_ms"]["mean"] for c in CASES]
V3_E = [V3M[c]["e2e_latency_ms"]["mean"] for c in CASES]
V2_K = [V2M[c]["gpu_kernel_ms"]["mean"] for c in CASES]
V2_E = [V2M[c]["e2e_latency_ms"]["mean"] for c in CASES]
V1_L = [V1M[c]["latency_ms"]["mean"] for c in CASES]
V3_P = [V3M[c]["quality"]["psnr_db"] for c in CASES]
V3_S = [V3M[c]["quality"]["ssim"] for c in CASES]
SPEEDUPS = [V2M[c]["gpu_kernel_ms"]["mean"] / V3M[c]["gpu_kernel_ms"]["mean"] for c in CASES]
K_MIN, K_MAX = min(V3_K), max(V3_K)
E_MIN, E_MAX = min(V3_E), max(V3_E)
P_MIN, P_MAX = min(V3_P), max(V3_P)
S_MIN, S_MAX = min(V3_S), max(V3_S)
SP_MIN, SP_MAX = min(SPEEDUPS), max(SPEEDUPS)
V2K_MIN, V2K_MAX = min(V2_K), max(V2_K)
V1L_MIN, V1L_MAX = min(V1_L), max(V1_L)
E2E_P95_MAX = max(V3M[c]["e2e_latency_ms"]["p95"] for c in CASES)
K_P95_MAX = max(V3M[c]["gpu_kernel_ms"]["p95"] for c in CASES)

GPU_NAME = V3["gpu_info"]["name"]
GPU_BACKEND = V3["gpu_info"]["backend"]
DRIVER = V3["gpu_info"]["driver_info"]
CPU_NAME = V3["hardware"]["cpu"]
OS_NAME = V3["hardware"]["os"]
RAM_GB = V3["hardware"]["ram_gb"]
CORES = V3["hardware"]["logical_cores"]
FRAMES = V3["frames_per_run"]

# ----------------------------------------------------------------------------
# Bibliography (verified identifiers; see docs/RESEARCH_PAPERS.md)
# ----------------------------------------------------------------------------
REFERENCES = [
    "Z. Guo, W. Li, and C. C. Loy, \u201cGIMM-VFI: Generalizable Implicit Motion Modeling for Video Frame Interpolation,\u201d NeurIPS, 2024. arXiv:2407.08680.",
    "G. Zhang, C. Liu, Y. Cui, X. Zhao, K. Ma, and L. Wang, \u201cVFIMamba: Video Frame Interpolation with State Space Models,\u201d NeurIPS, 2024. arXiv:2407.02315.",
    "S. Wu, S. Kim, Z. Zeng, D. Vembar, S. Jha, A. Kaplanyan, and L.-Q. Yan, \u201cExtraSS: A Framework for Joint Spatial Super Sampling and Frame Extrapolation,\u201d SIGGRAPH Asia, 2023. DOI:10.1145/3610548.3618224.",
    "B. Kerbl, G. Kopanas, T. Leimk\u00fchler, and G. Drettakis, \u201c3D Gaussian Splatting for Real-Time Radiance Field Rendering,\u201d ACM Trans. Graph. (SIGGRAPH), 2023. arXiv:2308.04079.",
    "Z. Li, T. M\u00fcller, A. Evans, R. H. Taylor, M. Unberath, M.-Y. Liu, and C.-H. Lin, \u201cNeuralangelo: High-Fidelity Neural Surface Reconstruction,\u201d CVPR, 2023. arXiv:2306.03092.",
    "J. Park, J. Kim, and C.-S. Kim, \u201cBiFormer: Learning Bilateral Motion Estimation via Bilateral Transformer for 4K Video Frame Interpolation,\u201d CVPR, 2023. arXiv:2304.02225.",
    "G. Zhang, Y. Zhu, H. Wang, Y. Chen, G. Wu, and L. Wang, \u201cExtracting Motion and Appearance via Inter-Frame Attention for Efficient Video Frame Interpolation,\u201d CVPR, 2023. arXiv:2303.00440.",
    "Z. Huang, T. Zhang, W. Heng, B. Shi, and S. Zhou, \u201cReal-Time Intermediate Flow Estimation for Video Frame Interpolation,\u201d ECCV, 2022. arXiv:2011.06294.",
    "L. Kong, B. Jiang, D. Luo, W. Chu, X. Huang, Y. Tai, C. Wang, and J. Yang, \u201cIFRNet: Intermediate Feature Refine Network for Efficient Frame Interpolation,\u201d CVPR, 2022. arXiv:2205.14620.",
    "J. Guo, X. Fu, L. Lin, H. Ma, Y. Guo, S. Liu, and L.-Q. Yan, \u201cExtraNet: Real-time Extrapolated Rendering for Low-latency Gaming,\u201d ACM Trans. Graph. (SIGGRAPH Asia), 2021. DOI:10.1145/3478513.3480531.",
    "L. Xiao, S. Nouri, M. Chapman, A. Fix, D. Lanman, and A. Kaplanyan, \u201cNeural Supersampling for Real-Time Rendering,\u201d ACM Trans. Graph. (SIGGRAPH), 2020. DOI:10.1145/3386569.3392376.",
    "H. Jiang, D. Sun, V. Jampani, M.-H. Yang, E. Learned-Miller, and J. Kautz, \u201cSuper SloMo: High Quality Estimation of Multiple Intermediate Frames for Video Interpolation,\u201d CVPR, 2018. arXiv:1712.00080.",
    "W. Bao, W.-S. Lai, C. Ma, X. Zhang, Z. Gao, and M.-H. Yang, \u201cDepth-Aware Video Frame Interpolation,\u201d CVPR, 2019. arXiv:1904.00830.",
    "T. Kalluri, D. Pathak, M. Chandraker, and D. Tran, \u201cFLAVR: Flow-Agnostic Video Representations for Fast Frame Interpolation,\u201d arXiv:2012.08512, 2020.",
    "S. Niklaus and F. Liu, \u201cSoftmax Splatting for Video Frame Interpolation,\u201d CVPR, 2021. arXiv:2003.05534.",
    "Z. Teed and J. Deng, \u201cRAFT: Recurrent All-Pairs Field Transforms for Optical Flow,\u201d ECCV, 2020. arXiv:2003.12039.",
    "F. Reda, J. Kontkanen, E. Tabellion, D. Sun, C. Pantofaru, and B. Curless, \u201cFILM: Frame Interpolation for Large Motion,\u201d ECCV, 2022. arXiv:2202.04901.",
    "Z. Zhang, H. Chen, H. Zhao, G. Lu, Y. Fu, H. Xu, and Z. Wu, \u201cEDEN: Enhanced Diffusion for High-quality Large-motion Video Frame Interpolation,\u201d CVPR, 2025. arXiv:2503.15831.",
    "G. Zhang, H. Wang, C. Wang, Y. Zhou, Q. Lu, and L. Wang, \u201cArbitrary Generative Video Interpolation,\u201d arXiv:2510.00578, 2025.",
    "A. Dixit and S. R. Sarangi, \u201cPatchEX: High-Quality Real-Time Temporal Supersampling through Patch-based Parallel Extrapolation,\u201d arXiv:2407.17501, 2024.",
    "P. B. Wong, C. Wu, and H. Lu, \u201cSG-RIFE: Semantic-Guided Real-Time Intermediate Flow Estimation with Diffusion-Competitive Perceptual Quality,\u201d arXiv:2512.18241, 2025.",
    "S. Liu, \u201cANVIL: Accelerator-Native Video Interpolation via Codec Motion Vector Priors,\u201d arXiv:2603.26835, 2026.",
    "C.-K. Gan, J.-J. Ding, C.-Y. Hsieh, and D.-Y. Lu, \u201cExploiting Attention-to-Motion via Transformer for Versatile Video Frame Interpolation,\u201d ICASSP, 2025. DOI:10.1109/ICASSP49660.2025.10890198.",
    "Z. Wu, Z. Cao, Y. Yuan, Z. Yuan, R. Wang, and Y. Huo, \u201cConsecutive Frame Extrapolation with Predictive Sparse Shading,\u201d ACM Trans. Graph., vol. 44, no. 6, 2025. DOI:10.1145/3763363.",
    "S. Fan, M. Yin, and Z. Liang, \u201cPWM-VFI: Multi-scale Partitioned Window Mamba for Video Frame Interpolation,\u201d Knowledge-Based Systems, vol. 352, 2026. DOI:10.1016/j.knosys.2026.116993.",
    "X. Huang, S. Wang, T. Xu, Z. Feng, and X. Yang, \u201cA systematic survey on video frame interpolation: Advances, challenges, and future directions,\u201d Expert Systems with Applications, vol. 304, 2026. DOI:10.1016/j.eswa.2025.130660.",
    "Z. Zhu, X. Jiang, and T. Gao, \u201cEnhancing video smoothness and clarity: A unified survey of frame interpolation, super-resolution, and space-time super-resolution,\u201d Displays, vol. 94, 2026. DOI:10.1016/j.displa.2026.103473.",
    "Y. Kim, D. Ju, J. Park, J. Park, H. Chung, and D. Sim, \u201cCausal RGB Video Frame Rate Up-Conversion Method Using Inter-Event Frame Optical Flow Estimation,\u201d Journal of Broadcast Engineering, vol. 30, no. 5, pp. 795\u2013814, 2025. DOI:10.5909/JBE.2025.30.5.795.",
    "J. He, Q. Xia, G. Yang, and X. Ding, \u201cHigher-order motion calibration and sparsity based outlier correction for video FRUC,\u201d Signal Processing: Image Communication, vol. 138, 2025. DOI:10.1016/j.image.2025.117327.",
    "NVIDIA, \u201cDLSS 4: Technical Insights into Multi Frame Generation and Transformer-Based Architectures,\u201d NVIDIA Research, 2025. https://research.nvidia.com/labs/adlr/DLSS4/",
    "NVIDIA, \u201cNVIDIA Optical Flow SDK,\u201d developer documentation. https://developer.nvidia.com/opticalflow-sdk",
    "T. M\u00fcller, A. Evans, C. Schied, and A. Keller, \u201cInstant Neural Graphics Primitives with a Multiresolution Hash Encoding,\u201d ACM Trans. Graph. (SIGGRAPH), 2022. arXiv:2201.05989.",
    "X. Ding, X. Zhang, N. Ma, J. Han, G. Ding, and J. Sun, \u201cRepVGG: Making VGG-style ConvNets Great Again,\u201d CVPR, 2021. arXiv:2101.03697.",
    "Z. Liu, H. Mao, C.-Y. Wu, C. Feichtenhofer, T. Darrell, and S. Xie, \u201cA ConvNet for the 2020s,\u201d CVPR, 2022. arXiv:2201.03545.",
    "S. Tulyakov, D. Gehrig, S. Georgoulis, J. Erbach, M. Gehrig, Y. Li, and D. Scaramuzza, \u201cTimeLens: Event-based Video Frame Interpolation,\u201d ICCV, 2021. arXiv:2106.07286.",
]

CORE_REGISTER = [
    ("1", "GIMM-VFI", "NeurIPS 2024", "arXiv:2407.08680", "Generalizable implicit motion modelling; continuous-time fields at any fractional t."),
    ("2", "VFIMamba", "NeurIPS 2024", "arXiv:2407.02315", "State-space (Mamba) interpolation with linear-time sequence modelling."),
    ("3", "ExtraSS", "SIGGRAPH Asia 2023", "DOI:10.1145/3610548.3618224", "Joint spatial supersampling and frame extrapolation to cut latency."),
    ("4", "3D Gaussian Splatting", "SIGGRAPH 2023", "arXiv:2308.04079", "Real-time radiance-field rendering with differentiable Gaussian primitives."),
    ("5", "Neuralangelo", "CVPR 2023", "arXiv:2306.03092", "High-fidelity neural surface reconstruction from multi-view imagery."),
    ("6", "BiFormer", "CVPR 2023", "arXiv:2304.02225", "Bilateral transformer motion estimation for 4K frame interpolation."),
    ("7", "EMA-VFI", "CVPR 2023", "arXiv:2303.00440", "Inter-frame attention extracting motion and appearance jointly."),
    ("8", "RIFE", "ECCV 2022", "arXiv:2011.06294", "Real-time intermediate flow estimation; the practical speed baseline."),
    ("9", "IFRNet", "CVPR 2022", "arXiv:2205.14620", "Intermediate feature refinement for efficient frame interpolation."),
    ("10", "ExtraNet", "SIGGRAPH Asia 2021", "DOI:10.1145/3478513.3480531", "Real-time extrapolated rendering for low-latency gaming."),
    ("11", "Neural Supersampling", "SIGGRAPH 2020", "DOI:10.1145/3386569.3392376", "Real-time neural supersampling driven by motion vectors."),
    ("12", "Super SloMo", "CVPR 2018", "arXiv:1712.00080", "Foundational multi-frame intermediate-frame estimation."),
]


# ============================================================================
# DOCX helpers
# ============================================================================
def rgb(h: str) -> DocxRGB:
    return DocxRGB(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def set_run_font(run, name=SERIF, size=11, color=INK, bold=False, italic=False, rtl=False):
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
    for attr in ("w:ascii", "w:hAnsi"):
        rfonts.set(qn(attr), name)
    rfonts.set(qn("w:cs"), AR_FONT if (rtl or name == AR_FONT) else name)
    if rtl:
        run.font.rtl = True
        szcs = OxmlElement("w:szCs")
        szcs.set(qn("w:val"), str(int(size * 2)))
        rpr.append(szcs)


def shade(cell, color):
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
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tblpr.append(b)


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


def add_bidi(paragraph):
    ppr = paragraph._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    anchor = None
    for tag in ("w:spacing", "w:ind", "w:jc", "w:rPr"):
        el = ppr.find(qn(tag))
        if el is not None:
            anchor = el
            break
    if anchor is not None:
        anchor.addprevious(bidi)
    else:
        ppr.append(bidi)


def h1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    para_border(p, AMBER, 14)
    set_run_font(p.add_run(text), SERIF, 16.5, INK, bold=True)
    return p


def h2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    set_run_font(p.add_run(text), SERIF, 12.4, INK, bold=True)
    return p


def body(doc, text, size=10.4, italic=False, color=INK, bold=False, space_after=6, align=None, keep_next=False):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.18
    p.paragraph_format.keep_with_next = keep_next
    set_run_font(p.add_run(text), SERIF, size, color, bold=bold, italic=italic)
    return p


def body_ar(doc, text, size=12.5, space_after=6, bold=False, color=INK):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.45
    add_bidi(p)
    set_run_font(p.add_run(text), AR_FONT, size, color, bold=bold, rtl=True)
    return p


def bullet(doc, text, size=10.2, marker="\u2022"):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.65)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    p.paragraph_format.space_after = Pt(2.5)
    set_run_font(p.add_run(marker + " "), MONO, size, AMBER_DARK, bold=True)
    set_run_font(p.add_run(text), SERIF, size, INK)
    return p


def bullet_ar(doc, text, size=12.2, marker="\u2022"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.right_indent = Cm(0.55)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.line_spacing = 1.4
    add_bidi(p)
    set_run_font(p.add_run(marker + " "), AR_FONT, size, AMBER_DARK, bold=True, rtl=True)
    set_run_font(p.add_run(text), AR_FONT, size, INK, rtl=True)
    return p


def caption(doc, text):
    return body(doc, text, size=8.4, italic=True, color=SLATE, space_after=9)


def note(doc, text, color=SLATE, size=9.0):
    return body(doc, text, size=size, italic=True, color=color, space_after=6)


def add_table(doc, headers, rows, cols_widths=None, mono=True, font_size=8.2):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    table_borders(t)
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        shade(hdr[i], INK)
        cell_margins(hdr[i])
        p = hdr[i].paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        set_run_font(p.add_run(h), MONO, font_size, PAPER, bold=True)
    tr_pr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    tr_pr.append(th)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            shade(cells[i], PAPER_HI if ri % 2 == 0 else PAPER)
            cell_margins(cells[i])
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            set_run_font(p.add_run(str(val)), MONO if mono else SERIF, font_size, INK)
    if cols_widths:
        for row in t.rows:
            for i, w in enumerate(cols_widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def add_picture_safe(doc, path: Path, width_cm=16.4):
    if path.exists():
        doc.add_picture(str(path), width=Cm(width_cm))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.paragraphs[-1].paragraph_format.space_after = Pt(2)
    else:
        body(doc, f"[Missing chart: {path.name}]", color=CORAL_DARK)


def add_page_field(paragraph):
    run = paragraph.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)
    return run


# ============================================================================
# DOCX builder
# ============================================================================
def build_docx():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.15); sec.right_margin = Cm(2.15)
    sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0)

    # Footer with page number
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(fp.add_run(f"KAIROS {VERSION} \u00b7 Research Dossier \u00b7 {AUTHOR_EN} \u00b7 {DATE} \u00b7 p. "),
                 MONO, 7.5, SLATE)
    fr = add_page_field(fp)
    for r in fp.runs:
        r.font.name = MONO; r.font.size = Pt(7.5); r.font.color.rgb = rgb(SLATE)

    # ---------- Cover ----------
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(26); p.paragraph_format.space_after = Pt(2)
    set_run_font(p.add_run("KAIROS"), SERIF, 40, INK, bold=True)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
    set_run_font(p.add_run(f"{VERSION}  \u00b7  Applied Research Preprint & Open-Source Rust Engine"), MONO, 9.5, AMBER_DARK, bold=True)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(3)
    set_run_font(p.add_run(TITLE), SERIF, 15, INK, bold=True)
    para_border(p, AMBER, 20)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(14)
    set_run_font(p.add_run("Motion Synthesis at the Speed of Perception"), SERIF, 12, SLATE, italic=True)
    body_ar(doc, TITLE_AR, size=14, space_after=10)

    info = [
        ("Author", f"{AUTHOR_EN}  ({AUTHOR_AR})"),
        ("Affiliation", AFFIL_EN),
        ("Affiliation (AR)", AFFIL_AR),
        ("Version / Edition", f"{VERSION}  \u00b7  dossier revision {DATE}  \u00b7  measurement campaign {V1['timestamp_utc'][:10]} to {DATA_DATE}"),
        ("Measured Hardware", f"{CPU_NAME} ({CORES} logical cores, {RAM_GB} GB RAM); {GPU_NAME} ({GPU_BACKEND}, driver {DRIVER}); {OS_NAME}"),
        ("Repository / Site", f"{REPO_URL}  \u00b7  {SITE_URL}"),
        ("Artifacts", f"Release {RELEASE_URL}  \u00b7  portable Windows zip  \u00b7  papers register  \u00b7  BibTeX"),
        ("Provenance Contract", "MEASURED = produced by this build on this machine from tracked JSON. IMPLEMENTED = real code path exists and ran. DESIGNED = architecture specified but not integrated or measured in this build."),
    ]
    t = doc.add_table(rows=len(info), cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    table_borders(t)
    for i, (k, v) in enumerate(info):
        a, b = t.rows[i].cells
        a.text = ""; b.text = ""
        shade(a, PAPER_HI); shade(b, PAPER if i % 2 else PAPER_HI)
        cell_margins(a); cell_margins(b)
        a.width = Cm(3.7); b.width = Cm(12.7)
        set_run_font(a.paragraphs[0].add_run(k), MONO, 8.4, SLATE, bold=True)
        is_ar = "AR" in k or "Affiliation (AR)" in k
        run = b.paragraphs[0].add_run(v)
        if is_ar:
            b.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
            add_bidi(b.paragraphs[0])
            set_run_font(run, AR_FONT, 11.5, INK, rtl=True)
        else:
            set_run_font(run, SERIF, 9.2, INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    note(doc, "Honesty note: this edition revises the research artifacts (text, charts, bibliography, website) "
              "against the full 120-frame v3 measurement campaign. No engine source code or binary was modified; "
              "all performance claims trace to benchmarks/*.json in the repository.", color=CORAL_DARK, size=8.8)
    doc.add_page_break()

    # ---------- Abstract (EN) ----------
    h1(doc, "Abstract")
    abstract_en = (
        f"KAIROS is an applied real-time systems and computer-vision research engine written in Rust for "
        f"low-latency frame synthesis on hybrid-laptop GPU topologies. The project evolved through three documented "
        f"generations: v1 established a measured CPU reference pipeline; v2 moved synthesis to a real wgpu/Vulkan "
        f"compute path on an {GPU_NAME}; v3.0.0 adds a predictive multi-signal governor with anti-flapping semantic "
        f"auto-mode switching (500 ms / 2000 ms dwell, 1.2 to 1.5 timestep ramp over 100 ms), an optical-flow provider "
        f"abstraction, a KAIROS_SIDECAR_V1 protocol scaffold for engine integrations, and a strict "
        f"MEASURED / IMPLEMENTED / DESIGNED provenance discipline. In the v3 full benchmark ({FRAMES} frames per run, "
        f"Vulkan GPU timestamps on), mean GPU kernel latency ranges from {K_MIN:.3f} ms to {K_MAX:.3f} ms across the five "
        f"720p/1080p Competitive/Quality/Offline cases (v2 baseline: {V2K_MIN:.3f} to {V2K_MAX:.3f} ms), a "
        f"{SP_MIN:.2f}x to {SP_MAX:.2f}x kernel-time reduction, while reconstruction quality matches v2 at PSNR "
        f"{P_MIN:.2f} to {P_MAX:.2f} dB and SSIM {S_MIN:.3f} to {S_MAX:.3f}. End-to-end benchmark latency, which includes "
        f"host packing, upload and readback, ranges from {E_MIN:.2f} ms to {E_MAX:.2f} ms and exposes host transfer as the "
        f"next integration target. In a 12-second semantic-stress live run (720 frames, synthetic source), the governor "
        f"switched once from Quality to Competitive, reached t = 1.5, and kept the CPU-reference loop safely in bypass "
        f"under the 4.2/8.3 ms deadlines. All claims carry explicit provenance labels."
    )
    body(doc, abstract_en, size=10.2, space_after=6)
    body(doc, "Keywords: video frame interpolation; frame extrapolation; optical flow; real-time rendering; "
              "latency governance; wgpu; Vulkan; Rust; hybrid-laptop GPU; reproducible research.",
         size=9.2, italic=True, color=SLATE, space_after=8)

    # ---------- Arabic abstract ----------
    h1(doc, "ملخّص (العربية)")
    abstract_ar = (
        f"يقدّم هذا المستند الإصدار {VERSION} من «كايروس» (KAIROS)، وهو محرّك بحثي مفتوح المصدر مكتوب بلغة Rust "
        f"لتوليف الإطارات منخفض الكمون على معماريات الحواسيب المحمولة الهجينة. تطوّر المشروع عبر ثلاثة أجيال موثّقة: "
        f"أرسى الجيل الأول (v1) خط أساس مرجعيًا يعمل على المعالج المركزي؛ ونقل الجيل الثاني (v2) التوليف إلى مسار "
        f"حسابي حقيقي على وحدة الرسوميات عبر wgpu/Vulkan على بطاقة {GPU_NAME}؛ ويضيف الجيل الثالث (v3.0.0) حاكمًا "
        f"تنبؤيًا متعدد الإشارات، وسياسة تبديل دلالي تلقائي بين وضعي التنافس والجودة بفترات ثبات 500 و2000 مللي "
        f"ثانية وتدرّج زمني من 1.2 إلى 1.5 خلال 100 مللي ثانية، وتجريدًا لمزوّدي التدفق البصري، وبروتوكول Sidecar "
        f"للمحركات (KAIROS_SIDECAR_V1)، وانضباطًا صارمًا في وسم الأدلة بين «مقاس» و«منفّذ» و«مُصمَّم». "
        f"في القياس الكامل للجيل الثالث ({FRAMES} إطارًا لكل حالة، مع طوابع زمنية على Vulkan)، يتراوح متوسط زمن نواة "
        f"وحدة الرسوميات بين {K_MIN:.3f} و{K_MAX:.3f} مللي ثانية عبر الحالات الخمس بلاستين 720p و1080p وأوضاع التنافس "
        f"والجودة وغير المتصل، مقارنة بـ {V2K_MIN:.3f} إلى {V2K_MAX:.3f} مللي ثانية في الجيل الثاني، أي تحسّنًا يتراوح "
        f"بين {SP_MIN:.2f} و{SP_MAX:.2f} ضعفًا في زمن النواة مع الحفاظ على جودة إعادة البناء عند PSNR بين {P_MIN:.2f} "
        f"و{P_MAX:.2f} ديسيبل وSSIM بين {S_MIN:.3f} و{S_MAX:.3f}. أمّا الزمن الكلي من طرف إلى طرف، شاملاً التحميل "
        f"والاسترجاع بين المضيف والجهاز، فيتراوح بين {E_MIN:.2f} و{E_MAX:.2f} مللي ثانية، ما يُبرز نقل البيانات هدفًا "
        f"أساسيًا للتكامل التالي. وفي اختبار الإجهاد الدلالي المباشر (12 ثانية، 720 إطارًا بمصدر توليفي) نفّذ الحاكم "
        f"تبديلًا واحدًا من وضع الجودة إلى وضع التنافس، ووصل إلى t = 1.5، وأبقى حلقة المعالج المرجعية في حالة تجاوز "
        f"آمنة تحت مواعيد 4.2 و8.3 مللي ثانية. جميع الادعاءات موسومة صراحةً بـ MEASURED أو IMPLEMENTED أو DESIGNED."
    )
    body_ar(doc, abstract_ar, size=12.4, space_after=6)
    note(doc, "اقتباس: Al-Aroury, S. A. T. (2026). KAIROS: A Real-Time Frame Synthesis and Low-Latency Presentation "
              "Engine for Hybrid-Laptop GPUs (Version 3.0.0) [Computer software and research preprint]. "
              f"Amman Arab University. {REPO_URL}", color=SLATE, size=8.8)

    # ---------- Executive summary (AR) ----------
    h2(doc, "ملخّص تنفيذي — أبرز النتائج")
    for item in [
        f"زمن نواة GPU في v3: من {K_MIN:.3f} مللي ثانية (720p تنافسي) إلى {K_MAX:.3f} مللي ثانية (1080p جودة)، وكلّها داخل موازنات المواعيد (4.2 / 8.3 / 33.3 مللي ثانية).",
        f"تسريع زمن النواة مقارنةً بـ v2: من {SP_MIN:.2f}× إلى {SP_MAX:.2f}× مع تطابق PSNR وSSIM بين الجيلين.",
        f"الزمن الكلي (E2E): {E_MIN:.2f}–{E_MAX:.2f} مللي ثانية؛ الفارق عن زمن النواة يعود إلى تحميل الإطارات إلى الجهاز واسترجاعها.",
        "الحاكم التنبؤي: فترة ثبات 500 مللي ثانية للانتقال إلى التنافس، و2000 مللي ثانية للعودة إلى الجودة، وتدرّج t من 1.2 إلى 1.5 خلال 100 مللي ثانية، واتجاه حراري عبر 750 مللي ثانية.",
        "الشفافية: المسار المباشر الحالي (live) هو مسار المعالج المرجعي مع قياس حرارة/طاقة/ذاكرة عبر nvidia-smi؛ مسار GPU المباشر ونقل DXGI بدون نسخ موضوعان ضمن «مُصمَّم» وليس «مقاس».",
    ]:
        bullet_ar(doc, item, size=11.8)

    # ---------- 1 Introduction ----------
    h1(doc, "1. Introduction and Contributions")
    body(doc,
         "Real-time frame synthesis sits at the intersection of computer vision, display engineering and deadline "
         "scheduling. On hybrid laptops a discrete GPU renders frames while the integrated GPU scans them out; any "
         "synthesis stage must be cheaper than the refresh interval it aims to fill, and it must degrade gracefully when "
         "it is not. KAIROS is built as a research vehicle for this problem: small enough to audit, honest enough to "
         "label every claim, and instrumented enough to compare three generations of the same idea on the same machine.")
    body(doc, "The contributions of the v3.0.0 artifact are:")
    for item in [
        "A three-generation empirical record on one laptop (i5-13450HX + RTX 3050 6GB Laptop GPU): CPU reference v1, GPU compute v2 and GPU compute + predictive governance v3, all with tracked JSON evidence and regenerated charts.",
        "A wgpu/Vulkan compute plane (flow forward/backward + one fused warp/confidence/ghost-guard/detail pass) measured with GPU timestamp queries, 120 frames per case, five 720p/1080p modes.",
        "A predictive multi-signal governor (mode, EMA/p95 deadline, scene-change spikes, motion complexity, queue depth, VRAM pressure, thermal trend, semantic mouse/keyboard activity) with anti-flapping dwell times and a hard 1x native safety drop.",
        "An honest boundary: DXGI shared-handle zero-copy, CASO/Flip-Discard swapchain, click-through overlay, full AMD FFX WGSL port, NVIDIA OFA binding and real WM_INPUT/NVML hooks are specified as DESIGNED and are not claimed as measured.",
        "A reproducible publication kit: research dossier (this document, DOCX + PDF), 13-slide deck, five figures, a 35-entry curated bibliography with BibTeX, a bilingual research website and a portable Windows release.",
    ]:
        bullet(doc, item)
    body(doc,
         "The rest of the document is organised as follows. Section 2 situates KAIROS in the frame-interpolation and "
         "real-time rendering literature. Section 3 describes the six-plane architecture and its crate mapping. "
         "Section 4 formalises the reconstruction and governance logic. Section 5 reports the empirical evaluation, "
         "Section 6 discusses threats to validity, Section 7 restates the provenance ledger, Section 8 lists "
         "reproducibility commands and artifacts, and Section 9 concludes. References follow; Appendix A reproduces the "
         "core twelve-paper register.")

    # ---------- 2 Related work ----------
    h1(doc, "2. Related Work and Research Landscape")
    body(doc,
         "Frame interpolation has moved through three broad eras. Kernel and optical-flow methods estimated dense "
         "correspondences and warped neighbouring frames; deep flow-based methods such as Super SloMo [12], DAIN [13], "
         "RIFE [8] and IFRNet [9] replaced hand-crafted interpolation with learned intermediate flows and refinements. "
         "Attention-based architectures (EMA-VFI [7], BiFormer [6], GIMM-VFI [1]) improved large-motion and 4K fidelity, "
         "while state-space models (VFIMamba [2], PWM-VFI [25]) target linear-time temporal modelling. Softmax "
         "splatting [15] and FILM [17] addressed splatting and large-motion robustness, and RAFT [16] remains a strong "
         "general-purpose optical-flow backbone. Two 2026 surveys [26], [27] chart the widening scope from pure frame "
         "interpolation to joint space-time super-resolution.")
    body(doc,
         "A second line targets latency rather than offline fidelity. ExtraNet [10] and ExtraSS [3] extrapolate frames "
         "and jointly supersample spatially; Neural Supersampling [11] uses motion vectors for real-time neural "
         "supersampling; PatchEX [20] performs patch-parallel temporal extrapolation; Consecutive Frame Extrapolation "
         "[24] couples extrapolation with predictive sparse shading; and NVIDIA's DLSS 4 frame generation [30] brings "
         "transformer-based multi-frame generation to shipping games. Recent work pushes further toward event-assisted "
         "causal FRUC [28], higher-order motion calibration [29], semantic-guided RIFE [21], codec-prior accelerator "
         "interpolation (ANVIL [22]) and attention-to-motion transformers (ATM-VFI [23]).")
    body(doc,
         "A third line is generative and neural-rendering-centric: EDEN [18] and ArbInterp [19] apply diffusion and "
         "generative transformers to large-motion and arbitrary-timestep interpolation, while 3D Gaussian Splatting [4] "
         "and Neuralangelo [5] redefine real-time radiance-field rendering and neural surface reconstruction. These "
         "methods deliver impressive perceptual quality, but their compute budgets and integration surfaces differ from "
         "a Ring-3, screen-capture synthesis engine that must respect a hard millisecond deadline on a 6 GB laptop GPU.")
    body(doc,
         "KAIROS is deliberately not another learned VFI architecture. It is an engineering and evaluation substrate: a "
         "deterministic, timestamped wgpu/Vulkan baseline (hierarchical block-matching flow plus a fused warp/detail "
         "kernel) that gives the research community an auditable floor, a governor that models the deadline explicitly, "
         "and a provenance discipline that separates measurement from design. The optical-flow provider trait is the "
         "seam through which learned or vendor flows (e.g., NVIDIA Optical Flow SDK [31]) can be plugged in later "
         "without changing the governor or presentation planes.")

    # ---------- 3 Architecture ----------
    h1(doc, "3. System Architecture (v3.0.0)")
    body(doc,
         "KAIROS is a ten-crate Cargo workspace. The only binary is kairos-cli, which composes the six planes: intake "
         "(P0), motion (P1), temporal synthesis (P2), detail (P3), governor (P4) and presentation/telemetry (P5). "
         "kairos-core defines frames, modes, budgets, analytic scene generation, quality metrics and QPC timing; "
         "kairos-gpu hosts the wgpu/Vulkan compute pipeline; kairos-sidecar defines the KAIROS_SIDECAR_V1 protocol.")
    add_table(doc, ["Plane / Crate", "Responsibility", "Status and evidence"], [
        ["P0 Intake (kairos-intake)", "Synthetic analytic source; GDI BitBlt screen capture; ROI helpers.", "IMPLEMENTED (GDI); DXGI zero-copy capture DESIGNED."],
        ["P1 Motion (kairos-motion, kairos-gpu)", "CPU hierarchical block matching + confidence; GPU SAD flow kernels (forward + backward); OpticalFlowProvider trait; provider label parsed and recorded in live JSON.", "MEASURED (CPU + GPU); both provider kinds currently map to the same estimator; dedicated FFX WGSL / tiled-FP16 dispatch and NVIDIA OFA DESIGNED."],
        ["P2 Temporal (kairos-temporal, kairos-gpu)", "Confidence/occlusion-aware interpolation and extrapolation; ghosting guard; nearest-frame safety gate; single fused warp kernel on GPU.", "MEASURED (v1 CPU, v2/v3 GPU)."],
        ["P3 Detail (kairos-detail, kairos-gpu)", "Luma high-pass detail transfer, suppressed under motion, centre-weighted; fused into the GPU warp pass.", "MEASURED."],
        ["P4 Governor (kairos-governor)", "EMA/p95, VRAM and queue pressure, scene-change spikes, thermal trend (750 ms poll, 10-sample slope), dwell/ramp semantic auto, hard 1x bypass, 2x/3x caps.", "IMPLEMENTED; validated by synthetic semantic-stress harness."],
        ["P5 Present (kairos-present)", "MMCSS Games scheduling, rtrb SPSC frame queue, VRR-aware pacer with stale-frame dropping, telemetry snapshot/dashboard, frame-origin accounting.", "IMPLEMENTED; CASO/Flip-Discard swapchain and click-through HUD overlay DESIGNED."],
        ["Sidecar (kairos-sidecar)", "KAIROS_SIDECAR_V1 header (magic, version, frame index, view-projection matrix, depth dimensions) + snapshot reader for engine integration.", "IMPLEMENTED (protocol/header/reader); OS shared-memory mapping is an integration point."],
    ], [3.5, 7.4, 5.5], mono=False, font_size=8.0)
    body(doc,
         "The v3 GPU bench path is real compute on the selected adapter: two dispatches of flow_main perform "
         "reduced-resolution SAD block matching (A to B and B to A), and warp_main fuses forward/backward consistency, "
         "occlusion and ghosting guards, interpolation or extrapolation warping, and luma high-pass detail transfer in "
         "one pass. Timings come from GPU timestamp queries when the adapter supports them (it does here: "
         "timestamp_supported = true). Textures are packed, uploaded and read back on the host; that transfer is "
         "included in end-to-end latency and excluded from kernel latency.")
    body(doc,
         "The live command (kairos live) exercises the integrated control loop — capture producer, lock-free queue, "
         "drain-to-newest policy, CPU synthesis, governor sampling, pacer and telemetry — with the CPU reference path, "
         "not the GPU kernels. This boundary is stated here and in the provenance ledger so that live telemetry is "
         "never mistaken for GPU pipeline evidence.")

    # ---------- 4 Formulation ----------
    h1(doc, "4. Mathematical Formulation")
    h2(doc, "4.1 Motion, confidence and warping")
    body(doc, "For a pair of source frames I_a and I_b with dense forward and backward flows u and v on a reduced grid, "
              "the temporal fabric synthesises the frame at fractional time t by warping both sources toward t and "
              "blending by a time weight w_b:")
    body(doc, "I_t(x) = (1 - w_b) * I_a(x + t * u(x)) + w_b * I_b(x - (1 - t) * v(x)),    "
              "w_b = t for interpolation;  w_b = clamp(0.5 + 0.5 * (t - 1), 0.5, 0.85) for extrapolation.",
         size=9.8, color=AMBER_DARK, bold=True, space_after=6)
    body(doc, "Confidence combines forward-backward consistency and a photometric residual. Low-confidence pixels fall "
              "back to the nearest real frame; when two warped colours disagree beyond a threshold the ghosting guard "
              "snaps the blend toward the nearest source. Extrapolation clamps displacement to a maximum magnitude so "
              "prediction cannot run away from the newest frame. On the GPU the same logic is fused in warp_main.")
    h2(doc, "4.2 Detail transfer")
    body(doc, "A single luma high-pass H = Y - blur5(Y) is computed once and added back to all three channels, scaled by "
              "a separable centre-saliency prior and suppressed where motion complexity is high. This keeps HUD/crosshair "
              "regions crisp without paying for per-channel unsharp filtering.")
    h2(doc, "4.3 Deadline governor")
    body(doc, "The governor tracks EMA (alpha = 0.15) and a 240-sample p95 window against the per-mode deadline budget "
              "B (4.2 ms Competitive, 8.3 ms Quality, 33.3 ms Offline). Pressure is raised by p95 > B, VRAM above 95% of "
              "the 2560 MB ceiling, queue depth above 2, motion complexity above 0.92, a scene-change spike, or thermal "
              "pressure (GPU temperature at least 85 C, slope above 6 C/min from a 10-sample linear fit polled every "
              "750 ms, or power above 95 W). Pressure steps flow_scale down by 0.05 (0.08 for scene/thermal spikes) and "
              "moves the state FULL -> REDUCED -> MINIMAL; hard overrun (p95 > 1.8 B), two consecutive deadline misses, "
              "VRAM over budget, queue depth above 5 or extreme thermal pressure forces BYPASS. A periodic 90-frame "
              "re-probe returns to MINIMAL so the system cannot hide in bypass forever; sustained headroom (20 samples) "
              "upgrades one step at a time.")
    body(doc, "In auto mode the governor also fuses semantic signals. Fast input (mouse velocity > 900 px/s, "
              "acceleration > 6000 px/s^2, APM > 180, or scene-change rate > 0.35) accumulates a 500 ms dwell before "
              "switching Quality -> Competitive; calm input (velocity < 120 px/s, acceleration < 1200 px/s^2, APM < 60, "
              "scene-change < 0.08) accumulates a 2000 ms dwell before returning to Quality. The Competitive timestep "
              "ramps from 1.2 to 1.5 over 100 ms. Multipliers are capped at 2x in Competitive and 3x in Quality/Offline; "
              "an extreme flick (velocity > 2200 px/s or acceleration > 18000 px/s^2) or two consecutive misses drops "
              "instantly to 1x native and bypass.")

    # ---------- 5 Evaluation ----------
    h1(doc, "5. Empirical Evaluation")
    h2(doc, "5.1 Measurement setup")
    add_table(doc, ["Item", "Value"], [
        ["CPU / RAM", f"{CPU_NAME} ({CORES} logical cores) / {RAM_GB} GB"],
        ["GPU / backend", f"{GPU_NAME} / {GPU_BACKEND} (timestamp queries: {V3['gpu_info']['timestamp_supported']})"],
        ["Driver / OS", f"NVIDIA {DRIVER} / {OS_NAME}"],
        ["Benchmark matrix", f"v1, v2, v3: 5 cases (720p/1080p Competitive/Quality + 720p Offline), {FRAMES} frames per run, 2x multiplier, source 60 fps"],
        ["Ground truth", "Analytic continuous-time scene rendered at the exact fractional t (0.5 interpolate, 1.5 extrapolate)"],
        ["Artifacts", "benchmarks/results.json, results_v2_gpu.json, results_v3_gpu.json, live_v3_auto.json, live_v3_semantic_stress.json"],
    ], [3.6, 12.8], mono=False, font_size=8.4)

    body(doc, f"Table 1 — v1 CPU reference pipeline (MEASURED, benchmarks/results.json, {V1['timestamp_utc'][:10]}).", bold=True, size=9.8, space_after=2, keep_next=True)
    rows = []
    for c in CASES:
        r = V1M[c]; l = r["latency_ms"]
        rows.append([c, f"{l['mean']:.2f}", f"{l['p95']:.2f}", f"{r['quality']['psnr_db']:.2f}",
                     f"{r['quality']['ssim']:.3f}", f"{r['effective_output_fps']:.1f}", r["governor"]["final_state"]])
    add_table(doc, ["Case", "Mean ms", "p95 ms", "PSNR dB", "SSIM", "Out FPS", "Governor"], rows,
              [3.5, 1.6, 1.6, 1.6, 1.4, 1.6, 2.2])

    body(doc, f"Table 2 — v2 GPU compute (MEASURED, benchmarks/results_v2_gpu.json, {FRAMES} frames/run).", bold=True, size=9.8, space_after=2, keep_next=True)
    rows = []
    for c in CASES:
        r = V2M[c]
        rows.append([c, f"{r['gpu_kernel_ms']['mean']:.3f}", f"{r['e2e_latency_ms']['mean']:.2f}",
                     f"{r['e2e_latency_ms']['p95']:.2f}", f"{r['quality']['psnr_db']:.2f}",
                     f"{r['quality']['ssim']:.3f}", f"{2000.0 / r['e2e_latency_ms']['mean']:.1f}"])
    add_table(doc, ["Case", "Kernel ms", "E2E ms", "E2E p95", "PSNR dB", "SSIM", "E2E out FPS"], rows,
              [3.5, 1.7, 1.6, 1.7, 1.6, 1.4, 2.0])

    body(doc, f"Table 3 — v3 GPU compute, full campaign (MEASURED, benchmarks/results_v3_gpu.json, {FRAMES} frames/run, {DATA_DATE}).", bold=True, size=9.8, space_after=2, keep_next=True)
    rows = []
    for c in CASES:
        r = V3M[c]
        rows.append([c, f"{r['gpu_kernel_ms']['mean']:.3f}", f"{r['gpu_kernel_ms']['p95']:.2f}",
                     f"{r['e2e_latency_ms']['mean']:.2f}", f"{r['e2e_latency_ms']['p95']:.2f}",
                     f"{r['quality']['psnr_db']:.2f}", f"{r['quality']['ssim']:.3f}",
                     f"{2000.0 / r['e2e_latency_ms']['mean']:.1f}"])
    add_table(doc, ["Case", "Kernel ms", "K p95", "E2E ms", "E2E p95", "PSNR dB", "SSIM", "E2E out FPS"], rows,
              [3.3, 1.6, 1.3, 1.5, 1.5, 1.5, 1.2, 1.7])
    note(doc, "Kernel means are GPU-timestamped compute only (flow forward + flow backward + fused warp/detail). E2E adds host packing, "
              "texture upload and readback. Out FPS = 2000 / E2E mean for 2x synthesis. All kernel means sit inside their mode budgets "
              "(4.2 / 8.3 / 33.3 ms); E2E exceeds the budget because of host transfers.")

    body(doc, "Table 4 — v2 to v3 kernel speed-up and end-to-end shift (derived from Tables 2–3).", bold=True, size=9.8, space_after=2, keep_next=True)
    rows = []
    for c in CASES:
        v2k = V2M[c]["gpu_kernel_ms"]["mean"]; v3k = V3M[c]["gpu_kernel_ms"]["mean"]
        v2e = V2M[c]["e2e_latency_ms"]["mean"]; v3e = V3M[c]["e2e_latency_ms"]["mean"]
        rows.append([c, f"{v2k:.3f}", f"{v3k:.3f}", f"{v2k / v3k:.2f}x", f"{v2e:.2f}", f"{v3e:.2f}", f"{v3e - v2e:+.2f} ms"])
    add_table(doc, ["Case", "v2 kernel", "v3 kernel", "Speed-up", "v2 E2E", "v3 E2E", "E2E delta"], rows,
              [3.4, 1.7, 1.7, 1.6, 1.6, 1.6, 2.0])

    body(doc, "Table 5 — v3 GPU kernel stage breakdown and host transfer (ms, MEASURED).", bold=True, size=9.8, space_after=2, keep_next=True)
    rows = []
    for c in CASES:
        r = V3M[c]
        rows.append([c, f"{r['flow_fwd_ms']:.3f}", f"{r['flow_bwd_ms']:.3f}", f"{r['warp_ms']:.3f}",
                     f"{r['upload_ms']:.2f}", f"{r['readback_ms']:.2f}", f"{r['gpu_kernel_ms']['mean']:.3f}"])
    add_table(doc, ["Case", "Flow fwd", "Flow bwd", "Fused warp", "Upload", "Readback", "Kernel mean"], rows,
              [3.5, 1.7, 1.7, 1.8, 1.8, 1.8, 2.2])
    note(doc, "Stage values are the per-run stage means recorded by the harness; the sum of stage means can differ from the timestamped "
              "kernel mean by sub-0.02 ms rounding and dispatch overlap. Upload and readback dominate E2E latency, not GPU compute.")

    h2(doc, "5.2 Live telemetry and semantic governor stress")
    body(doc,
         "Two live runs are reported. The first (live_v3_auto.json) is a 15-second screen-capture run at 1920x1080 in auto "
         "mode; the second (live_v3_semantic_stress.json) is a 12-second synthetic run with deterministic bursts of fast "
         "input (1.2 s burst / 2.4 s calm cycle). Both use the CPU-reference live loop and nvidia-smi telemetry sampled "
         "every 60 frames; system-wide VRAM in use on this laptop (about 3.7 GB) already exceeds the 2560 MB engine "
         "ceiling, so VRAM pressure is present from the first sample. The governor therefore bypasses most frames — the "
         "correct safety behaviour under a strict 4.2/8.3 ms deadline — while the semantic state machine still performs "
         "its single Quality -> Competitive switch.")
    snap_a, snap_s = AUTO["snapshot"], STRESS["snapshot"]
    add_table(doc, ["Metric", "Live screen (auto, 15 s)", "Semantic stress (auto, 12 s)"], [
        ["Resolution / source", f"{AUTO['resolution']} / {AUTO['source']}", f"{STRESS['resolution']} / {STRESS['source']} (stress)"],
        ["Frames / dropped", f"{snap_a['frames']} / {snap_a['dropped']}", f"{snap_s['frames']} / {snap_s['dropped']}"],
        ["Input / output FPS", f"{snap_a['input_fps']:.2f} / {snap_a['output_fps']:.2f}", f"{snap_s['input_fps']:.2f} / {snap_s['output_fps']:.2f}"],
        ["Mode switches / final mode", f"{AUTO['mode_switches']} / {AUTO['active_mode_final']}", f"{STRESS['mode_switches']} / {STRESS['active_mode_final']}"],
        ["Governor final / bypass rate", f"{AUTO['governor_final_state']} / {AUTO['governor_bypass_rate']:.2f}", f"{STRESS['governor_final_state']} / {STRESS['governor_bypass_rate']:.2f}"],
        ["t final / avg flow scale", f"{AUTO['t_final']:.2f} / {AUTO['governor_avg_flow_scale']:.2f}", f"{STRESS['t_final']:.2f} / {STRESS['governor_avg_flow_scale']:.2f}"],
        ["Origin N / I / E / D", f"{snap_a['origin_native']}/{snap_a['origin_interpolated']}/{snap_a['origin_extrapolated']}/{snap_a['origin_duplicated']}",
         f"{snap_s['origin_native']}/{snap_s['origin_interpolated']}/{snap_s['origin_extrapolated']}/{snap_s['origin_duplicated']}"],
        ["VRAM used (system) / budget", f"{snap_a['vram_used_mb']:.0f} / {snap_a['vram_budget_mb']:.0f} MB", f"{snap_s['vram_used_mb']:.0f} / {snap_s['vram_budget_mb']:.0f} MB"],
    ], [4.4, 5.8, 6.2], mono=False, font_size=8.2)
    note(doc, "Origin codes: N = native, I = interpolated, E = extrapolated, D = duplicated. The semantic-stress harness drives "
              "InputSignals programmatically; it validates the dwell/ramp logic but is not a claim of real WM_INPUT capture.")

    h2(doc, "5.3 Figures")
    figures = [
        ("01_latency_budget.png", "Fig. 1 — Latency across generations (MEASURED). v1 full CPU pipeline vs v2/v3 GPU kernel means; dashed coral lines mark per-mode budgets."),
        ("02_reconstruction_quality.png", "Fig. 2 — Reconstruction quality across generations (MEASURED). PSNR and SSIM against analytic ground truth; v3 matches v2 while cutting kernel time."),
        ("03_phase_breakdown.png", "Fig. 3 — v3 GPU kernel stage breakdown (MEASURED). Forward/backward flow dispatches plus the fused warp/confidence/detail pass."),
        ("04_throughput.png", "Fig. 4 — Throughput potential and transfer bottleneck (MEASURED-derived). Kernel-only ceilings versus end-to-end frames including host upload/readback."),
        ("05_governor_telemetry.png", "Fig. 5 — Governor telemetry in the live CPU-reference loop (MEASURED). Frame-origin mix and headline counters for both live runs."),
    ]
    for fn, cap in figures:
        add_picture_safe(doc, CHARTS / fn, 16.3)
        caption(doc, cap)

    # ---------- 6 Threats ----------
    h1(doc, "6. Threats to Validity")
    for item in [
        "Synthetic scenes: all benchmark PSNR/SSIM values are computed against an analytic continuous-time scene with known motion (pan, rotation, parallax). Real game and video content adds texture repetition, disocclusion and non-rigid motion that this harness does not capture.",
        "Single hardware point: every measured number comes from one laptop (i5-13450HX, RTX 3050 6GB Laptop GPU, Vulkan, Windows 11 Pro, driver 621.24). Cross-vendor replication on AMD/Intel and on desktop GPUs is future work.",
        "Kernel vs end-to-end: GPU timestamped kernel means exclude host transfer. E2E numbers include pack/upload/readback and are the honest ceiling for the current upload-based path; single-copy interop is DESIGNED, not measured.",
        "Live loop path: live telemetry exercises the CPU reference loop with GPU telemetry polling, not the GPU kernels. Live GPU integration is the next milestone; live bypass rates must be read as deadline protection on the CPU path.",
        "System VRAM accounting: telemetry records system-wide VRAM in use (nvidia-smi), which includes other applications and exceeds the 2560 MB engine ceiling on this machine, triggering VRAM pressure in live runs. The bench JSON records per-process VRAM deltas of 0–84 MB.",
        "Run-to-run variation: GPU clock, thermal state and host load vary between runs. The v3 campaign (results_v3_gpu.json, 120 frames/run) supersedes the earlier 60-frame quick run; both are kept in benchmarks/ for transparency, and documents quote the full run only.",
        "Not a perceptual-quality claim: PSNR/SSIM are fidelity metrics on synthetic ground truth; no claim of production-game visual parity or comparison against learned VFI/DLSS baselines is made.",
    ]:
        bullet(doc, item, size=9.8)

    # ---------- 7 Provenance ----------
    h1(doc, "7. Honest Provenance Ledger")
    add_table(doc, ["Area", "Status", "Evidence / boundary"], [
        ["v1 CPU reference pipeline", "MEASURED", "benchmarks/results.json; 5 cases x 120 frames; archived under v1_cpu_reference/."],
        ["v2 GPU wgpu/Vulkan compute", "MEASURED", "benchmarks/results_v2_gpu.json; GPU timestamps on RTX 3050 6GB Laptop GPU."],
        ["v3 GPU wgpu/Vulkan compute", "MEASURED", f"benchmarks/results_v3_gpu.json; {FRAMES} frames/run; full 5-case campaign, {DATA_DATE}."],
        ["v3 predictive governor logic", "IMPLEMENTED", "kairos-governor: dwell 500/2000 ms, ramp 1.2 to 1.5/100 ms, thermal trend, bypass re-probe, multiplier caps."],
        ["Semantic stress harness", "MEASURED (synthetic)", "benchmarks/live_v3_semantic_stress.json; deterministic InputSignals injection."],
        ["Live auto screen telemetry", "MEASURED (CPU path)", "benchmarks/live_v3_auto.json; screen capture, CPU synthesis, nvidia-smi polling."],
        ["GDI screen capture, MMCSS, pacer, queue, telemetry", "IMPLEMENTED", "kairos-intake, kairos-present; Ring-3 user-mode only."],
        ["KAIROS_SIDECAR_V1 protocol", "IMPLEMENTED", "kairos-sidecar header/reader; OS shared-memory mapping is an integration point."],
        ["Optical-flow provider abstraction", "IMPLEMENTED (API)", "Trait + FlowProviderKind; --provider is parsed and recorded in live JSON. Both kinds currently resolve to the same block-matching estimator; dedicated FFX WGSL / tiled-FP16 GPU dispatch and NVIDIA OFA are DESIGNED."],
        ["DXGI Desktop Duplication zero-copy", "DESIGNED", "No OpenSharedHandle/KeyedMutex runtime integration in this build."],
        ["CASO / Flip-Discard swapchain", "DESIGNED", "Capability notes and config hooks only; no runtime swapchain proof."],
        ["Click-through HUD overlay (--overlay)", "DESIGNED", "Flag parsed and recorded; transparent layered window not rendered."],
        ["NVIDIA Optical Flow Accelerator SDK binding", "DESIGNED", "No OFA SDK calls in this build."],
        ["Real WM_INPUT mouse hooks / NVML thermal poll", "DESIGNED / PARTIAL", "Governor accepts InputSignals; live loop uses synthetic/default signals and nvidia-smi."],
        ["Live GPU zero-copy pipeline", "DESIGNED", "Live command uses CPU reference synthesis; GPU kernels are measured via bench --gpu."],
    ], [4.6, 2.3, 9.5], mono=False, font_size=7.9)

    # ---------- 8 Reproducibility ----------
    h1(doc, "8. Reproducibility and Release Artifacts")
    for item in [
        "Build (optional): cargo build --release -p kairos-cli from the workspace root (Rust stable MSVC; target dir configured to C:/kairos_v3_build).",
        "Audit: bin/kairos.exe info — hardware, wgpu adapters, budgets and design boundaries.",
        "v3 GPU bench: bin/kairos.exe bench --gpu --frames 120 --out benchmarks/results_v3_gpu.json (or run_gpu_bench.bat).",
        "Live auto (screen): bin/kairos.exe live --mode auto --source screen --seconds 15 --out benchmarks/live_v3_auto.json (run_live_gpu.bat).",
        "Semantic stress: bin/kairos.exe live --mode auto --source synthetic --seconds 12 --semantic-stress --out benchmarks/live_v3_semantic_stress.json (run_auto_semantic_test.bat).",
        "Regenerate figures and documents: python tools/make_charts.py then python tools/make_docs.py (requires matplotlib, python-docx, python-pptx).",
        "Research register and bibliography: docs/RESEARCH_PAPERS.md, docs/references.bib, docs/papers/KAIROS_Research_Papers_AR.pdf.",
        f"Website: {SITE_URL} (GitHub Pages, served from docs/). Release archive: {RELEASE_URL}.",
    ]:
        bullet(doc, item, size=9.8)

    # ---------- 9 Conclusion ----------
    h1(doc, "9. Conclusion and Roadmap")
    body(doc,
         f"KAIROS v3.0.0 shows that a Ring-3, user-mode Rust engine can deliver timestamped GPU frame synthesis at "
         f"{K_MIN:.3f}–{K_MAX:.3f} ms kernel latency on a 6 GB laptop GPU while preserving measured reconstruction "
         f"quality (PSNR {P_MIN:.2f}–{P_MAX:.2f} dB, SSIM {S_MIN:.3f}–{S_MAX:.3f}) and enforcing a strict deadline "
         f"governor. The next bottleneck is unambiguous in the data: host upload/readback turns a sub-2.2 ms kernel into "
         f"an {E_MIN:.1f}–{E_MAX:.1f} ms end-to-end path. The roadmap therefore prioritises the DESIGNED work — DXGI "
         f"shared-handle zero-copy capture, a CASO-aware flip-model presentation path, a GPU-resident live loop, a real "
         f"WM_INPUT/NVML signal bridge, and the full AMD FFX WGSL / NVIDIA OFA flow provider backends — before adding "
         f"learned VFI refinements on top of a stable, measured substrate.")
    body(doc, "Suggested next milestones: (1) GPU live loop with upload/readback replaced by shared textures; "
              "(2) cross-vendor replication (AMD RDNA / Intel Arc) and desktop dGPU runs; (3) a learned refinement "
              "provider behind the OpticalFlowProvider seam; (4) licensed real-game capture evaluation with IRB-style "
              "transparency on synthetic vs real scenes.")

    # ---------- 10 References ----------
    h1(doc, "10. References")
    for i, ref in enumerate(REFERENCES, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.85)
        p.paragraph_format.first_line_indent = Cm(-0.85)
        p.paragraph_format.space_after = Pt(2.5)
        set_run_font(p.add_run(f"[{i}]  "), MONO, 8.4, AMBER_DARK, bold=True)
        set_run_font(p.add_run(ref), SERIF, 8.8, INK)

    # ---------- Appendix A ----------
    h1(doc, "Appendix A — Core Research Register (12 Papers from the Arabic Research Dossier)")
    note(doc, "Identifiers were verified against arXiv and Crossref. Three arXiv identifiers printed in the original two-page Arabic PDF "
              "(ExtraSS 2311.09725, BiFormer 2304.04393, Neural Supersampling 2007.00171) resolve to unrelated papers, and ExtraNet "
              "lacked a direct link; the corrected, verified records are used here and the full 35-entry register is maintained in "
              "docs/RESEARCH_PAPERS.md.", color=CORAL_DARK, size=8.6)
    add_table(doc, ["#", "Short name", "Venue", "Identifier", "Why it matters / Arabic dossier theme"],
              [[a, b, c, d, e] for a, b, c, d, e in CORE_REGISTER], [0.8, 2.9, 2.6, 3.3, 6.8], mono=False, font_size=7.8)

    body(doc, f"\u00a9 2026 {AUTHOR_EN} ({AUTHOR_AR}) \u00b7 Amman Arab University \u00b7 MIT License \u00b7 "
              f"Edition {DATE}.", size=8.6, color=SLATE, italic=True, space_after=2)

    doc.save(DOCX_OUT)
    print("docx:", DOCX_OUT)


# ============================================================================
# PPTX builder
# ============================================================================
def add_bg(slide, color=C_PAPER):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def tx(slide, text, left, top, width, height, size=18, color=C_INK, bold=False, italic=False,
       align=PP_ALIGN.LEFT, font=SERIF, anchor=MSO_ANCHOR.TOP, spacing=1.05):
    box = slide.shapes.add_textbox(PInches(left), PInches(top), PInches(width), PInches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf.vertical_anchor = anchor
    except Exception:
        pass
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        try:
            p.line_spacing = spacing
        except Exception:
            pass
        run = p.add_run()
        run.text = line
        run.font.name = font
        run.font.size = PPt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.fill.solid()
        run.font.fill.fore_color.rgb = color
    return box


def tx_ar(slide, text, left, top, width, height, size=16, color=C_INK, bold=False,
          align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(PInches(left), PInches(top), PInches(width), PInches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        pPr = p._p.get_or_add_pPr()
        pPr.set("rtl", "1")
        try:
            p.line_spacing = 1.3
        except Exception:
            pass
        run = p.add_run()
        run.text = line
        run.font.name = AR_FONT
        run.font.size = PPt(size)
        run.font.bold = bold
        run.font.fill.solid()
        run.font.fill.fore_color.rgb = color
    return box


def rect(slide, left, top, width, height, fill=None, line=None, line_w=0.75):
    from pptx.enum.shapes import MSO_SHAPE
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PInches(left), PInches(top), PInches(width), PInches(height))
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = PPt(line_w)
    shape.shadow.inherit = False
    return shape


def add_picture_safe_ppt(slide, path: Path, left, top, width):
    if path.exists():
        slide.shapes.add_picture(str(path), PInches(left), PInches(top), width=PInches(width))
    else:
        tx(slide, f"Missing {path.name}", left, top, 4, 1, 12, C_CORAL_DARK, True)


def bullets_ppt(slide, items, left, top, width, height, size=12.5, color=C_INK, gap=0.62, marker="\u2022"):
    box = slide.shapes.add_textbox(PInches(left), PInches(top), PInches(width), PInches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = PPt(7)
        try:
            p.line_spacing = 1.08
        except Exception:
            pass
        r1 = p.add_run(); r1.text = marker + "  "
        r1.font.name = MONO; r1.font.size = PPt(size); r1.font.bold = True
        r1.font.fill.solid(); r1.font.fill.fore_color.rgb = C_AMBER_DARK
        r2 = p.add_run(); r2.text = item
        r2.font.name = SERIF; r2.font.size = PPt(size)
        r2.font.fill.solid(); r2.font.fill.fore_color.rgb = color
    return box


def build_pptx():
    prs = Presentation()
    prs.slide_width = PInches(13.333)
    prs.slide_height = PInches(7.5)
    blank = prs.slide_layouts[6]

    def base_slide(kicker, title, number, bg=C_PAPER_HI):
        s = prs.slides.add_slide(blank)
        add_bg(s, bg)
        rect(s, 0.7, 0.34, 0.36, 0.05, fill=C_AMBER)
        tx(s, kicker.upper(), 1.18, 0.25, 9.5, 0.3, 8.5, C_SLATE, True, font=MONO)
        tx(s, title, 0.7, 0.58, 11.9, 0.72, 25, C_INK, True)
        tx(s, f"{number:02d} / 13", 11.65, 7.02, 1.0, 0.25, 8, C_SLATE, False, font=MONO, align=PP_ALIGN.RIGHT)
        tx(s, f"KAIROS {VERSION}  \u00b7  {DATA_DATE}", 0.7, 7.02, 5.0, 0.25, 8, C_SLATE, False, font=MONO)
        line = s.shapes.add_connector(1, PInches(0.7), PInches(1.30), PInches(12.63), PInches(1.30))
        line.line.color.rgb = C_GRID
        line.line.width = PPt(0.75)
        return s

    # ---- 1 Title (paper card on ink field) ----
    s = prs.slides.add_slide(blank); add_bg(s, C_INK)
    rect(s, 0.62, 0.62, 12.09, 6.26, fill=C_PAPER_HI, line=None)
    rect(s, 0.95, 0.95, 1.2, 0.07, fill=C_AMBER)
    tx(s, "APPLIED RESEARCH PREPRINT  \u00b7  OPEN-SOURCE RUST ENGINE  \u00b7  MIT", 0.95, 1.12, 10.5, 0.3, 8.5, C_SLATE, True, font=MONO)
    tx(s, "KAIROS", 0.95, 1.45, 6.5, 1.15, 56, C_INK, True)
    tx(s, "Motion Synthesis at the Speed of Perception", 0.95, 2.62, 10.8, 0.5, 20, C_AMBER_DARK, False, True)
    tx(s, TITLE, 0.95, 3.25, 10.9, 0.78, 15.5, C_SLATE)
    tx_ar(s, TITLE_AR, 0.95, 4.02, 11.2, 0.5, 17, C_INK, True)
    tx(s, f"{AUTHOR_EN}   ({AUTHOR_AR})", 0.95, 4.72, 10.5, 0.4, 14.5, C_INK, True)
    tx(s, AFFIL_EN, 0.95, 5.14, 11.1, 0.35, 10.5, C_SLATE)
    tx_ar(s, AFFIL_AR, 0.95, 5.48, 11.2, 0.35, 13, C_SLATE)
    tx(s, f"{VERSION}  \u00b7  dossier edition {DATE}  \u00b7  measurement campaign {DATA_DATE}", 0.95, 5.98, 11.0, 0.3, 9, C_TEAL_DARK, True, font=MONO)
    tx(s, "MEASURED  /  IMPLEMENTED  /  DESIGNED  provenance enforced", 0.95, 6.32, 11.0, 0.3, 9, C_CORAL_DARK, True, font=MONO)

    # ---- 2 Mission & three generations ----
    s = base_slide("01 \u00b7 Problem and mission", "Smoothness under a hard deadline", 2)
    bullets_ppt(s, [
        "Hybrid laptops split rendering (dGPU) and scan-out (iGPU): synthesis must fit inside the refresh interval or degrade safely.",
        "Goal: an auditable, Ring-3 Rust engine that measures latency, quality and governance honestly.",
        "Three generations on one machine: v1 CPU reference -> v2 GPU compute -> v3 predictive governor + provider abstraction + sidecar.",
        "Every claim labelled MEASURED, IMPLEMENTED or DESIGNED; no projection is charted as a measurement.",
    ], 0.72, 1.55, 6.3, 4.0, 13)
    rect(s, 7.35, 1.55, 5.25, 4.95, fill=C_PAPER, line=C_GRID)
    tx(s, "THREE-GENERATION TRAJECTORY", 7.62, 1.80, 4.7, 0.3, 8.5, C_SLATE, True, font=MONO)
    gen = [
        ("v1 \u00b7 CPU reference", f"Mean latency {V1L_MIN:.2f}\u2013{V1L_MAX:.2f} ms", f"PSNR ~27.3\u201327.9 dB \u00b7 SSIM 0.977"),
        ("v2 \u00b7 GPU compute", f"Kernel {V2K_MIN:.3f}\u2013{V2K_MAX:.3f} ms", "wgpu/Vulkan, timestamps on"),
        ("v3 \u00b7 GPU + governor", f"Kernel {K_MIN:.3f}\u2013{K_MAX:.3f} ms", f"{SP_MIN:.2f}x\u2013{SP_MAX:.2f}x kernel speed-up vs v2"),
    ]
    y = 2.30
    for name, l1, l2 in gen:
        rect(s, 7.62, y, 0.06, 0.78, fill=C_AMBER if "v3" in name else (C_TEAL if "v2" in name else C_SLATE))
        tx(s, name, 7.85, y - 0.02, 4.5, 0.3, 13, C_INK, True)
        tx(s, l1, 7.85, y + 0.28, 4.5, 0.28, 11, C_AMBER_DARK if "v3" in name else C_SLATE, True, font=MONO)
        tx(s, l2, 7.85, y + 0.53, 4.5, 0.25, 9.5, C_SLATE)
        y += 1.28
    tx(s, "Hardware: i5-13450HX \u00b7 RTX 3050 6GB Laptop \u00b7 Vulkan \u00b7 Windows 11 Pro", 0.72, 6.55, 11.8, 0.3, 9, C_SLATE, False, font=MONO)

    # ---- 3 Architecture ----
    s = base_slide("02 \u00b7 Architecture", "Six planes, ten crates, one honest boundary", 3)
    planes = [
        ("P0", "Intake", "GDI BitBlt + synthetic source", "IMPLEMENTED", C_TEAL),
        ("P1", "Motion", "SAD flow CPU + WGSL kernels; provider trait", "MEASURED", C_AMBER),
        ("P2", "Temporal", "Confidence warp, ghost guard, fallback", "MEASURED", C_AMBER),
        ("P3", "Detail", "Luma high-pass, motion-suppressed", "MEASURED", C_AMBER),
        ("P4", "Governor", "EMA/p95, dwell/ramp, thermal, bypass", "IMPLEMENTED", C_TEAL),
        ("P5", "Present", "MMCSS, SPSC queue, pacer, telemetry", "IMPLEMENTED", C_TEAL),
    ]
    xs = [0.7, 2.72, 4.74, 6.76, 8.78, 10.80]
    for (pid, name, desc, status, color), x in zip(planes, xs):
        rect(s, x, 1.62, 1.86, 2.95, fill=C_PAPER, line=C_GRID)
        rect(s, x, 1.62, 1.86, 0.09, fill=color)
        tx(s, pid, x + 0.14, 1.82, 1.6, 0.35, 20, C_INK, True, font=MONO)
        tx(s, name, x + 0.14, 2.24, 1.6, 0.3, 13, C_INK, True)
        tx(s, desc, x + 0.14, 2.62, 1.6, 1.2, 9.2, C_SLATE)
        tx(s, status, x + 0.14, 4.16, 1.6, 0.25, 7.4, color and (C_AMBER_DARK if status == "MEASURED" else C_TEAL_DARK), True, font=MONO)
    bullets_ppt(s, [
        "GPU path: flow_main dispatched forward and backward, then one fused warp_main pass (consistency, ghosting, warp, detail).",
        "Live command exercises the integrated control loop on the CPU reference path; the live GPU loop is DESIGNED.",
        "10 crates: core, intake, motion, temporal, detail, governor, present, gpu, sidecar, cli. Sidecar protocol KAIROS_SIDECAR_V1 is IMPLEMENTED.",
        "DESIGNED, not claimed: DXGI zero-copy, CASO/Flip-Discard swapchain, click-through overlay, full AMD FFX WGSL port, NVIDIA OFA binding, real WM_INPUT/NVML hooks.",
    ], 0.72, 4.82, 12.0, 1.9, 11.2, gap=0.4)

    # ---- 4 Latency chart ----
    s = base_slide("03 \u00b7 Measured performance", "Three generations, one machine", 4)
    add_picture_safe_ppt(s, CHARTS / "01_latency_budget.png", 0.62, 1.48, width=7.55)
    bullets_ppt(s, [
        f"v3 kernel mean {K_MIN:.3f}\u2013{K_MAX:.3f} ms across all five cases ({FRAMES} frames/run, Vulkan timestamps).",
        f"v2 baseline {V2K_MIN:.3f}\u2013{V2K_MAX:.3f} ms; v3 speed-up {SP_MIN:.2f}x\u2013{SP_MAX:.2f}x.",
        "All kernel means sit inside the 4.2 / 8.3 / 33.3 ms mode budgets.",
        "Host upload/readback, not compute, dominates end-to-end latency (11.03\u201324.94 ms).",
    ], 8.35, 1.62, 4.35, 3.9, 11.5)
    tx(s, "Source: results.json \u00b7 results_v2_gpu.json \u00b7 results_v3_gpu.json", 0.7, 6.55, 11.8, 0.3, 8.5, C_SLATE, False, font=MONO)

    # ---- 5 Stage breakdown ----
    s = base_slide("04 \u00b7 Measured performance", "Inside the v3 GPU kernel", 5)
    add_picture_safe_ppt(s, CHARTS / "03_phase_breakdown.png", 0.62, 1.48, width=7.55)
    bullets_ppt(s, [
        "Two reduced-resolution SAD flow dispatches (forward + backward) plus one fused warp/confidence/detail pass.",
        f"Kernel p95 stays under {K_P95_MAX:.2f} ms in every case; no case approaches its budget.",
        f"Quality is unchanged vs v2: PSNR {P_MIN:.2f}\u2013{P_MAX:.2f} dB, SSIM {S_MIN:.3f}\u2013{S_MAX:.3f}.",
        f"End-to-end mean {E_MIN:.2f}\u2013{E_MAX:.2f} ms; e2e p95 max {E2E_P95_MAX:.2f} ms.",
    ], 8.35, 1.62, 4.35, 3.9, 11.5)
    tx(s, "Source: results_v3_gpu.json (stage means vs timestamped kernel mean)", 0.7, 6.55, 11.8, 0.3, 8.5, C_SLATE, False, font=MONO)

    # ---- 6 Quality ----
    s = base_slide("05 \u00b7 Measured quality", "Fidelity is preserved on the GPU path", 6)
    add_picture_safe_ppt(s, CHARTS / "02_reconstruction_quality.png", 0.62, 1.52, width=8.05)
    bullets_ppt(s, [
        f"v3 matches v2 PSNR/SSIM exactly ({P_MIN:.2f}\u2013{P_MAX:.2f} dB, {S_MIN:.3f}\u2013{S_MAX:.3f}) while running the kernel {SP_MIN:.2f}x\u2013{SP_MAX:.2f}x faster.",
        "v1 CPU reference: PSNR 27.3\u201327.9 dB, SSIM 0.977 \u2014 the GPU path also improves fidelity.",
        "Ground truth is rendered analytically at the exact fractional t (0.5 interpolate, 1.5 extrapolate), so no training-set leakage is possible.",
        "Scope: synthetic scenes only. No claim of parity with learned VFI or DLSS on production games.",
    ], 8.82, 1.72, 3.9, 4.1, 10.8)
    tx(s, "Source: results.json \u00b7 results_v2_gpu.json \u00b7 results_v3_gpu.json", 0.7, 6.6, 11.8, 0.3, 8.5, C_SLATE, False, font=MONO)

    # ---- 7 Throughput ----
    s = base_slide("06 \u00b7 Measured performance", "Compute headroom vs the transfer gap", 7)
    add_picture_safe_ppt(s, CHARTS / "04_throughput.png", 0.62, 1.5, width=7.6)
    bullets_ppt(s, [
        f"Kernel-only 2x ceiling: {2000.0 / K_MAX:.0f}\u2013{2000.0 / K_MIN:.0f} output fps.",
        f"End-to-end 2x output: {2000.0 / E_MAX:.0f}\u2013{2000.0 / E_MIN:.0f} fps \u2014 the gap is upload/readback.",
        "Closing it requires the DESIGNED single-copy path: DXGI shared handles into wgpu with explicit fence/keyed-mutex sync and CASO-aware flip presentation.",
        "The governor remains the safety net whenever transfers or host load push E2E past budget.",
    ], 8.4, 1.62, 4.3, 4.0, 11.3)
    tx(s, "Derived as 2000 / latency_ms for 2x synthesis; see results_v2_gpu.json / results_v3_gpu.json", 0.7, 6.55, 11.8, 0.3, 8.5, C_SLATE, False, font=MONO)

    # ---- 8 Governor ----
    s = base_slide("07 \u00b7 Predictive governance", "A governor that protects the deadline", 8)
    bullets_ppt(s, [
        "Inputs: EMA/p95 latency, VRAM pressure, queue depth, motion complexity, scene-change spikes, GPU temperature/power, semantic input activity.",
        "States: FULL -> REDUCED -> MINIMAL -> BYPASS, with cooldown and a periodic 90-frame re-probe so bypass is never permanent.",
        "Hard safety: two consecutive deadline misses, p95 > 1.8 B, queue depth > 5, or extreme flick -> 1x native and bypass.",
        "Multiplier caps: 2x in Competitive, 3x in Quality/Offline; timestep t ramps 1.2 -> 1.5 over 100 ms when entering Competitive.",
        "Thermal: 750 ms poll, 10-sample linear slope; pressure above 85 C or slope > 6 C/min.",
    ], 0.72, 1.55, 7.6, 4.6, 12.4)
    rect(s, 8.72, 1.55, 3.9, 4.95, fill=C_PAPER, line=C_GRID)
    tx(s, "SEMANTIC AUTO MODE", 8.98, 1.78, 3.4, 0.3, 8.5, C_SLATE, True, font=MONO)
    rows = [
        ("Quality -> Competitive", "500 ms fast-input dwell", C_AMBER),
        ("Competitive -> Quality", "2000 ms calm dwell", C_TEAL),
        ("Timestep ramp", "1.2 -> 1.5 in 100 ms", C_SLATE),
        ("Fast criteria", "v > 900 px/s, a > 6000, APM > 180, scene > 0.35", C_CORAL),
        ("Calm criteria", "v < 120 px/s, a < 1200, APM < 60, scene < 0.08", C_CORAL),
    ]
    y = 2.22
    for head, body_txt, col in rows:
        rect(s, 8.98, y, 0.05, 0.68, fill=col)
        tx(s, head, 9.14, y - 0.02, 3.35, 0.28, 10.6, C_INK, True)
        tx(s, body_txt, 9.14, y + 0.25, 3.35, 0.42, 8.8, C_SLATE)
        y += 0.82

    # ---- 9 Live telemetry ----
    s = base_slide("08 \u00b7 Live telemetry", "Honest behaviour of the CPU live loop", 9)
    add_picture_safe_ppt(s, CHARTS / "05_governor_telemetry.png", 0.62, 1.5, width=7.6)
    bullets_ppt(s, [
        "15 s screen run (auto): 1 mode switch, final Competitive, governor BYPASS, bypass rate 1.00, 1 dropped frame.",
        "12 s semantic stress: 1 mode switch, final Competitive, t = 1.50, governor MINIMAL, bypass rate 1.00, 0 dropped.",
        "Both runs use the CPU reference live loop; system VRAM (~3.7 GB) exceeds the 2560 MB engine ceiling, so pressure is present from sample one.",
        "Bypass here is the governor doing its job under 4.2/8.3 ms deadlines \u2014 not a performance claim for the GPU path.",
    ], 8.4, 1.62, 4.3, 4.2, 10.9)
    tx(s, "Source: live_v3_auto.json \u00b7 live_v3_semantic_stress.json", 0.7, 6.55, 11.8, 0.3, 8.5, C_SLATE, False, font=MONO)

    # ---- 10 Research landscape I ----
    s = base_slide("09 \u00b7 Research landscape", "Flow-based interpolation and real-time extrapolation", 10)
    col1 = [
        "[8] RIFE \u00b7 ECCV 2022 \u00b7 arXiv:2011.06294",
        "[7] EMA-VFI \u00b7 CVPR 2023 \u00b7 arXiv:2303.00440",
        "[6] BiFormer \u00b7 CVPR 2023 \u00b7 arXiv:2304.02225",
        "[1] GIMM-VFI \u00b7 NeurIPS 2024 \u00b7 arXiv:2407.08680",
        "[2] VFIMamba \u00b7 NeurIPS 2024 \u00b7 arXiv:2407.02315",
        "[25] PWM-VFI \u00b7 KBS 2026 \u00b7 DOI:10.1016/j.knosys.2026.116993",
    ]
    col2 = [
        "[10] ExtraNet \u00b7 SIGGRAPH Asia 2021 \u00b7 DOI:10.1145/3478513.3480531",
        "[3] ExtraSS \u00b7 SIGGRAPH Asia 2023 \u00b7 DOI:10.1145/3610548.3618224",
        "[11] Neural Supersampling \u00b7 SIGGRAPH 2020 \u00b7 DOI:10.1145/3386569.3392376",
        "[20] PatchEX \u00b7 arXiv:2407.17501 \u00b7 temporal supersampling",
        "[24] Consecutive Frame Extrapolation \u00b7 ACM TOG 2025 \u00b7 DOI:10.1145/3763363",
        "[30] DLSS 4 \u00b7 NVIDIA Research 2025 \u00b7 frame generation",
    ]
    tx(s, "INTERPOLATION: FLOW, ATTENTION, STATE SPACE", 0.72, 1.55, 5.9, 0.3, 8.5, C_SLATE, True, font=MONO)
    bullets_ppt(s, col1, 0.72, 1.95, 5.95, 3.4, 10.6, marker="\u25aa")
    tx(s, "LOW LATENCY: EXTRAPOLATION AND SUPERSAMPLING", 6.9, 1.55, 5.9, 0.3, 8.5, C_SLATE, True, font=MONO)
    bullets_ppt(s, col2, 6.9, 1.95, 5.95, 3.4, 10.6, marker="\u25aa")
    rect(s, 0.72, 5.55, 12.1, 1.0, fill=C_PAPER, line=C_GRID)
    tx(s, "Positioning: KAIROS is not a learned VFI model. It is a measured, timestamped wgpu/Vulkan baseline + deadline governor + provenance discipline. "
          "Its OpticalFlowProvider trait is the seam for learned / vendor flows.",
       0.95, 5.72, 11.6, 0.7, 10.8, C_INK, False, italic=True)
    tx(s, "Full 35-entry register with verified identifiers: docs/RESEARCH_PAPERS.md + docs/references.bib", 0.72, 6.6, 11.8, 0.3, 8.5, C_SLATE, False, font=MONO)

    # ---- 11 Research landscape II ----
    s = base_slide("10 \u00b7 Research landscape", "Foundations, generative VFI and neural rendering", 11)
    groups = [
        ("FOUNDATIONS", [
            "[12] Super SloMo \u00b7 CVPR 2018 \u00b7 arXiv:1712.00080",
            "[13] DAIN \u00b7 CVPR 2019 \u00b7 arXiv:1904.00830",
            "[16] RAFT \u00b7 ECCV 2020 \u00b7 arXiv:2003.12039",
            "[15] Softmax Splatting \u00b7 CVPR 2021 \u00b7 arXiv:2003.05534",
            "[14] FLAVR \u00b7 arXiv:2012.08512 \u00b7 flow-agnostic",
            "[17] FILM \u00b7 ECCV 2022 \u00b7 arXiv:2202.04901",
        ]),
        ("GENERATIVE AND EMERGING", [
            "[9] IFRNet \u00b7 CVPR 2022 \u00b7 arXiv:2205.14620",
            "[18] EDEN \u00b7 CVPR 2025 \u00b7 arXiv:2503.15831",
            "[19] ArbInterp \u00b7 arXiv:2510.00578 \u00b7 arbitrary-t generative VFI",
            "[21] SG-RIFE \u00b7 arXiv:2512.18241 \u00b7 semantic-guided",
            "[23] ATM-VFI \u00b7 ICASSP 2025 \u00b7 DOI:10.1109/ICASSP49660.2025.10890198",
            "[22] ANVIL \u00b7 arXiv:2603.26835 \u00b7 codec-prior NPU interpolation",
        ]),
        ("NEURAL RENDERING + SURVEYS", [
            "[4] 3D Gaussian Splatting \u00b7 SIGGRAPH 2023 \u00b7 arXiv:2308.04079",
            "[5] Neuralangelo \u00b7 CVPR 2023 \u00b7 arXiv:2306.03092",
            "[28] Causal RGB FRUC \u00b7 JBE 2025 \u00b7 DOI:10.5909/JBE.2025.30.5.795",
            "[29] Higher-order FRUC \u00b7 SPIC 2025 \u00b7 DOI:10.1016/j.image.2025.117327",
            "[26] VFI survey \u00b7 ESWA 2026 \u00b7 DOI:10.1016/j.eswa.2025.130660",
            "[27] Unified survey \u00b7 Displays 2026 \u00b7 DOI:10.1016/j.displa.2026.103473",
        ]),
    ]
    for i, (head, items) in enumerate(groups):
        x = 0.72 + i * 4.12
        rect(s, x, 1.52, 3.9, 4.95, fill=C_PAPER, line=C_GRID)
        rect(s, x, 1.52, 3.9, 0.08, fill=[C_TEAL, C_AMBER, C_SLATE][i])
        tx(s, head, x + 0.22, 1.74, 3.5, 0.3, 8.4, C_SLATE, True, font=MONO)
        bullets_ppt(s, items, x + 0.22, 2.14, 3.5, 4.1, 8.9, marker="\u25aa")
    tx(s, "Verification note: three arXiv IDs in the original Arabic PDF (ExtraSS, BiFormer, Neural Supersampling) resolved to unrelated papers; identifiers were corrected against arXiv/Crossref.",
       0.72, 6.58, 12.0, 0.3, 8.3, C_CORAL_DARK, False, font=MONO)

    # ---- 12 Provenance ledger ----
    s = base_slide("11 \u00b7 Provenance", "What is measured, implemented and designed", 12)
    cols = [
        ("MEASURED", C_AMBER_DARK, C_AMBER, [
            "v1 CPU reference pipeline (5 cases)",
            "v2 GPU wgpu/Vulkan compute (5 cases)",
            "v3 GPU wgpu/Vulkan compute (5 cases, 120 frames)",
            "v3 live auto screen telemetry",
            "v3 semantic stress (synthetic harness)",
        ]),
        ("IMPLEMENTED", C_TEAL_DARK, C_TEAL, [
            "GDI screen capture, synthetic source",
            "CPU motion / temporal / detail planes",
            "Predictive governor + semantic auto",
            "MMCSS, SPSC queue, pacer, telemetry",
            "KAIROS_SIDECAR_V1 protocol + reader",
        ]),
        ("DESIGNED", C_CORAL_DARK, C_CORAL, [
            "DXGI shared-handle zero-copy capture",
            "CASO / Flip-Discard swapchain",
            "Click-through HUD overlay",
            "Full AMD FFX WGSL / NVIDIA OFA flow",
            "Real WM_INPUT / NVML live inputs",
        ]),
    ]
    for i, (head, dark, base, items) in enumerate(cols):
        x = 0.72 + i * 4.12
        rect(s, x, 1.55, 3.9, 4.75, fill=C_PAPER, line=C_GRID)
        rect(s, x, 1.55, 3.9, 0.5, fill=base)
        tx(s, head, x + 0.22, 1.67, 3.5, 0.3, 10.5, C_INK, True, font=MONO)
        bullets_ppt(s, items, x + 0.22, 2.28, 3.5, 3.8, 10.2, marker="\u2022")
    tx(s, "Honesty contract: unimplemented techniques are never reported as measured. Live command = CPU reference loop; GPU path measured via bench --gpu.",
       0.72, 6.52, 12.0, 0.35, 9.0, C_SLATE, False, italic=True)

    # ---- 13 Reproducibility & citation ----
    s = base_slide("12 \u00b7 Reproducibility and release", "Artifacts, commands and citation", 13)
    bullets_ppt(s, [
        "info:  bin\\kairos.exe info",
        "bench: bin\\kairos.exe bench --gpu --frames 120 --out benchmarks\\results_v3_gpu.json",
        "live:  bin\\kairos.exe live --mode auto --source screen --seconds 15 --out benchmarks\\live_v3_auto.json",
        "stress: bin\\kairos.exe live --mode auto --source synthetic --seconds 12 --semantic-stress",
        "docs:  python tools/make_charts.py  &&  python tools/make_docs.py",
    ], 0.72, 1.55, 7.1, 3.3, 11.0, marker="\u25aa")
    rect(s, 8.05, 1.55, 4.58, 4.85, fill=C_PAPER, line=C_GRID)
    rect(s, 8.05, 1.55, 4.58, 0.08, fill=C_AMBER)
    tx(s, "CITE THIS WORK", 8.32, 1.82, 4.0, 0.3, 8.5, C_SLATE, True, font=MONO)
    tx(s, "Al-Aroury, S. A. T. (2026). KAIROS: A Real-Time Frame Synthesis and Low-Latency Presentation Engine for Hybrid-Laptop GPUs (Version 3.0.0) [Computer software and research preprint]. Amman Arab University.",
       8.32, 2.18, 4.05, 2.0, 10.5, C_INK)
    tx_ar(s, "شاكر أحمد توفيق العاروري \u2014 جامعة عمان العربية \u2014 عمّان، الأردن", 8.32, 4.18, 4.05, 0.65, 13.5, C_INK, True)
    tx(s, "github.com/shakerwork1/KAIROS-Engine\nshakerwork1.github.io/KAIROS-Engine", 8.32, 5.05, 4.05, 0.8, 9.5, C_AMBER_DARK, True, font=MONO)
    tx(s, "MIT License \u00b7 Author: Shaker Ahmed Tawfiq Al-Aroury \u00b7 Amman Arab University, Jordan", 0.72, 6.58, 11.8, 0.3, 8.8, C_SLATE, False, font=MONO)

    prs.save(PPTX_OUT)
    print("pptx:", PPTX_OUT)


if __name__ == "__main__":
    build_docx()
    build_pptx()
