# سجل أبحاث كايروس — KAIROS Research Register

**Bilingual research register · سجل بحثي ثنائي اللغة**  
**Edition:** KAIROS v3.0.0 · 2026-12-28  
**Source dossier:** [`docs/papers/KAIROS_Research_Papers_AR.pdf`](papers/KAIROS_Research_Papers_AR.pdf) — *«قائمة أبحاث رفع الفريمات والتكبير الفوري (Frame Generation & Upscaling)»* (صفحتان، 12 بحثًا + 10 معماريات).  
**Machine-readable bibliography:** [`docs/references.bib`](references.bib) — 35 entries with verified identifiers.  
**Author:** Shaker Ahmed Tawfiq Al-Aroury (شاكر أحمد توفيق العاروري), Amman Arab University.

---

## 0. كيف تقرأ هذا السجل · How to read this register

| الحالة / Field | المعنى / Meaning |
|---|---|
| **Verified / مُتحقَّق منه** | كل معرّف (arXiv ID أو DOI) في هذا السجل جرى فحصه مباشرةً عبر واجهة arXiv API و/أو Crossref API بتاريخ 2026-12-27/28، ومطابقة العنوان والمؤلفين وسنة النشر. |
| **Corrected / مُصحَّح** | ثلاثة معرّفات arXiv وردت في ملف PDF الأصلي كانت تشير إلى أوراق فيزياء/أنظمة لا علاقة لها بالموضوع؛ استُبدلت بالسجلات الصحيحة. التفاصيل في §5. |
| **Primary link / الرابط الأساسي** | يُفضَّل رابط arXiv للمسودات المتاحة مجانًا، أو رابط DOI للأوراق المنشورة في ACM/IEEE/Elsevier حيث لا تتوفر نسخة arXiv موثوقة. |
| **KAIROS angle / زاوية كايروس** | لماذا تهمّ الورقة مشروعًا هندسيًا يعمل ضمن ميزانية زمنية صارمة على حاسوب محمول هجين (RTX 3050 6GB Laptop + iGPU). |

> **ملاحظة منهجية:** كايروس ليس نموذجًا تعلُّميًا للاستيفاء (learned VFI)؛ بل طبقة قياس وتنسيق (deterministic wgpu/Vulkan baseline + deadline governor + provenance discipline). لذلك يُقرأ هذا السجل بوصفه **خريطة الأدبيات التي تحيط بالمشروع وتُغذّي خارطة طريقه**، لا بوصفه مقارنة أداءً مباشرة معها. جميع أرقام كايروس تأتي من `benchmarks/*.json` ومتاحة للتدقيق.

---

## 1. الخريطة التنفيذية · Executive map

| المحور / Axis | الأبحاث الأساسية / Core works | ما يأخذه كايروس / What KAIROS takes |
|---|---|---|
| **تقدير الحركة المستمر** Continuous motion | GIMM-VFI, VFIMamba | مسار الترقية المستقبلي لمزوّد التدفق (`OpticalFlowProvider`): استبدال مطابقة الكتل الهرمية بتدفق متعلَّم دون تغيير الحاكم أو طبقة العرض. |
| **الاستيفاء فائق الكفاءة** Efficient interpolation | RIFE, IFRNet, EMA-VFI, BiFormer | معايرة الحدّ الأدنى العملي لزمن النواة (sub-millisecond إلى ~2 ms) وقياس الفجوة بين النواة والنقل. |
| **الاستقراء وتقليل الكمون** Extrapolation & latency | Super SloMo, ExtraNet, ExtraSS, Neural Supersampling | فلسفة «توليد الإطار قبل وصوله» وتقاسم الميزانية بين الاستقراء والتكبير المكاني؛ أساس `t = 1.5` في وضع التنافس. |
| **التمثيل الضمني والمشاهد** Neural fields | 3D Gaussian Splatting, Neuralangelo | أفق التكامل مع محركات التصيير الحديثة بدلًا من التقاط الشاشة فقط. |
| **الأساسات** Foundations | RAFT, SoftSplat, FLAVR, FILM, DAIN | صياغة التدفق الأمامي/الخلفي، الاتساق، والاندماج وفق الثقة؛ التبسيط الحسابي في `warp_main`. |
| **الحدود التوليدية والحديثة** Generative frontiers | EDEN, Arbitrary Generative Video Interpolation, PatchEX, SG-RIFE, ANVIL, ATM-VFI | مؤشرات على اتجاه السوق نحو نماذج انتشار/ترميز فيديو؛ تبقى خارج ميزانية 4.2 ms لبطاقة 6 GB في هذا الإصدار. |

---

## 2. الأبحاث الاثنا عشر الأساسية · The core twelve

> الأسماء والترتيب يطابقان القائمة العربية الأصلية (الصفحة الأولى)، مع تصحيح العناوين والمعرّفات. جميع الروابط أدناه مُتحقَّق منها.

