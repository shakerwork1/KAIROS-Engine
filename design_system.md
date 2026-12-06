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
