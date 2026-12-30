<div align="center">

# KAIROS · كايروس

**Motion Synthesis at the Speed of Perception**  
*Real-Time Frame Synthesis & Low-Latency Presentation Engine for Hybrid-Laptop GPUs*

[![License: MIT](https://img.shields.io/badge/License-MIT-E8A33D?style=flat-square)](LICENSE)
[![Version](https://img.shields.io/badge/Release-v3.0.0-14171A?style=flat-square)](https://github.com/shakerwork1/KAIROS-Engine/releases/tag/v3.0.0)
[![Rust](https://img.shields.io/badge/Rust-stable-E4572E?style=flat-square)](https://www.rust-lang.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-5C6670?style=flat-square)](#en-quick-start)
[![GPU](https://img.shields.io/badge/wgpu-Vulkan-3FB6A8?style=flat-square)](docs/ARCHITECTURE.md)
[![Site](https://img.shields.io/badge/Research%20Site-GitHub%20Pages-8A5510?style=flat-square)](https://shakerwork1.github.io/KAIROS-Engine/)

[**العربية**](#ar) · [**English**](#en) · [Research Site](https://shakerwork1.github.io/KAIROS-Engine/) · [Release v3.0.0](https://github.com/shakerwork1/KAIROS-Engine/releases/tag/v3.0.0) · [Dossier PDF](docs/KAIROS-Research-Dossier.pdf) · [Papers Register](docs/RESEARCH_PAPERS.md)

</div>

---

## Author & Attribution

> **Shaker Ahmed Tawfiq Al-Aroury** — شاكر أحمد توفيق العاروري  
> Undergraduate Researcher, B.Sc. in Data Science and Artificial Intelligence  
> Amman Arab University, Amman, Jordan  
> Applied Real-Time Systems & Computer Vision Research Preprint · Open-Source Rust Engine · MIT License

**Quick links:** [`CITATION.cff`](CITATION.cff) · [`docs/RESEARCH_PAPERS.md`](docs/RESEARCH_PAPERS.md) · [`docs/references.bib`](docs/references.bib) · [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`design_system.md`](design_system.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`codemeta.json`](codemeta.json)

**At a glance (v3.0.0, full 120-frame campaign on RTX 3050 6GB Laptop GPU, Vulkan, GPU timestamps on):**

| GPU kernel mean | End-to-end mean | PSNR | SSIM | Kernel speed-up vs v2 |
|---:|---:|---:|---:|---:|
| **0.645 – 2.157 ms** | 11.03 – 24.94 ms | 33.01 – 35.06 dB | 0.993 – 0.995 | **1.21× – 4.99×** |

> **Provenance contract.** **MEASURED** = produced by this build on this machine, traceable to a JSON artifact in [`benchmarks/`](benchmarks/). **IMPLEMENTED** = a real code path exists and ran. **DESIGNED** = specified in architecture, not integrated or measured in this build. Every claim in this repository carries one of these three labels.

---

<a id="ar"></a>

# العربية

## ما هو كايروس؟

**كايروس (KAIROS)** محرّك بحثي مفتوح المصدر مكتوب بلغة **Rust**، يعمل بالكامل في **Ring 3** (بدون تعريفات نواة، بدون حقن، وبدون أي تفاعل مع أنظمة مكافحة الغش) لدراسة **توليف الإطارات في الزمن الفعلي** على الحواسيب المحمولة الهجينة (بطاقة رسوميات منفصلة + بطاقة مدمجة تعرض الصورة). لا يكتفي المشروع بتشغيل خوارزمية استيفاء (frame interpolation)؛ بل يبني حولها **نظام مواعيد صارم**: لكل وضع ميزانية زمنية بالميلي ثانية، وحاكم تنبؤي متعدد الإشارات يخفض الجودة أو يتجاوز التوليف كليًا عندما لا يستطيع اللحاق بالمهلة، مع تسجيل صادق لأصل كل إطار.

المشروع ليس نموذجًا تعلُّميًا للاستيفاء (learned VFI). هو **أرضية هندسية قابلة للتدقيق**: تدفق بصري هرمي منخفض الدقة، واندماج واعٍ بالثقة، وحاكم مواعيد، وسجل أدلة صارم. الأبحاث الحديثة (RIFE، IFRNet، EMA-VFI، GIMM-VFI، ExtraSS، وغيرها) تُقرأ كخريطة للاتجاهات التي يمكن أن تُستضاف لاحقًا عبر واجهة مزوّد التدفق `OpticalFlowProvider`، لا كأرقام مقارنة ندّعيها.

### الجيل الثالث v3.0.0 في سطور

- **مسار GPU حقيقي ومقاس:** ثلاث عمليات compute على wgpu/Vulkan — `flow_main` مرتين (أمامي وعكسي) ثم `warp_main` واحدة مدموجة (اتساق + حجب + حارس تشوّه + التفاف + تفاصيل) — مع طوابع زمنية على وحدة الرسوميات.
- **حاكم تنبؤي v3:** متوسط متحرك EMA ومعيار p95، وذاكرة VRAM، وعمق الطابور، وتعقيد الحركة، وقفزات تغيّر المشهد، واتجاه حراري (استطلاع كل 750 مللي ثانية، انحدار على 10 عينات)، وتبديل دلالي تلقائي بين «الجودة» و«التنافس» بفترات ثبات 500 و2000 مللي ثانية، وتدرّج زمني من 1.2 إلى 1.5 خلال 100 مللي ثانية، وتجاوز آمن و«إعادة استطلاع» دورية بعد 90 إطارًا حتى لا يبقى النظام عالقًا في التجاوز.
- **تسريع 1.21×–4.99× في زمن النواة** مقارنةً بالجيل الثاني، مع **تطابق تام في PSNR وSSIM** (نفس إعدادات الإطار والجودة) — لأن المكسب جاء من إعادة تنظيم النواة وخفض حجم التدفق، لا من خفض الجودة.
- **الشفافية أولًا:** جميع الأرقام في هذه الصفحة وفي الوثائق والموقع تُقرأ من ملفات JSON محفوظة في المستودع، ويُعاد توليد كل الرسم البياني والوثائق منها آليًا.

## أبرز النتائج المقاسة — v3.0.0 (120 إطارًا لكل حالة)

العتاد: معالج Intel Core i5-13450HX (16 خيطًا)، ذاكرة 15.7 GB، بطاقة NVIDIA GeForce RTX 3050 6GB Laptop GPU، Vulkan، مشغّل 621.24، نظام Windows 11 Pro x86_64. المصدر: [`benchmarks/results_v3_gpu.json`](benchmarks/results_v3_gpu.json) (2026-12-07).

| الحالة | زمن النواة (متوسط) | زمن النواة p95 | الزمن الكلي E2E (متوسط) | الزمن الكلي p95 | PSNR | SSIM | معدل إطارات الخرج النظري 2× |
|---|---:|---:|---:|---:|---:|---:|---:|
| 720p تنافسي | **0.645 ms** | 1.93 ms | 11.03 ms | 14.94 ms | 34.38 dB | 0.994 | 181.3 fps |
| 720p جودة | 1.209 ms | 2.57 ms | 12.09 ms | 17.23 ms | 35.06 dB | 0.995 | 165.4 fps |
| 1080p تنافسي | 1.132 ms | 2.62 ms | 23.72 ms | 28.93 ms | 33.01 dB | 0.993 | 84.3 fps |
| 1080p جودة | 2.157 ms | 3.83 ms | 24.94 ms | 31.26 ms | 33.53 dB | 0.994 | 80.2 fps |
| 720p دون اتصال | 1.485 ms | 3.25 ms | 12.23 ms | 16.89 ms | 35.06 dB | 0.995 | 163.5 fps |

**قراءة الجدول:**
- **كل أزمنة النواة داخل ميزانيتها** (4.2 ms للتنافس، 8.3 ms للجودة، 33.3 ms لدون اتصال)، بأقصى p95 قدره 3.83 ms.
- **الزمن الكلي E2E يتجاوز الميزانية** لأن مسار v3 الحالي يرفع الإطارات إلى الجهاز ويستعيدها (تحميل ~7–15.9 ms، استرجاع ~3.9–8.9 ms). هذه هي المسألة التي يعالجها العمل القادم (النقل بدون نسخ عبر DXGI).
- «معدل إطارات الخرج النظري» = 2000 ÷ الزمن الكلي (لأن التوليف 2×)، وليس وعدًا بأداء داخل الألعاب.

### تطوّر الأجيال الثلاثة على الجهاز نفسه

| الحالة | v1 — معالج مركزي (خط الأنابيب الكامل) | v2 — نواة GPU | v3 — نواة GPU | التسريع v2→v3 | إجمالي p95 في v3 |
|---|---:|---:|---:|---:|---:|
| 720p تنافسي | 22.93 ms | 1.467 ms | **0.645 ms** | 2.27× | 14.94 ms |
| 720p جودة | 27.18 ms | 4.152 ms | **1.209 ms** | 3.43× | 17.23 ms |
| 1080p تنافسي | 44.48 ms | 5.652 ms | **1.132 ms** | 4.99× | 28.93 ms |
| 1080p جودة | 55.14 ms | 8.174 ms | **2.157 ms** | 3.79× | 31.26 ms |
| 720p دون اتصال | 27.32 ms | 1.797 ms | **1.485 ms** | 1.21× | 16.89 ms |

المصادر: [`benchmarks/results.json`](benchmarks/results.json) (v1 CPU، 2026-12-05)، [`benchmarks/results_v2_gpu.json`](benchmarks/results_v2_gpu.json) (v2 GPU، 2026-12-06)، [`benchmarks/results_v3_gpu.json`](benchmarks/results_v3_gpu.json) (v3 GPU، 2026-12-07). دقة v1: PSNR 27.3–27.9 dB وSSIM 0.977–0.979؛ دقة v2 وv3 متطابقة عند نفس الحالات (المؤشرات في الجدول أعلاه) لأن الحساب انتقل إلى GPU دون تغيير خوارزمية البناء.

### الحاكم والتلمترية الحية (بشفافية كاملة)

| القياس | تشغيل الشاشة التلقائي (15 ثانية) | اختبار الإجهاد الدلالي (12 ثانية) |
|---|---|---|
| الدقة / المصدر | 1920×1080 / شاشة حقيقية عبر GDI | 1280×720 / مصدر توليفي مع نبضات إدخال حتمية |
| الإطارات / المُسقَطة | 491 / 1 | 720 / 0 |
| الإدخال → الخرج | 16.34 → 32.68 fps | 29.80 → 59.60 fps |
| تبديلات الوضع / الوضع النهائي | 1 / تنافسي | 1 / تنافسي |
| حالة الحاكم النهائية / نسبة التجاوز | BYPASS / 1.00 | MINIMAL / 1.00 |
| أصل الإطارات (أصلي/مستوفى/مستقرأ/مكرر) | 0 / 2 / 4 / 485 | 0 / 1 / 7 / 712 |
| زمن الاستجابة (EMA / p95 / p99) | 0.0094 / 0.0022 / 37.21 ms | 0.00092 / 0.0029 / 0.0058 ms |
| VRAM المستخدمة (على مستوى النظام) / الميزانية | 3688 / 2560 MB | 3684 / 2560 MB |

**تفسير صادق:** حلقة `live` في v3.0.0 تستخدم **مسار المعالج المرجعي** (مع استطلاع `nvidia-smi` كل 60 تكرارًا) وليس نوى GPU. وبما أن ذاكرة الرسوميات المستخدمة على مستوى النظام لديه (~3.7 GB) تتجاوز سقف المحرّك (2560 MB)، فإن الحاكم يفعّل ضغط VRAM من العيّنة الأولى فيتجاوز معظم الإطارات — وهذا هو **السلوك الآمن الصحيح** تحت مواعيد 8.3/4.2 ms، وليس ادعاءً لأداء GPU. في المقابل، أظهر اختبار الإجهاد الدلالي أن آلة الحالة الدلالية تُنجز التبديل مرة واحدة (جودة ← تنافس)، وتصل إلى t = 1.5، وتنتقل من BYPASS إلى MINIMAL عبر إعادة الاستطلاع الدورية. أرقام GPU الحقيقية هي الواردة في جدول `bench --gpu` أعلاه.

## المصادر والوثائق البحثية

- **الملف البحثي (Dossier):** [`docs/KAIROS-Research-Dossier.pdf`](docs/KAIROS-Research-Dossier.pdf) و[`.docx`](docs/KAIROS-Research-Dossier.docx) — ملخّص عربي كامل، منهجية، صياغة رياضية، نتائج، تهديدات الصلاحية، سجل الأدلة، و35 مرجعًا.
- **العرض التقديمي:** [`docs/KAIROS-Presentation.pdf`](docs/KAIROS-Presentation.pdf) و[`.pptx`](docs/KAIROS-Presentation.pptx) — 13 شريحة.
- **سجل الأبحاث ثنائي اللغة:** [`docs/RESEARCH_PAPERS.md`](docs/RESEARCH_PAPERS.md) — 12 بحثًا أساسيًا + 10 معماريات + 19 عملًا موسّعًا، مع تصحيح ثلاثة معرّفات arXiv خاطئة وردت في القائمة الأصلية.
- **قائمة الأبحاث العربية الأصلية:** [`docs/papers/KAIROS_Research_Papers_AR.pdf`](docs/papers/KAIROS_Research_Papers_AR.pdf) (محفوظة كما هي للأرشفة).
- **ببليوغرافيا BibTeX:** [`docs/references.bib`](docs/references.bib) — 35 مدخلًا مُتحقَّقًا.
- **المعمارية:** [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — وصف دقيق لـ v3.0.0 وحدودها.
- **الموقع البحثي:** [shakerwork1.github.io/KAIROS-Engine](https://shakerwork1.github.io/KAIROS-Engine/) — نسخة عربية/إنجليزية مع الجداول والرسوم.

## سجل الأدلة المختصر (MEASURED / IMPLEMENTED / DESIGNED)

| المجال | الحالة | الدليل / الحدّ |
|---|---|---|
| خط أنابيب v1 المرجعي على المعالج | **مقاس** | `benchmarks/results.json` (5 حالات × 120 إطارًا) |
| حوسبة GPU في v2 وv3 عبر wgpu/Vulkan | **مقاس** | `results_v2_gpu.json` و`results_v3_gpu.json` مع طوابع زمنية GPU |
| الحاكم التنبؤي v3 (ثبات/تدرّج/حراري/تجاوز/إعادة استطلاع) | **منفَّذ** | `crates/kairos-governor`؛ اختُبر آليًا في الإجهاد الدلالي |
| حلقة `live` التكاملية (التقاط GDI، طابور، حاكم، موزّع، تلمترية) | **منفَّذ + مقاس (مسار CPU)** | `benchmarks/live_v3_auto.json` و`live_v3_semantic_stress.json` |
| تجريد مزوّد التدفق (`OpticalFlowProvider`) | **منفَّذ (واجهة + تلمترية)** | النوع يُقرأ من `--provider` ويُسجَّل؛ كلا النوعين يحوَّلان حاليًا إلى نفس المقدِّر؛ توزيع FFX WGSL / tiled-FP16 على GPU **مصمَّم** |
| بروتوكول `KAIROS_SIDECAR_V1` (`KSV1`) | **منفَّذ (ترويسة + قارئ)** | `crates/kairos-sidecar`؛ ربط الذاكرة المشتركة مع المحركات نقطة تكامل |
| النقل بدون نسخ عبر DXGI (OpenSharedHandle) | **مصمَّم** | غير موجود في هذا البناء |
| سلسلة تبديل CASO / Flip-Discard | **مصمَّم** | خطافات إعداد فقط |
| طبقة HUD شفافة (`--overlay`) | **مصمَّم** | العَلَم يُقرأ ويُسجَّل، دون نافذة مرسومة |
| ربط NVIDIA Optical Flow SDK / NVML | **مصمَّم** | لا استدعاءات SDK؛ التلمترية عبر `nvidia-smi` |
| خطافات `WM_INPUT` الحقيقية للفأرة | **مصمَّم** | الحاكم يستقبل `InputSignals`؛ الاختبار التوليفي يحقنها برمجيًا |

## البدء السريع (Windows)

```bat
:: 1) فحص العتاد والموائمات والموازنات والحدود المعمارية
bin\kairos.exe info

:: 2) إعادة إنتاج مصفوفة v3 على GPU (5 حالات × 120 إطارًا)
bin\kairos.exe bench --gpu --frames 120 --out benchmarks\results_v3_gpu.json

:: 3) حلقة حية: شاشة حقيقية، وضع تلقائي، 15 ثانية (المسار المرجعي CPU)
bin\kairos.exe live --mode auto --source screen --seconds 15 --out benchmarks\live_v3_auto.json

:: 4) اختبار الإجهاد الدلالي (توليفي، 12 ثانية)
bin\kairos.exe live --mode auto --source synthetic --seconds 12 --semantic-stress --out benchmarks\live_v3_semantic_stress.json

:: 5) إعادة توليد الرسوم والوثائق من ملفات JSON نفسها (Python 3.11 + matplotlib + python-docx + python-pptx)
python tools\make_charts.py
python tools\make_docs.py
```

تتوفر أيضًا ملفات تشغيل جاهزة: `run_info.bat`، `run_gpu_bench.bat`، `run_live_gpu.bat`، `run_auto_semantic_test.bat`. لا يتطلب التشغيل تثبيت Rust؛ الحزمة المحمولة تتضمن `bin\kairos.exe`. لإعادة البناء من المصدر: `cargo build --release -p kairos-cli` (Rust stable، سلسلة أدوات MSVC).

## الاقتباس

```bibtex
@software{alaroury2026kairos,
  author       = {Al-Aroury, Shaker Ahmed Tawfiq},
  title        = {KAIROS: A Real-Time Frame Synthesis and Low-Latency Presentation Engine for Hybrid-Laptop GPUs},
  year         = {2026},
  version      = {3.0.0},
  institution  = {Amman Arab University},
  license      = {MIT},
  url          = {https://github.com/shakerwork1/KAIROS-Engine},
  note         = {Applied research preprint and open-source Rust engine}
}
```

---

<a id="en"></a>

# English

## What KAIROS is

**KAIROS** is a Ring-3, user-mode **Rust** research engine for real-time frame synthesis on hybrid-laptop GPU topologies (discrete render GPU + integrated display GPU). It is built as an auditable measurement substrate rather than another learned VFI model: a deterministic hierarchical-flow + confidence-warped synthesis pipeline, a predictive multi-signal deadline governor, a measured wgpu/Vulkan compute plane, and a strict provenance discipline that separates what was **measured**, what is **implemented**, and what is only **designed**.

The project is deliberately small, honest and reproducible. Every performance number in this README, in the research dossier, in the slide deck, and on the research website is read from tracked JSON artifacts in [`benchmarks/`](benchmarks/); the chart and document generators rebuild every figure and table from those files.

## v3.0.0 highlights

| Capability | State | Evidence |
|---|---|---|
| Real wgpu/Vulkan compute: `flow_main` ×2 (A→B, B→A) + one fused `warp_main` pass (consistency, occlusion/ghosting guard, warp, luma detail) | **MEASURED** | `benchmarks/results_v3_gpu.json` — 120 frames/run, GPU timestamps on |
| 1.21×–4.99× kernel-time reduction over v2 at identical PSNR/SSIM | **MEASURED** | `results_v2_gpu.json` vs `results_v3_gpu.json` |
| Predictive governor v3: EMA (α = 0.15), 240-sample p95, VRAM/queue/complexity/scene/thermal pressure, dwell + timestep ramp, 90-frame re-probe, multiplier caps | **IMPLEMENTED** | `crates/kairos-governor`; synthetic semantic-stress run |
| Semantic auto mode: Quality → Competitive after 500 ms fast input; Competitive → Quality after 2000 ms calm dwell; t ramps 1.2 → 1.5 in 100 ms | **IMPLEMENTED** | validated by `live_v3_semantic_stress.json` |
| Live integrated loop: GDI screen capture / synthetic source, drain-to-newest, SPSC queue, pacer, MMCSS, telemetry, semantic stress injection | **IMPLEMENTED**, **MEASURED on CPU reference path** | `live_v3_auto.json`, `live_v3_semantic_stress.json` |
| Optical-flow provider trait + `--provider` label recorded in live JSON | **IMPLEMENTED (API)** | both provider kinds currently resolve to the same estimator |
| `KAIROS_SIDECAR_V1` protocol (`KSV1` magic, view-projection matrices, depth metadata) + reader | **IMPLEMENTED (protocol/reader)** | `crates/kairos-sidecar`; OS shared-memory mapping is an integration point |
| DXGI Desktop Duplication zero-copy capture | **DESIGNED** | not in this build |
| CASO / Flip-Discard swapchain presentation | **DESIGNED** | config/capability notes only |
| Click-through transparent HUD overlay (`--overlay`) | **DESIGNED** | flag parsed and recorded; no layered window rendered |
| Dedicated AMD FFX WGSL / tiled-FP16 GPU provider dispatch, NVIDIA Optical Flow SDK / NVML, real `WM_INPUT` hooks | **DESIGNED** | no SDK calls; telemetry via `nvidia-smi`; governor accepts `InputSignals` |

## Measured benchmark — v3.0.0 full campaign (120 frames/run)

**Test machine:** 13th Gen Intel Core i5-13450HX (16 logical cores), 15.7 GB RAM; NVIDIA GeForce RTX 3050 6GB Laptop GPU, Vulkan backend, driver 621.24; Windows 11 Pro x86_64. Source: [`benchmarks/results_v3_gpu.json`](benchmarks/results_v3_gpu.json), timestamp `2026-12-07T13:33:24Z`. Kernel means are GPU-timestamped compute only (three dispatches); end-to-end adds host packing, texture upload and readback. Ground truth is the analytic scene rendered at the exact fractional `t` (0.5 interpolate, 1.5 extrapolate).

| Case | Kernel mean | Kernel p95 | E2E mean | E2E p95 | PSNR | SSIM | Derived 2× out FPS (2000 / E2E) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 720p Competitive | **0.645 ms** | 1.93 ms | 11.03 ms | 14.94 ms | 34.38 dB | 0.994 | 181.3 |
| 720p Quality | 1.209 ms | 2.57 ms | 12.09 ms | 17.23 ms | 35.06 dB | 0.995 | 165.4 |
| 1080p Competitive | 1.132 ms | 2.62 ms | 23.72 ms | 28.93 ms | 33.01 dB | 0.993 | 84.3 |
| 1080p Quality | 2.157 ms | 3.83 ms | 24.94 ms | 31.26 ms | 33.53 dB | 0.994 | 80.2 |
| 720p Offline | 1.485 ms | 3.25 ms | 12.23 ms | 16.89 ms | 35.06 dB | 0.995 | 163.5 |

**Kernel stage breakdown and host transfer (means, ms):**

| Case | Flow forward | Flow backward | Fused warp + detail | Upload | Readback | Kernel mean |
|---|---:|---:|---:|---:|---:|---:|
| 720p Competitive | 0.145 | 0.161 | 0.338 | 6.95 | 3.89 | 0.645 |
| 720p Quality | 0.499 | 0.409 | 0.301 | 7.17 | 4.71 | 1.209 |
| 1080p Competitive | 0.199 | 0.280 | 0.653 | 15.90 | 7.62 | 1.132 |
| 1080p Quality | 0.650 | 0.860 | 0.647 | 15.86 | 8.88 | 2.157 |
| 720p Offline | 0.551 | 0.617 | 0.316 | 7.06 | 5.00 | 1.485 |

*Stage values are per-run means recorded by the harness; they can differ from the timestamped kernel mean by sub-0.02 ms due to rounding and dispatch overlap. Every kernel mean and p95 sits comfortably inside its mode budget (4.2 / 8.3 / 33.3 ms). The end-to-end latency is dominated by host upload/readback — the clear next target.*

### Three generations, one machine

| Case | v1 CPU full pipeline (mean) | v2 GPU kernel (mean) | v3 GPU kernel (mean) | v2 → v3 kernel speed-up | v2 E2E → v3 E2E | E2E delta |
|---|---:|---:|---:|---:|---:|---:|
| 720p Competitive | 22.93 ms | 1.467 ms | **0.645 ms** | 2.27× | 12.97 → 11.03 ms | −1.94 ms |
| 720p Quality | 27.18 ms | 4.152 ms | **1.209 ms** | 3.43× | 17.71 → 12.09 ms | −5.62 ms |
| 1080p Competitive | 44.48 ms | 5.652 ms | **1.132 ms** | 4.99× | 34.50 → 23.72 ms | −10.78 ms |
| 1080p Quality | 55.14 ms | 8.174 ms | **2.157 ms** | 3.79× | 36.60 → 24.94 ms | −11.65 ms |
| 720p Offline | 27.32 ms | 1.797 ms | **1.485 ms** | 1.21× | 12.45 → 12.23 ms | −0.22 ms |

**Quality across generations:** v1 CPU reference PSNR 27.35–27.91 dB / SSIM 0.977–0.979; v2 and v3 both 33.01–35.06 dB / 0.993–0.995 at identical cases (v3 matches v2 exactly — the speed-up comes from restructuring, not from lowering fidelity). Each run: 120 frames, source 60 fps, 2× synthesis. Sources: [`results.json`](benchmarks/results.json), [`results_v2_gpu.json`](benchmarks/results_v2_gpu.json), [`results_v3_gpu.json`](benchmarks/results_v3_gpu.json).

### Live telemetry — honest reading

| Metric | Live screen run, auto mode (15 s) | Semantic flapping stress (12 s) |
|---|---|---|
| Resolution / source | 1920×1080 / real GDI screen capture | 1280×720 / synthetic with deterministic fast-input bursts (1.2 s / 2.4 s) |
| Frames / dropped | 491 / 1 | 720 / 0 |
| Input → output FPS | 16.34 → 32.68 | 29.80 → 59.60 |
| Mode switches / final mode | 1 / Competitive | 1 / Competitive |
| Final governor state / bypass rate | BYPASS / 1.00 | MINIMAL / 1.00 |
| Final `t` / avg flow scale | 1.50 / 0.30 | 1.50 / 0.28 |
| Origin N / I / E / D | 0 / 2 / 4 / 485 | 0 / 1 / 7 / 712 |
| EMA / p95 / p99 latency | 0.0094 / 0.0022 / 37.21 ms | 0.00092 / 0.0029 / 0.0058 ms |
| System VRAM used / engine budget | 3688 / 2560 MB | 3684 / 2560 MB |

**How to read this honestly:** the v3 `live` command exercises the integrated control loop on the **CPU reference synthesis path** (with `nvidia-smi` telemetry sampled every 60 iterations), not on the wgpu kernels. System-wide VRAM on this laptop (~3.7 GB) already exceeds the engine's 2560 MB ceiling, so the governor sees VRAM pressure from the first sample and bypasses most frames — which is the correct safety outcome under strict 4.2/8.3 ms deadlines, not a GPU performance claim. The semantic stress run confirms that dwell/ramp logic switches Quality → Competitive exactly once and reaches `t = 1.5`, and that the 90-frame re-probe moves the governor from BYPASS to MINIMAL. GPU pipeline performance is measured by `bench --gpu` (tables above). Sources: [`live_v3_auto.json`](benchmarks/live_v3_auto.json), [`live_v3_semantic_stress.json`](benchmarks/live_v3_semantic_stress.json).

## Figures

| | |
|---|---|
| ![Latency across generations and mode budgets](docs/charts/01_latency_budget.png) | ![Reconstruction quality across generations](docs/charts/02_reconstruction_quality.png) |
| **Fig. 1 — Latency across generations (MEASURED).** v1 CPU full pipeline vs v2/v3 GPU kernel means; dashed coral = per-mode budgets. | **Fig. 2 — Reconstruction quality (MEASURED).** PSNR/SSIM vs analytic ground truth; v3 matches v2. |
| ![v3 kernel stage breakdown](docs/charts/03_phase_breakdown.png) | ![Throughput and transfer bottleneck](docs/charts/04_throughput.png) |
| **Fig. 3 — v3 kernel stage breakdown (MEASURED).** Forward/backward flow plus fused warp/detail. | **Fig. 4 — Throughput potential vs host transfer (MEASURED-derived).** Kernel ceiling against E2E. |
| ![Governor telemetry in the live CPU-reference loop](docs/charts/05_governor_telemetry.png) | *All five figures regenerate from tracked JSON via `python tools/make_charts.py`. The chart manifest is [`docs/charts/chart_manifest.json`](docs/charts/chart_manifest.json).* |

## Architecture in one page

KAIROS v3.0.0 is a ten-crate Cargo workspace with six functional planes plus a GPU compute crate and a sidecar protocol crate:

| Plane | Crate | Responsibility | State |
|---|---|---|---|
| **P0 Intake** | `kairos-intake` | Analytic synthetic source; GDI `BitBlt` screen grab; change masks / ROI | IMPLEMENTED |
| **P1 Motion** | `kairos-motion` | Hierarchical SAD block matching, forward/backward consistency + photometric confidence, second-order prior, `OpticalFlowProvider` trait | MEASURED (CPU); GPU SAD in `kairos-gpu` |
| **P2 Temporal** | `kairos-temporal` | Confidence/occlusion-aware interpolation & extrapolation, ghosting guard, nearest-frame safety gate | MEASURED |
| **P3 Detail** | `kairos-detail` | Single luma high-pass, centre-saliency prior, motion suppression | MEASURED (CPU); fused on GPU |
| **P4 Governor** | `kairos-governor` | EMA/p95 deadline control, VRAM/queue/complexity/scene/thermal pressure, states FULL→REDUCED→MINIMAL→BYPASS, 90-frame re-probe, semantic auto dwell/ramp, multiplier caps | IMPLEMENTED |
| **P5 Present** | `kairos-present` | MMCSS "Games" priority, `rtrb` SPSC queue, VRR-aware pacer with stale-frame drop, telemetry snapshot/dashboard | IMPLEMENTED |
| **GPU compute** | `kairos-gpu` | wgpu 22/Vulkan: `flow_main` ×2 + fused `warp_main`; GPU timestamp queries; resident buffers | MEASURED |
| **Sidecar** | `kairos-sidecar` | `KAIROS_SIDECAR_V1` (`KSV1`) header + local reader for engine camera/depth priors | IMPLEMENTED (protocol/reader) |
| **CLI** | `kairos-cli` | `kairos info`, `kairos bench [--gpu]`, `kairos live` | IMPLEMENTED |

**Mode matrix:** Competitive = extrapolate at `t = 1.5`, budget 4.2 ms, 240 Hz target, flow scale 0.35, search radius 2; Quality = interpolate at `t = 0.5`, budget 8.3 ms, 120 Hz target, flow scale 0.5, radius 3; Offline = interpolate, budget 33.3 ms, 30 Hz target; Auto = starts as Quality, switches per semantic input with 500 ms / 2000 ms dwell and a 1.2 → 1.5 timestep ramp over 100 ms. VRAM ceiling: 2560 MB. Full details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

**Governor hard-safety summary:** p95 > 1.8 × budget, VRAM over budget, queue depth > 5, two consecutive misses, extreme flick (velocity > 2200 px/s or acceleration > 18000 px/s²), or ≥ 90 °C under thermal pressure → bypass; two consecutive misses or extreme flick also drops the multiplier to 1× native. Soft pressure steps flow scale down by 0.05 (0.08 for scene/thermal spikes) and advances the degradation state; sustained headroom (> 20 samples) restores one step; after 90 bypassed frames a re-probe returns to MINIMAL.

## Research papers

KAIROS is accompanied by a curated, verified research register in two languages:

- **[`docs/RESEARCH_PAPERS.md`](docs/RESEARCH_PAPERS.md)** — the 12 core papers from the Arabic dossier (`GIMM-VFI`, `VFIMamba`, `ExtraSS`, `3D Gaussian Splatting`, `Neuralangelo`, `BiFormer`, `EMA-VFI`, `RIFE`, `IFRNet`, `ExtraNet`, `Neural Supersampling`, `Super SloMo`), the 10 neural-architecture paradigms from the dossier's second page with representative verified works, and an extended bibliography covering foundations (`RAFT`, `SoftSplat`, `FILM`, `FLAVR`, `DAIN`), real-time extrapolation (`PatchEX`, `Consecutive Frame Extrapolation`), generative/emerging methods (`EDEN`, `Arbitrary Generative Video Interpolation`, `SG-RIFE`, `ANVIL`, `ATM-VFI`, `PWM-VFI`), 2025–2026 surveys (`ESWA`, `Displays`, `JBE`, `SPIC`), and industry context (`DLSS 4`, NVIDIA Optical Flow SDK).
- **[`docs/references.bib`](docs/references.bib)** — 35 BibTeX entries with verified arXiv/DOI identifiers.
- **[`docs/papers/KAIROS_Research_Papers_AR.pdf`](docs/papers/KAIROS_Research_Papers_AR.pdf)** — the original two-page Arabic dossier, preserved unmodified for archival purposes.

**Identifier corrections.** During verification three arXiv IDs printed in the original Arabic PDF were found to resolve to unrelated papers and were replaced with verified records: ExtraSS (`2311.09725` → particle-physics paper; corrected to `DOI:10.1145/3610548.3618224`), BiFormer (`2304.04393` → condensed-matter physics; corrected to `arXiv:2304.02225`, full CVPR title), and Neural Supersampling (`2007.00171` → Boolean-network control; corrected to `DOI:10.1145/3386569.3392376`). ExtraNet lacked a direct link and is now pinned by `DOI:10.1145/3478513.3480531`. Full ledger: [`docs/papers/README.md`](docs/papers/README.md) and §5 of the research register.

## Reproducibility & artifacts

| Artifact | Path / command |
|---|---|
| Research dossier | [`docs/KAIROS-Research-Dossier.pdf`](docs/KAIROS-Research-Dossier.pdf) · [`.docx`](docs/KAIROS-Research-Dossier.docx) |
| Presentation (13 slides) | [`docs/KAIROS-Presentation.pdf`](docs/KAIROS-Presentation.pdf) · [`.pptx`](docs/KAIROS-Presentation.pptx) |
| Research register / BibTeX | [`docs/RESEARCH_PAPERS.md`](docs/RESEARCH_PAPERS.md) · [`docs/references.bib`](docs/references.bib) · [`CITATION.cff`](CITATION.cff) |
| Benchmark JSON (official runs) | [`results.json`](benchmarks/results.json) · [`results_v2_gpu.json`](benchmarks/results_v2_gpu.json) · [`results_v3_gpu.json`](benchmarks/results_v3_gpu.json) · [`live_v3_auto.json`](benchmarks/live_v3_auto.json) · [`live_v3_semantic_stress.json`](benchmarks/live_v3_semantic_stress.json) |
| Figures + manifest | [`docs/charts/`](docs/charts/) · [`chart_manifest.json`](docs/charts/chart_manifest.json) |
| Reproduce v3 GPU bench | `bin\kairos.exe bench --gpu --frames 120 --out benchmarks\results_v3_gpu.json` |
| Reproduce semantic stress | `bin\kairos.exe live --mode auto --source synthetic --seconds 12 --semantic-stress --out benchmarks\live_v3_semantic_stress.json` |
| Regenerate charts and documents | `python tools\make_charts.py` then `python tools\make_docs.py` |
| Portable archive | `KAIROS_v3.0.0_Portable_Windows_x64.zip` — attached to [Release v3.0.0](https://github.com/shakerwork1/KAIROS-Engine/releases/tag/v3.0.0) (source, binary, launchers, benchmarks, docs, tools; no `.git`, `target/` or caches) |

**Document tooling requirements:** Python 3.11+, `matplotlib`, `python-docx`, `python-pptx` (PDF export uses Microsoft Word/PowerPoint if available, or can be skipped). The scripts never hard-code benchmark numbers; they read the JSON files listed above.

## Repository layout

```
KAIROS_v3_Release/
├─ crates/                 # 10 Rust crates (engine source — untouched in this research release)
├─ bin/kairos.exe          # packaged Windows x64 binary
├─ benchmarks/             # tracked JSON evidence (v1, v2, v3, live runs)
├─ docs/
│  ├─ ARCHITECTURE.md      # v3.0.0 architecture & boundaries
│  ├─ RESEARCH_PAPERS.md   # bilingual research register (35 verified works)
│  ├─ references.bib       # BibTeX
│  ├─ KAIROS-Research-Dossier.(docx|pdf)
│  ├─ KAIROS-Presentation.(pptx|pdf)
│  ├─ charts/              # 5 figures generated from JSON + manifest
│  ├─ papers/              # Arabic source dossier + verification note
│  ├─ assets/ + index.html # bilingual GitHub Pages research site
│  └─ PHASE3_PROMPT_SPEC.md
├─ tools/make_charts.py    # figures from JSON
├─ tools/make_docs.py      # dossier + slide deck from JSON
├─ v1_cpu_reference/       # archived v1 reference crate
├─ run_*.bat               # Windows launchers
├─ CITATION.cff · codemeta.json · .zenodo.json · CHANGELOG.md · LICENSE
├─ design_system.md        # paper + web design system
└─ README.md · README_PORTABLE.md
```

## Known limitations & threats to validity

- **Synthetic benchmark scenes only.** All PSNR/SSIM values are measured against an analytic continuous-time scene with known motion; real games and video add texture repetition, disocclusion and non-rigid motion. No claim of parity with learned VFI or DLSS on production content is made.
- **Single hardware point.** Every measurement comes from one laptop (i5-13450HX, RTX 3050 6GB Laptop GPU, Vulkan, Windows 11 Pro, driver 621.24). Cross-vendor replication (AMD/Intel, desktop GPUs) is future work.
- **Kernel vs end-to-end.** GPU-timestamped kernel means exclude host packing/upload/readback; end-to-end values include them and are the honest current-path latency. The zero-copy path is DESIGNED, not measured.
- **Live loop uses the CPU reference path.** Live telemetry is not GPU-pipeline evidence; system-wide VRAM (> 2560 MB engine budget on this laptop) triggers VRAM pressure and bypass, which is the intended safety behaviour.
- **Synthetic semantic-stress harness.** `live_v3_semantic_stress.json` drives `InputSignals` programmatically; real `WM_INPUT` mouse hooks are not implemented. It validates dwell/ramp logic, not real user input capture.
- **Legacy quick runs.** `benchmarks/results_v3_gpu_quick.json` and `results_v2_gpu_quick.json` (60-frame development runs, git-ignored) are superseded by the full 120-frame runs; only full runs are quoted in documents and charts.
- **Cosmetic legacy note.** The packaged `bin/kairos.exe info` author line prints `????` because the author constants in the v3.0.0 engine source contain placeholder characters. Engine source and binary were not modified in this research-documentation release; this README, the dossier, and the publication metadata carry the correct name.
- **Not a perceptual-quality claim.** PSNR/SSIM are fidelity metrics on synthetic ground truth.

## Roadmap (prioritised by the data)

1. **GPU-resident live loop** with zero-copy DXGI shared-handle capture into wgpu and shared-texture presentation (removes the 7–16 ms upload and 4–9 ms readback wall).
2. **CASO-aware flip presentation** and real swapchain path with capability probing.
3. **Real `WM_INPUT` + NVML signal bridge** for the governor (replacing synthetic signals and `nvidia-smi` subprocess polling).
4. **Distinct provider kernels**: dedicated FFX-inspired WGSL and tiled-FP16 paths behind `FlowProviderKind`, plus an NVIDIA Optical Flow SDK backend.
5. **Learned refinement behind `OpticalFlowProvider`** (e.g., RIFE/IFRNet/RAFT-style models) evaluated against the measured deterministic baseline.
6. **Cross-vendor replication** (AMD RDNA, Intel Arc, desktop GPUs) and evaluation on licensed real-game footage with an explicit synthetic-vs-real protocol.
7. **Sidecar OS mapping + engine plugins** for Godot/Unity/Unreal G-buffer and camera priors.

## Citation

If you use KAIROS in academic or engineering work, please cite:

```bibtex
@software{alaroury2026kairos,
  author       = {Al-Aroury, Shaker Ahmed Tawfiq},
  title        = {KAIROS: A Real-Time Frame Synthesis and Low-Latency Presentation Engine for Hybrid-Laptop GPUs},
  year         = {2026},
  version      = {3.0.0},
  institution  = {Amman Arab University},
  license      = {MIT},
  url          = {https://github.com/shakerwork1/KAIROS-Engine},
  note         = {Applied research preprint and open-source Rust engine}
}
```

Also available: [`CITATION.cff`](CITATION.cff) (CFF 1.2.0), [`codemeta.json`](codemeta.json), [`.zenodo.json`](.zenodo.json), and the release notes on [GitHub Releases](https://github.com/shakerwork1/KAIROS-Engine/releases/tag/v3.0.0).

## License

MIT — © 2026 Shaker Ahmed Tawfiq Al-Aroury. See [`LICENSE`](LICENSE).

<div align="center">

**KAIROS v3.0.0** · Built as an auditable measurement substrate, not a promise.  
[Research Site](https://shakerwork1.github.io/KAIROS-Engine/) · [GitHub](https://github.com/shakerwork1/KAIROS-Engine) · [Release](https://github.com/shakerwork1/KAIROS-Engine/releases/tag/v3.0.0) · [Papers](docs/RESEARCH_PAPERS.md)

</div>
