# KAIROS — Design System

> Visual identity for the research dossier, slide deck, and benchmark figures.
> Direction: **Instrument-panel editorial** — a technical research journal fused
> with the calm readouts of a piece of lab equipment. Warm paper, ink text, and a
> single signal accent. No generic SaaS gradients, no default chart themes.

## 1. Conceptual stance
KAIROS is about *the space between frames* — latency, prediction, and the
perception of motion. The visual language therefore treats time as a physical
material: measured, ruled, and annotated like a lab notebook. Figures look like
instrument traces printed on warm stock, not like dashboards.

## 2. Color tokens (CSS variables)
```css
:root {
  --ink:        #14171A; /* primary text, rules */
  --paper:      #F4EFE6; /* page / figure background (warm stock) */
  --paper-hi:   #FBF8F1; /* raised cards on paper */
  --amber:      #E8A33D; /* primary signal accent (measured) */
  --teal:       #3FB6A8; /* secondary accent (implemented) */
  --coral:      #E4572E; /* alert / over-budget / designed-model flag */
  --slate:      #5C6670; /* secondary text, captions */
  --grid:       #CFC6B8; /* hairlines, grid */
  --ink-soft:   #2A2F34; /* headline on dark slides */
}
```
Semantic mapping:
- **Amber** = MEASURED quantities (latency, PSNR, throughput).
- **Teal** = IMPLEMENTED systems (governor, telemetry, capture, probe).
- **Coral** = DESIGNED / projected model, and "over budget" states.
- **Slate** = captions, axes, secondary labels.

## 3. Typography
- **Display / headings:** Georgia (editorial serif, humanist, present everywhere).
- **Narrative body:** Georgia; generous leading (1.5) for report prose.
- **Numeric / labels / code:** Consolas (monospace readouts; all metrics).
- **Slide kicker / eyebrow:** Consolas, uppercase, letter-spaced +160.
- **Fallbacks:** Cambria → DejaVu Serif for serif; DejaVu Sans Mono for mono.
- **Forbidden:** Inter, Roboto, Arial, Helvetica, system-ui as *primary* faces.

Type scale (docx / pptx points):
| Role        | Size | Weight | Tracking |
|-------------|------|--------|----------|
| Deck title  | 44   | 700    | -10      |
| Section H1  | 20   | 700    | 0        |
| H2          | 14   | 700    | 0        |
| Body        | 11   | 400    | 0        |
| Caption     | 8.5  | 400    | 0        |
| Kicker/mono | 8.5  | 600    | +160     |

## 4. Layout & spacing
- 8-pt spatial grid; page margins 20 mm; figure captions in slate, 8.5 pt.
- Rules: 0.75 pt hairline in `--grid`; section headers get a 2 pt `--amber` top rule.
- Charts: no top/right spines; horizontal gridlines only; bars have a thin ink edge.
- Generous whitespace; figures breathe. One idea per slide.

## 5. Chart grammar
- Background paper, ink axes, amber primary series, teal secondary, coral flags.
- Numeric tick labels in Consolas; title in Georgia bold; caption + provenance line
  beneath every figure.
- Every performance figure carries a **provenance stamp**: `MEASURED`, `IMPLEMENTED`,
  or `DESIGNED MODEL` so no reader can confuse a projection for a measurement.