### 1) GIMM-VFI — نمذجة الحركة الضمنية القابلة للتعميم
- **Title:** *Generalizable Implicit Motion Modeling for Video Frame Interpolation*
- **Authors:** Zujin Guo, Wei Li, Chen Change Loy
- **Venue / Year:** NeurIPS 2024
- **Identifier:** `arXiv:2407.08680` · [https://arxiv.org/abs/2407.08680](https://arxiv.org/abs/2407.08680)
- **المحور في القائمة الأصلية:** نمذجة الحركة المستمرة لمضاعفة الإطارات بأي نسبة زمنية.
- **لماذا هو مهم:** يمثّل الحركة كحقل ضمني مستمر زمنيًا ($t$ عشري اعتباطي) بدلًا من إطارات وسطية منفصلة، ويُعمَّم على مشاهد لم تُرَ أثناء التدريب. هذا يجعله مرجعًا لسؤال: هل يمكن توليد الإطار عند أي $t$ دون إعادة تدريب؟
- **KAIROS angle:** في كايروس يُثبَّت $t$ عند 0.5 للاستيفاء و1.5 للاستقراء (مع تدرّج 1.2→1.5 في وضع التنافس). واجهة `OpticalFlowProvider` هي المكان الذي يمكن فيه لحقل ضمني متعلَّم أن يحلّ محلّ تدفق SAD الهرمي مستقبلًا.

### 2) VFIMamba — الاستيفاء بعمق خطّي عبر فضاءات الحالة
- **Title:** *VFIMamba: Video Frame Interpolation with State Space Models*
- **Authors:** Guozhen Zhang, Chunxu Liu, Yutao Cui, Xiaotong Zhao, Kai Ma, Limin Wang
- **Venue / Year:** NeurIPS 2024
- **Identifier:** `arXiv:2407.02315` · [https://arxiv.org/abs/2407.02315](https://arxiv.org/abs/2407.02315)
- **المحور:** توليد الإطارات بتعقيد خطّي لتقليل استهلاك العتاد.
- **لماذا هو مهم:** يستبدل الانتباه التربيعي بنماذج Mamba ثنائية الاتجاه لتحقيق تعقيد $O(N)$ في الطول الزمني، ما يخفض الذاكرة والكمون مقارنة بالمحولات، لا سيما في الحركات الكبيرة.
- **KAIROS angle:** يبرّر هندسيًا استثمار كايروس في مسار GPU خفيف الوزن بدلًا من نماذج ضخمة؛ وهو مزوّد تدفق/استيفاء مرشّح لاحقًا إذا أمكن تحويله إلى WGSL/ONNX Runtime.

### 3) ExtraSS — التكبير المكاني والاستقراء الزمني معًا
- **Title:** *ExtraSS: A Framework for Joint Spatial Super Sampling and Frame Extrapolation*
- **Authors:** Songyin Wu, Sungye Kim, Zheng Zeng, Deepak Vembar, Sangeeta Jha, Anton Kaplanyan, Ling-Qi Yan
- **Venue / Year:** SIGGRAPH Asia 2023 Conference Papers, pp. 1–11
- **Identifier:** `DOI:10.1145/3610548.3618224` · [https://doi.org/10.1145/3610548.3618224](https://doi.org/10.1145/3610548.3618224)
- **المحور:** دمج التكبير المكاني والتنبؤ بالإطارات لتقليل التأخير.
- **لماذا هو مهم:** يجمع هدفين كانا منفصلين: رفع الدقة (supersampling) وتوليد الإطارات المستقبلية (extrapolation)، ويُظهر أن الكمون المنخفض يتطلب تقاسم ميزانية الحساب بين المحورين.
- **KAIROS angle:** نموذج مفاهيمي مباشر لـ«الحاكم» في كايروس: الميزانية ثابتة (4.2 / 8.3 / 33.3 ms) ويجب أن تتقاسمها مكوّنات التدفق والاندماج والتفاصيل. (المعرّف المطبوع في الملف الأصلي 2311.09725 كان خاطئًا — انظر §5.)

### 4) 3D Gaussian Splatting — تصيير حقول إشعاعية فوري
- **Title:** *3D Gaussian Splatting for Real-Time Radiance Field Rendering*
- **Authors:** Bernhard Kerbl, Georgios Kopanas, Thomas Leimkühler, George Drettakis
- **Venue / Year:** ACM Transactions on Graphics (SIGGRAPH 2023)
- **Identifier:** `arXiv:2308.04079` · [https://arxiv.org/abs/2308.04079](https://arxiv.org/abs/2308.04079)
- **المحور:** تصيير فائق السرعة يتجاوز 100 إطار/ثانية عبر النقاط الغاوسية.
- **لماذا هو مهم:** استبدل تتبّع الأشعة التقليدي بإسقاط نقاط غاوسية ثلاثية الأبعاد قابلة للتفاضل، وحقّق تصييرًا فوريًا عالي الجودة؛ أحدث تحوّلًا في مجتمع الرسوميات العصبية.
- **KAIROS angle:** يشير إلى الاتجاه الذي قد تتكامل فيه أنظمة توليد الإطارات مع المشهد ثلاثي الأبعاد بدلًا من الشاشة المسطّحة. خارج نطاق v3.0.0 (نظام Ring-3 يلتقط الشاشة فقط)، لكنه يؤثر في تصميم `KAIROS_SIDECAR_V1` لتبادل مصفوفة العرض-الإسقاط والعمق مستقبلًا.

### 5) Neuralangelo — إعادة بناء الأسطح العصبية عالية الدقة
- **Title:** *Neuralangelo: High-Fidelity Neural Surface Reconstruction*
- **Authors:** Zhaoshuo Li, Thomas Müller, Alex Evans, Russell H. Taylor, Mathias Unberath, Ming-Yu Liu, Chen-Hsuan Lin
- **Venue / Year:** CVPR 2023 (NVIDIA)
- **Identifier:** `arXiv:2306.03092` · [https://arxiv.org/abs/2306.03092](https://arxiv.org/abs/2306.03092)
- **المحور:** إعادة بناء التفاصيل الهندسية بالشبكات العصبية (NVIDIA).
- **لماذا هو مهم:** يُظهر كيف يمكن للتمثيل العددي متعدد الدقات (multi-resolution hash) أن يستعيد تفاصيل هندسية دقيقة من صور متعددة المناظير، مع بنية هجينة عملية.
- **KAIROS angle:** يغذّي خط البحث «مصدر هندسي بدلًا من التقاط شاشة» في الإصدارات اللاحقة؛ وفي v3 يظل ذكره سياقيًا لتحديد موقع المشروع في خريطة الأبحاث.

### 6) BiFormer — تقدير حركة ثنائية الأطراف بدقة 4K
- **Title:** *BiFormer: Learning Bilateral Motion Estimation via Bilateral Transformer for 4K Video Frame Interpolation*
- **Authors:** Junheum Park, Jintae Kim, Chang-Su Kim
- **Venue / Year:** CVPR 2023
- **Identifier:** `arXiv:2304.02225` · [https://arxiv.org/abs/2304.02225](https://arxiv.org/abs/2304.02225)
- **المحور:** معالجة تشوّهات الحركة السريعة عبر حقول حركة ثنائية.
- **لماذا هو مهم:** يقسّم الصورة إلى بلوكات غير متداخلة ويستخدم محوّلًا هرميًا لتقدير الحركة الثنائية (bilateral) بين إطارين مرجعيين، مع نوافذ انتباه موجَّهة نحو الحركة ترفع الدقة إلى 4K.
- **KAIROS angle:** يوضح لماذا يفشل التدفق التقريبي في الحركة السريعة؛ لذلك يستخدم كايروس بوابات ثقة واتساق أمامي-خلفي و«حارس تشوّه» (ghosting guard) بدلًا من الوثوق الأعمى بالتدفق. (العنوان والمعرّف صُحِّحا: `2304.04393` كان ورقة فيزياء — انظر §5.)

### 7) EMA-VFI — استخراج الحركة والمظهر بانتباه بين الإطارات
- **Title:** *Extracting Motion and Appearance via Inter-Frame Attention for Efficient Video Frame Interpolation*
- **Authors:** Guozhen Zhang, Yuhan Zhu, Haonan Wang, Youxin Chen, Gangshan Wu, Limin Wang
- **Venue / Year:** CVPR 2023
- **Identifier:** `arXiv:2303.00440` · [https://arxiv.org/abs/2303.00440](https://arxiv.org/abs/2303.00440)
- **المحور:** دمج استخراج الحركة والمظهر لتسريع توليد الإطارات.
- **لماذا هو مهم:** يفصل ضمنيًا بين «أين يتحرك البكسل» (الحركة) و«كيف يبدو» (المظهر) داخل وحدة انتباه واحدة، فيقلّل الحساب المكرّر ويحقّق توازنًا جيدًا بين السرعة والجودة.
- **KAIROS angle:** التقسيم نفسه موجود في كايروس: المزوّد يقدّر التدفق، ثم نواة `warp_main` منفصلة تدمج التدفق والثقة والتفاصيل في تمريرة واحدة. (الاسم المختصر EMA-VFI شائع، أما العنوان الكامل فهو المذكور أعلاه.)

### 8) RIFE — تقدير التدفق الوسيط في الزمن الفعلي
- **Title:** *Real-Time Intermediate Flow Estimation for Video Frame Interpolation*
- **Authors:** Zhewei Huang, Tianyuan Zhang, Wen Heng, Boxin Shi, Shuchang Zhou
- **Venue / Year:** ECCV 2022
- **Identifier:** `arXiv:2011.06294` · [https://arxiv.org/abs/2011.06294](https://arxiv.org/abs/2011.06294)
- **المحور:** خوارزمية خفيفة لتقدير التدفق البصري على عتاد متنوع.
- **لماذا هو مهم:** يقدّر التدفق الوسيط مباشرةً بشبكة IFNet هرمية خفيفة دون نماذج تدفق ضخمة، وصار خطّ الأساس العملي لـ«الاستيفاء في الزمن الفعلي» على بطاقات المستهلك.
- **KAIROS angle:** خط الأساس المرجعي الذي يُقارَن به أي مزوّد تعلّمي مستقبلي في كايروس. في v3، التدفق هرمي بسيط (SAD) لكنه **مقاس بطوابع زمنية على GPU** — وهو دور مختلف: أرضية هندسية قابلة للتدقيق لا منافس دقة.

### 9) IFRNet — شبكة تنقيح الميزات الوسيطة
- **Title:** *IFRNet: Intermediate Feature Refine Network for Efficient Frame Interpolation*
- **Authors:** Lingtong Kong, Boyuan Jiang, Donghao Luo, Wenqing Chu, Xiaoming Huang, Ying Tai, Chengjie Wang, Jie Yang
- **Venue / Year:** CVPR 2022
- **Identifier:** `arXiv:2205.14620` · [https://arxiv.org/abs/2205.14620](https://arxiv.org/abs/2205.14620)
- **المحور:** تقليل التكلفة الحسابية للتشغيل على الأجهزة المتوسطة.
- **لماذا هو مهم:** يبني مشفّرًا-فاكًّا هرميًا ثم ينقّح الميزات الوسيطة على مستويات متعددة بكتلة تدفق-اندماج خفيفة، محقّقًا كفاءة عالية على أجهزة محدودة الموارد.
- **KAIROS angle:** يناظر فلسفة كايروس «التدريج الهرمي مع ميزانية محددة»؛ وكان مصدر إلهام لفكرة تنقيح التفاصيل المدموج في تمريرة `warp_main`.

### 10) ExtraNet — تصيير استقرائي منخفض الكمون للألعاب
- **Title:** *ExtraNet: Real-time Extrapolated Rendering for Low-latency Gaming*
- **Authors:** Jie Guo, Xihao Fu, Liqiang Lin, Hengjun Ma, Yanwen Guo, Shiqiu Liu, Ling-Qi Yan
- **Venue / Year:** ACM Transactions on Graphics 40(6), pp. 1–16 (SIGGRAPH Asia 2021)
- **Identifier:** `DOI:10.1145/3478513.3480531` · [https://doi.org/10.1145/3478513.3480531](https://doi.org/10.1145/3478513.3480531)
- **المحور:** التنبؤ بالإطار القادم دون انتظار الإطار التالي (صفر تأخير).
- **لماذا هو مهم:** يعالج مشكلة الكمون الجوهري في الاستيفاء (الذي يحتاج الإطار التالي) عبر استقراء الإطار المستقبلي من التاريخ المتاح، مع أخذ G-buffer/خصائص المشهد في الحسبان.
- **KAIROS angle:** الأساس المباشر لوضع «التنافس» في كايروس: `t = 1.5` وحدّ استقراء يقاوم الانزياح، وتخفيض المضاعف إلى 2× بدلًا من 3×. (الملف الأصلي أشار إلى مكتبة ACM دون معرّف؛ أُضيف DOI المُتحقَّق منه.)

### 11) Neural Supersampling — التكبير العصبي الفوري للتصيير
- **Title:** *Neural Supersampling for Real-time Rendering*
- **Authors:** Lei Xiao, Salah Nouri, Matt Chapman, Alexander Fix, Douglas Lanman, Anton Kaplanyan
- **Venue / Year:** ACM Transactions on Graphics 39(4) (SIGGRAPH 2020)
- **Identifier:** `DOI:10.1145/3386569.3392376` · [https://doi.org/10.1145/3386569.3392376](https://doi.org/10.1145/3386569.3392376)
- **المحور:** رفع الدقة 4 أضعاف بالزمن الفعلي عبر نواقل الحركة.
- **لماذا هو مهم:** يستخدم بيانات الحركة المتاحة من المحرك (motion vectors) مدخلًا لشبكة صغيرة تُعيد بناء الصورة عالية الدقة، بدلًا من شبكة عمياء؛ أداء فوري وجودة أعلى من الاستيفاء الثنائي.
- **KAIROS angle:** يبرز قيمة تبادل «نواقل الحركة» بين المحرك والطبقة المُولِّدة — وهذا جوهر `KAIROS_SIDECAR_V1`. (المعرّف `arXiv:2007.00171` في الملف الأصلي كان خاطئًا — انظر §5.)

### 12) Super SloMo — الأساس التاريخي للاستيفاء متعدد الإطارات
- **Title:** *Super SloMo: High Quality Estimation of Multiple Intermediate Frames for Video Interpolation*
- **Authors:** Huaizu Jiang, Deqing Sun, Varun Jampani, Ming-Hsuan Yang, Erik Learned-Miller, Jan Kautz
- **Venue / Year:** CVPR 2018 (NVIDIA)
- **Identifier:** `arXiv:1712.00080` · [https://arxiv.org/abs/1712.00080](https://arxiv.org/abs/1712.00080)
- **المحور:** البحث التأسيسي من NVIDIA لتوليد إطارات وسيطة متعددة.
- **لماذا هو مهم:** وضع الصيغة التي تهيمن على المجال: تقدير التدفق ثنائي الاتجاه، ثم اشتقاق تدفق وسيط، ثم انعكاس/اندماج مع تحسين تدريجي للجودة، وتوليد أكثر من إطار وسطي.
- **KAIROS angle:** الصيغة الأساسية في §4 من الملف البحثي (`I_t` = مزج الإطارين بعد الالتفاف بالتدفق) هي تبسيط مباشر لهذا الخط، مع إضافة بوابات الثقة والاتساق.

---

## 3. عشر معماريات عصبية · Ten architecture paradigms

> تعود هذه القائمة إلى الصفحة الثانية من ملف PDF العربي الأصلي. أُضيف لكل نمط مثال مُتحقَّق منه وشرح هندسي موجز.

| # | النمط المعماري (AR / EN) | الآلية الهندسية | القوة للأجهزة المحدودة | مثال مُتحقَّق منه / Link |
|---|---|---|---|---|
| 1 | **نماذج فضاءات الحالة الانتقائية** · Selective State Space Models (Mamba) | نمذجة اعتماديات زمنية طويلة بتعقيد خطّي $O(N)$ بدلًا من التربيعي في المحوّلات | ذاكرة منخفضة وسرعة معالجة عالية للسلاسل الطويلة | VFIMamba — `arXiv:2407.02315` |
| 2 | **تمثيلات عصبية ضمنية** · Implicit Neural Representations (INR) | حقل مستمر سببي-زماني عبر شبكات MLP صغيرة | مضاعفة الفريمات بأي $t$ عشري دون إعادة تدريب | GIMM-VFI — `arXiv:2407.08680` |
| 3 | **نماذج الاتساق والتدفق المُستقيم بخطوة واحدة** · One-Step Consistency & Rectified Flow | اختصار نماذج الانتشار متعددة الخطوات إلى خطوة واحدة مستقيمة (Straight Trajectory) | جودة بصرية عالية في الزمن الفعلي | EDEN — `arXiv:2503.15831`؛ ArbInterp — `arXiv:2510.00578` |
| 4 | **تظليل النقاط الغاوسية ثلاثية الأبعاد** · 3D Gaussian Splatting (3DGS) | إسقاط نقاط غاوسية ثلاثية الأبعاد قابلة للتفاضل مباشرةً على الشاشة بدل تتبّع الأشعة | يتجاوز 100 إطار/ثانية بدقة هندسية عالية | Kerbl et al. — `arXiv:2308.04079` |
| 5 | **انتباه النوافذ المتناثرة الهرمي** · Swin & BiFormer Sparse Window Attention | حصر الانتباه الذاتي في نوافذ محلية متغيّرة وموجَّهة نحو مناطق الحركة | يمنع التموجات والتشوّه في الحركات السريعة | BiFormer — `arXiv:2304.02225` |
| 6 | **ترميز شبكة هاش متعددة الدقات** · Multi-Resolution Hash Grid (Instant-NGP) | دمج جداول هاش متعددة الدقة مع شبكات عصبية صغيرة | تعلّم فوري وتسريع التصيير العصبي (بصمة NVIDIA) | Müller et al. — `arXiv:2201.05989` |
| 7 | **أهرامات التدفق البصري الخشنة-إلى-الدقيقة** · Coarse-to-Fine Optical Flow Pyramids (IFNet) | تقدير التدفق هرميًا من الدقة المنخفضة إلى العالية دون مصفوفات تكلفة ضخمة | مثالية للبطاقات المتوسطة والمدمجة | RIFE — `arXiv:2011.06294`؛ IFRNet — `arXiv:2205.14620` |
| 8 | **إعادة التوسيط الهيكلي للشبكات الالتفافية** · Structural Re-parameterization (ConvNeXt / RepVGG) | دمج الفروع المتوازية أثناء التدريب في طبقة التفاف $3\times3$ واحدة عند التشغيل | أسرع بنية تنفيذية على أنوية التظليل القياسية | RepVGG — `arXiv:2101.03697`؛ ConvNeXt — `arXiv:2201.03545` |
| 9 | **الشبكات المُوجَّهة بالأحداث والعصبونات** · Event-Guided Spiking & Hybrid Networks | معالجة تغيّرات الإضاءة/الحركة اللحظية فقط (Sparse Events) بدل إعادة حساب الإطار كاملًا | توفير هائل في الطاقة وزمن استجابة شبه معدوم | TimeLens — `arXiv:2106.07286`؛ مراجعة 2026 — `DOI:10.1016/j.eswa.2025.130660` |
| 10 | **الشبكات المتكررة الموجَّهة بـ G-Buffer** · G-Buffer-Guided Temporal Recurrent Networks | استغلال العمق ونواقل الحركة من محرك اللعبة مباشرةً لتوجيه إعادة البناء | الأساس المعماري لـ DLSS وExtraSS | ExtraSS — `DOI:10.1145/3610548.3618224`؛ DLSS 4 — [NVIDIA Research](https://research.nvidia.com/labs/adlr/DLSS4/) |

**قراءة هندسية لنمط رقم 10:** هذا هو النمط الأقرب إلى كايروس. فبروتوكول `KAIROS_SIDECAR_V1` (السحر `KSV1`، الإصدار، فهرس الإطار، مصفوفة العرض-الإسقاط، أبعاد العمق) صُمِّم ليكون القناة التي يمرّر عبرها المحرك بيانات G-buffer إلى طبقة التوليد. في v3.0.0 الترويسة والقارئ منفّذان، أما ربط الذاكرة المشتركة مع المحركات فما زال نقطة تكامل معلنة.

---

## 4. المراجع الموسّعة · Extended bibliography

> 19 عملًا إضافيًا (إجمالي 35 مع الأربعة المرجعية في §3). جميع المعرّفات مُتحقَّق منها عبر arXiv أو Crossref. المراجع الكاملة في [`docs/references.bib`](references.bib).

### 4.1 أساسات الاستيفاء والتدفق · Foundations: flow, splatting, interpolation

| العمل | المؤلفون (الأوائل) | المكان / السنة | المعرّف |
|---|---|---|---|
| DAIN — *Depth-Aware Video Frame Interpolation* | W. Bao, W.-S. Lai, C. Ma, X. Zhang, Z. Gao, M.-H. Yang | CVPR 2019 | `arXiv:1904.00830` |
| RAFT — *Recurrent All-Pairs Field Transforms for Optical Flow* | Z. Teed, J. Deng | ECCV 2020 | `arXiv:2003.12039` |
| FLAVR — *Flow-Agnostic Video Representations for Fast Frame Interpolation* | T. Kalluri, D. Pathak, M. Chandraker, D. Tran | arXiv 2020 | `arXiv:2012.08512` |
| Softmax Splatting — *Softmax Splatting for Video Frame Interpolation* | S. Niklaus, F. Liu | CVPR 2021 | `arXiv:2003.05534` |
| FILM — *Frame Interpolation for Large Motion* | F. Reda, J. Kontkanen, E. Tabellion, D. Sun, C. Pantofaru, B. Curless | ECCV 2022 | `arXiv:2202.04901` |

**صلة بكايروس:** RAFT يقدّم بنية التدفق المتكررة التي تُستخدم في مزوّدات التدفق المتعلَّمة؛ SoftSplat وFILM يعالجان تفكّك الأجسام (disocclusion) والحركة الكبيرة — وهي بالضبط الحالات التي تنخفض فيها ثقة التدفق في كايروس فتُفعَّل بوابات `confidence` و`ghosting guard` والرجوع إلى الإطار الأقرب. FLAVR يُظهر أن الاستيفاء ممكن دون تقدير تدفق صريح، لكنه أثقل حسابيًا من ميزانية 4.2 ms.

### 4.2 الحدود التوليدية والزمنية الحديثة · Generative & emerging frontiers

| العمل | المؤلفون (الأوائل) | المكان / السنة | المعرّف |
|---|---|---|---|
| EDEN — *Enhanced Diffusion for High-quality Large-motion Video Frame Interpolation* | Z. Zhang, H. Chen, H. Zhao, G. Lu, Y. Fu, H. Xu, Z. Wu | CVPR 2025 | `arXiv:2503.15831` |
| Arbitrary Generative Video Interpolation | G. Zhang, H. Wang, C. Wang, Y. Zhou, Q. Lu, L. Wang | arXiv 2025 | `arXiv:2510.00578` |
| SG-RIFE — *Semantic-Guided Real-Time Intermediate Flow Estimation…* | P. B. Wong, C. Wu, H. Lu | arXiv 2025 | `arXiv:2512.18241` |
| ANVIL — *Accelerator-Native Video Interpolation via Codec Motion Vector Priors* | S. Liu | arXiv 2026 | `arXiv:2603.26835` |
| ATM-VFI — *Exploiting Attention-to-Motion via Transformer for Versatile Video Frame Interpolation* | C.-K. Gan, J.-J. Ding, C.-Y. Hsieh, D.-Y. Lu | ICASSP 2025 | `DOI:10.1109/ICASSP49660.2025.10890198` |
| Consecutive Frame Extrapolation with Predictive Sparse Shading | Z. Wu, Z. Cao, Y. Yuan, Z. Yuan, R. Wang, Y. Huo | ACM TOG 44(6), 2025 | `DOI:10.1145/3763363` |
| PWM-VFI — *Multi-scale Partitioned Window Mamba for Video Frame Interpolation* | S. Fan, M. Yin, Z. Liang | Knowledge-Based Systems 352, 2026 | `DOI:10.1016/j.knosys.2026.116993` |

**صلة بكايروس:** هذه الأبحاث تُظهر الاتجاه السائد نحو جودة إدراكية أعلى عبر نماذج انتشار/ترميز/انتباه. كايروس لا ينافسها في PSNR/الدرجات الإدراكية، بل يقدّم **الأرضية الهندسية** التي يمكن أن تُركَّب فوقها: قياس كمون صادق، حاكم ميزانية، وسياق تدفق قابل للاستبدال. ANVIL (استخدام نواقل حركة الترميز) قريب جدًا من روح `OpticalFlowProvider`: بيانات حركة جاهزة بدل حسابها من الصورة.

### 4.3 الاستقراء والتكبير الفوري · Real-time extrapolation & supersampling

| العمل | المؤلفون (الأوائل) | المكان / السنة | المعرّف |
|---|---|---|---|
| Neural Supersampling for Real-time Rendering | L. Xiao, S. Nouri, M. Chapman, A. Fix, D. Lanman, A. Kaplanyan | ACM TOG 39(4), SIGGRAPH 2020 | `DOI:10.1145/3386569.3392376` |
| ExtraNet | J. Guo, X. Fu, L. Lin, H. Ma, Y. Guo, S. Liu, L.-Q. Yan | ACM TOG 40(6), SIGGRAPH Asia 2021 | `DOI:10.1145/3478513.3480531` |
| ExtraSS | S. Wu, S. Kim, Z. Zeng, D. Vembar, S. Jha, A. Kaplanyan, L.-Q. Yan | SIGGRAPH Asia 2023 | `DOI:10.1145/3610548.3618224` |
| PatchEX — *High-Quality Real-Time Temporal Supersampling through Patch-based Parallel Extrapolation* | A. Dixit, S. R. Sarangi | arXiv 2024 | `arXiv:2407.17501` |
| DLSS 4: Multi Frame Generation & Transformer Architectures | NVIDIA | NVIDIA Research, 2025 | [research.nvidia.com/labs/adlr/DLSS4](https://research.nvidia.com/labs/adlr/DLSS4/) |
| NVIDIA Optical Flow SDK | NVIDIA | Developer documentation | [developer.nvidia.com/opticalflow-sdk](https://developer.nvidia.com/opticalflow-sdk) |

**صلة بكايروس:** هذه المجموعة هي الأقرب تطبيقيًا لمشكلة الكمون. الدروس الثلاثة المنقولة إلى v3: (1) الاستقراء يقلّل الكمون لكنه يحتاج حدًّا أقصى للانزياح؛ (2) التكبير المكاني والزمني يتقاسمان الميزانية نفسها؛ (3) القيمة الحقيقية تأتي من التكامل مع المحرك (G-buffer / motion vectors) — وهو ما يجسّده `KAIROS_SIDECAR_V1` و`OpticalFlowProvider`. DLSS 4 وOptical Flow SDK يمثلان صناعةً لا يمكن مقارنتها كميًا هنا لأنها مغلقة وغير متاحة للقياس على هذه البطاقة؛ لذا يذكرهما السجل كسياق لا كخط أساس مُقاس.

### 4.4 مراجعات ودوريات 2025–2026 · Surveys & journal literature

| العمل | المؤلفون (الأوائل) | المكان / السنة | المعرّف |
|---|---|---|---|
| A systematic survey on video frame interpolation: Advances, challenges, and future directions | X. Huang, S. Wang, T. Xu, Z. Feng, X. Yang | Expert Systems with Applications 304, 2026 | `DOI:10.1016/j.eswa.2025.130660` |
| Enhancing video smoothness and clarity: A unified survey of frame interpolation, super-resolution, and space–time super-resolution | Z. Zhu, X. Jiang, T. Gao | Displays 94, 2026 | `DOI:10.1016/j.displa.2026.103473` |
| Causal RGB Video Frame Rate Up-Conversion Method Using Inter-Event Frame Optical Flow Estimation | Y. Kim, D. Ju, J. Park, J. Park, H. Chung, D. Sim | Journal of Broadcast Engineering 30(5), pp. 795–814, 2025 | `DOI:10.5909/JBE.2025.30.5.795` |
| Higher-order motion calibration and sparsity based outlier correction for video FRUC | J. He, Q. Xia, G. Yang, X. Ding | Signal Processing: Image Communication 138, 2025 | `DOI:10.1016/j.image.2025.117327` |

**صلة بكايروس:** المراجعتان تُثبتان أن المجال يتوسّع من الاستيفاء البحت إلى فضاء-زمن مشترك (space–time super-resolution)، وهو ما يدعم قرار كايروس بالاحتفاظ بسياسة `t` ومضاعف واضحة وقابلة للتوسعة (2× / 3× / استقراء). ورقات FRUC السببية وتصحيح القيم الشاذة تُبرّر آليات الحاكم: رفض الإطارات منخفضة الثقة والرجوع إلى الإطار الأصلي عند الشك.

---

## 5. سجل التحقق والتصحيحات · Verification ledger

فُحصت المعرّفات الواردة في الملف الأصلي عبر arXiv API وCrossref API. النتائج:

| المدخل في الملف الأصلي | المعرّف المطبوع | ما يشير إليه فعليًا | السجل المُتحقَّق المعتمد |
|---|---|---|---|
| ExtraSS (SIGGRAPH Asia 2023) | `arXiv:2311.09725` | *Neutrino nonradiative decay and the diffuse supernova neutrino background* (فيزياء جسيمات) | `DOI:10.1145/3610548.3618224` — Wu et al., SIGGRAPH Asia 2023 |
| BiFormer (CVPR 2023) | `arXiv:2304.04393` | *Intrinsic persistent spin helix in 2D T-XY…* (فيزياء مواد) | `arXiv:2304.02225` — Park, Kim & Kim, CVPR 2023؛ العنوان الكامل: *…Learning Bilateral Motion Estimation via Bilateral Transformer for 4K Video Frame Interpolation* |
| Neural Supersampling (SIGGRAPH 2020) | `arXiv:2007.00171` | *A General Control Framework for Boolean Networks* (نظرية تحكّم) | `DOI:10.1145/3386569.3392376` — Xiao et al., ACM TOG 39(4), 2020 |
| ExtraNet (SIGGRAPH Asia 2021) | رابط مكتبة ACM فقط دون معرّف | — | `DOI:10.1145/3478513.3480531` — Guo et al., ACM TOG 40(6), 2021 |
| EMA-VFI (CVPR 2023) | `arXiv:2303.00440` (صحيح) | العنوان في الملف مختصر/مختلف | العنوان الكامل: *Extracting Motion and Appearance via Inter-Frame Attention for Efficient Video Frame Interpolation* |

**ملاحظات إضافية:**
- ورقة **Defense / FRUC** الواردة في الملف (النقطة 10) كانت بلا رابط مباشر؛ اعتمدنا DOI المُتحقَّق منه.
- لم تُدرَج أي ورقة في `references.bib` دون تحقق آلي من العنوان + المؤلفين + السنة.
- أُضيفت 4 أعمال مرجعية للنماذج المعمارية في §3 (Instant-NGP، RepVGG، ConvNeXt، TimeLens) بعد التحقق منها عبر arXiv API.

---

## 6. مسارات قراءة مقترحة · Suggested reading paths

**لأول قراءة (٦ أوراق):**  
RIFE → IFRNet → EMA-VFI → ExtraNet → ExtraSS → GIMM-VFI.  
تمنحك هذه السلسلة صورة كاملة: من التدفق الخفيف إلى الانتباه، ثم إلى الكمون والاستقراء، ثم إلى النمذجة الضمنية المستمرة.

**لمهندس الأنظمة (٥ أوراق + سياق):**  
ExtraNet (فكرة صفر تأخير) → ExtraSS (تقاسم الميزانية) → Neural Supersampling (تكامل نواقل الحركة) → PatchEX (استقراء متوازٍ) → DLSS 4 (حالة الصناعة)؛ ثم راجع §4 من الملف البحثي لتصميم الحاكم وإدارة المواعيد.

**لباحث الرؤية الحاسوبية (٦ أوراق):**  
RAFT (أساس التدفق) → SoftSplat (الاندماج) → FILM (الحركة الكبيرة) → VFIMamba (تعقيد خطّي) → EDEN (الانتشار) → Arbitrary Generative Video Interpolation (أي $t$).

**لمن يبني تكاملًا مع محرك ألعاب (٤ أوراق):**  
ExtraNet → ExtraSS → Neural Supersampling → إما DLSS 4 أو Optical Flow SDK؛ ثم بروتوكول [`KAIROS_SIDECAR_V1`](../crates/kairos-sidecar/src/lib.rs).

---

## 7. علاقة كايروس بهذه الأدبيات · Where KAIROS sits

| السؤال | الجواب الصادق |
|---|---|
| هل كايروس نموذج VFI جديد؟ | **لا.** هو محرّك Rust بنظام Ring-3 مع خط أساس حتمي للتدفق والاندماج، وحاكم مواعيد، وانضباط أدلة. |
| ما الذي يقدّمه للأدبيات؟ | سجل تجريبي عبر ثلاثة أجيال على جهاز واحد، بأرقام GPU مُختومة زمنيًا، وشجرة قرار واضحة بين «مقاس» و«منفَّذ» و«مُصمَّم»، وأدوات توليد وثائق تقرأ من JSON فلا تنفصل النصوص عن القياس. |
| أين تدخل الأبحاث أعلاه؟ | (1) مزوّد التدفق: `OpticalFlowProvider` يمكن أن يستضيف RIFE/IFRNet/نماذج التدفق؛ (2) G-buffer عبر Sidecar؛ (3) الترقية إلى نماذج توليدية بعد إزالة عنق الزجاجة في النقل (upload/readback) وليس قبلها. |
| ما الذي لا يقوله كايروس؟ | لا يدّعي تفوّقًا إدراكيًا على النماذج المتعلَّمة، ولا يقدّم أرقام DLSS/FSSR، ولا يقارن على ألعاب حقيقية. القياسات على مشاهد تحليلية بمعيار PSNR/SSIM فقط. |

---

## 8. الاقتباس والملفات · Citation & files

- BibTeX: [`docs/references.bib`](references.bib) (35 entries)
- ترقيم المشروع: [`CITATION.cff`](../CITATION.cff)
- الملف البحثي الكامل: [`docs/KAIROS-Research-Dossier.pdf`](KAIROS-Research-Dossier.pdf) (DOCX متوفر)
- العرض التقديمي: [`docs/KAIROS-Presentation.pdf`](KAIROS-Presentation.pdf) (PPTX متوفر)
- الملف العربي الأصلي (نسخة محفوظة): [`docs/papers/KAIROS_Research_Papers_AR.pdf`](papers/KAIROS_Research_Papers_AR.pdf)
- الموقع البحثي: [shakerwork1.github.io/KAIROS-Engine](https://shakerwork1.github.io/KAIROS-Engine/)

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