## 6. Motion / deck
- Slides use paper cards on an ink (#14171A) field for contrast; content stays on
  paper so it reads like plates extracted from the dossier.
- One accent per slide; never two competing signals.

## 7. Accessibility
- Ink-on-paper contrast ≈ 13:1; amber-on-ink used only for large numerals.
- Charts rely on position + labels, never color alone.
- Fonts are metric-safe and available offline on Windows.

## 8. Provenance ledger (recurring device)
A three-state honesty key used across docs and figures:

| State       | Meaning                                                        |
|-------------|----------------------------------------------------------------|
| MEASURED    | Produced by this build on this machine, reproducible.          |
| IMPLEMENTED | Real code paths verified at runtime (probe, capture, governor).|
| DESIGNED    | Architecture/performance model; not executed on GPU here.       |

## 9. Web edition — the KAIROS research site

The GitHub Pages research site (`docs/index.html`, served at
`https://shakerwork1.github.io/KAIROS-Engine/`) extends the same
**instrument-panel editorial** language from paper to screen. It reads as a lab
plate pulled from the dossier: warm stock, ruled hairlines, monospaced readouts,
and one signal accent at a time. Bilingual Arabic (RTL, default) / English (LTR).

### 9.1 Typography (Google Fonts)
| Role | Latin face | Arabic face | Fallback |
|---|---|---|---|
| Display / headings | **Fraunces** (variable optical serif, 400–700, soft/wonky axes at 0) | **IBM Plex Sans Arabic** 600–700 | Georgia, serif |
| Narrative / UI | **IBM Plex Sans** 400–600 | **IBM Plex Sans Arabic** 400–500 | "Segoe UI", sans-serif |
| Numeric / kicker / code | **IBM Plex Mono** 400–600 | **IBM Plex Sans Arabic** for Arabic text inside mono slots | Consolas, monospace |

Loaded via one Google Fonts request with `display=swap`; no Inter, Roboto, Arial
or system-ui as a primary face. Arabic line-height is never below 1.7.

### 9.2 Extended tokens
```css
:root {
  --ink:        #14171A;
  --ink-soft:   #2A2F34;
  --paper:      #F4EFE6;
  --paper-hi:   #FBF8F1;
  --paper-deep: #EAE2D3;
  --amber:      #E8A33D;
  --amber-ink:  #8A5510; /* accessible amber text on paper (>=4.5:1) */
  --teal:       #3FB6A8;
  --teal-ink:   #1D6B63;
  --coral:      #E4572E;
  --coral-ink:  #A93A18;
  --slate:      #5C6670;
  --grid:       #CFC6B8;
  --rule:       #B9AE9D;
}
```
Semantic mapping is unchanged: amber = MEASURED, teal = IMPLEMENTED, coral =
DESIGNED / over-budget. Colour is never the only carrier of meaning — every
chip also carries its literal label.

### 9.3 Layout & rhythm
- 8-pt spacing scale: 4, 8, 12, 16, 24, 32, 48, 64, 96 px (`--s1` … `--s9`).
- Max content width 1180 px; full-bleed rules; 12-column grid on desktop, single
  column below 860 px. Horizontal padding `clamp(20px, 5vw, 64px)`.
- Section headers: mono index (`01 —`), display title, hairline rule with a 2 px
  amber tab. Every section is a `<section>` with an anchored heading.
- Surfaces are flat paper plates with 1 px `--grid` borders and 0–2 px radius;
  no purple gradients, no glassmorphism, no floating shadows. Depth is expressed
  by rules, numbering, and typographic hierarchy, not glow.

### 9.4 Components
- **Masthead:** ruled top strip with the KAIROS mark, version stamp, section nav,
  and a two-state language switch (`العربية | EN`) with `aria-pressed`.
- **Hero plate:** oversized display title, Arabic/Latin pairing, abstract lede,
  three actions (Download release, GitHub, Read dossier), and a provenance key.
- **Stat strip:** four measured numbers in IBM Plex Mono with tabular numerals
  and captions; provenance stamp above each figure.
- **Data tables:** ink header row, alternating paper tones, mono numerals,
  right-aligned numbers in LTR and mirrored in RTL, horizontal scroll wrapper on
  small screens.
- **Chart plates:** figures from `docs/charts/*.png` on paper with hairline
  frame, numbered caption, and source line.
- **Papers ledger:** numbered list, title, venue/year chip, Arabic summary,
  primary link (arXiv/DOI) + PDF link; grouped into core, foundations, and
  recent frontiers.
- **Artifact cards:** document icon in mono glyph, title, file type/size, and a
  direct download link.
- **Citation block:** verbatim `CITATION.cff` copy with a copy-to-clipboard
  button and BibTeX link.
- **Footer:** ruled, MIT licence, author affiliation, last-updated stamp, links
  to source, release, and papers.

### 9.5 Motion & interaction
- Motion is limited to 160 ms ease-out colour/underline transitions and a
  scroll-triggered reveal of at most 8 px; fully disabled under
  `prefers-reduced-motion: reduce`.
- Focus ring: 2 px `--amber` outline with 2 px offset; skip-to-content link.
- Language toggle swaps `<html data-lang="ar|en">` and flips `dir`/`lang`; all
  copy is authored twice (no machine translation at runtime).
- Charts load lazily; images carry meaningful Arabic/English alt text.

### 9.6 Print
Print stylesheet flattens the masthead, hides interactive controls, expands
links to show URLs, and prints on white with ink text.
