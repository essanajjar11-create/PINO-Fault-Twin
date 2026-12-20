# التوأم الرقمي الفيزيائي لخطوط نقل الطاقة الكهربائية: توثيق أطروحة الماجستير الكاملة
## A Zero-Calibration Transferable Physics-Informed Digital Twin (PINO)
### كلية الهندسة الميكانيكية والكهربائية — قسم هندسة الطاقة الكهربائية — جامعة دمشق (2026)

---

مرحباً بك في المستودع الأكاديمي الشامل لرسالة الماجستير المرجعية لمشروع:
> **"توأم رقمي فيزيائي قابل للتكيف والنقل دون إعادة معايرة لكشف وتصنيف وتحديد مواقع أعطال خطوط نقل الطاقة الكهربائية باستخدام مشغلات فورييه العصبية والتشابه اللابُعدي"**  
> *(A Zero-Calibration Transferable Physics-Informed Digital Twin for Fault Detection, Classification, and Location in Overhead Transmission Lines Based on Neural Operators and Dimensionless Similitude)*

تم إعداد هذا المجلد ليكون مرجعاً علمياً وأكاديمياً وهندسياً متكاملاً يزيد عن **200 صفحة أكاديمية قياسية**، ومفصلاً تفصيلاً دقيقاً وفق معايير كتابة الأطروحات الجامعية والدوريات العالمية (IEEE Transactions).

---

## الفهرس الأكاديمي التفاعلي لفصول وملحقات الأطروحة

### 1. الصفحات التمهيدية والمستخلص العام
- **[00. الصفحات التمهيدية والإقرار والإهداء والمستخلص وقوائم الرموز والأشكال](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/00_front_matter.md)**
  - صفحة العنوان الرسمية باللغتين العربية والإنكليزية.
  - إقرار الباحث وإجازة لجنة الحكم والمناقشة.
  - الإهداء، شكر وتقدير.
  - المستخلص الموسع بالعربية والإنكليزية.
  - الفهرس العام الشامل، وفهرس الأشكال (11 شكلاً)، وفهرس الجداول.
  - قائمة الرموز الرياضية والمصطلحات والاختصارات الدولية.

---

### 2. المتن الأكاديمي للأطروحة (الأبواب الاثنا عشر)

- **[الفصل الأول: المقدمة العامة والإطار المنهجي للبحث](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/01_chapter1_introduction_and_research_framework.md)**
  - مدخل تاريخي وتطوري لأنظمة حماية خطوط النقل.
  - تصنيف الأعطال الكهرومغناطيسية وتأثيراتها المتسلسلة.
  - معضلة عنق زجاجة المعايرة (The Calibration Bottleneck) والفجوة البحثية.
  - أهداف البحث، الفرضيات العلمية الأربع، والإسهامات المبتكرة.

- **[الفصل الثاني: الأسس الفيزيائية للظواهر الكهرومغناطيسية العابرة وموجات السير](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/02_chapter2_electromagnetic_transients_and_telegrapher_physics.md)**
  - نظرية المعاملات الموزعة واشتقاق معادلات التلغراف (Telegrapher's PDEs).
  - سرعة انتشار الموجات الكهرومغناطيسية ($v_{wave}$) وممانعة الموجة المميزة ($Z_c$).
  - حل دالمبير للموجات السائرة، مخططات بيولي الشبكية، والمركبات التماثلية ومعامل $k_0$.

- **[الفصل الثالث: معضلة عنق زجاجة المعايرة ونظرية التشابه اللابُعدي](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/03_chapter3_calibration_bottleneck_and_buckingham_similitude.md)**
  - تحليل أسباب انهيار الشبكات الكلاسيكية (CNN, LSTM) عند تغيير الخطوط.
  - مبرهنة باكنغهام باي والاشتقاق الرياضي للمجموعات اللابُعدية ($\xi, \tau, v^*, i^*, \rho_f$).
  - **الإثبات الرياضي لثبات ولا متغيرة معادلات التلغراف في الفضاء اللابُعدي**.
  - بنية محول التشابه اللابُعدي (`SimilitudeTransformer`) وحقن قنوات المركبة الصفرية ($v_0^*, i_0^*$).

- **[الفصل الرابع: نظرية المشغلات العصبية ومعمارية مشغل فورييه العصبي PINO](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/04_chapter4_neural_operators_and_pino_architecture.md)**
  - الانتقال من التعلم النقطي المنفصل إلى التعلم المشغلي اللانهائي (Operator Learning).
  - الالتفاف الطيفي في فضاء فورييه المستمر (`SpectralConv1d`) واستقلال الشبيكة.
  - معمارية التوأم الرقمي المزدوج الرأس (`PINOFaultTwin`) وتدفق التنسورات.
  - دالة الخسارة المتعددة الفيزيائية ($\mathcal{L}_{Multiphysics}$) وطبقة مرشح كالمان التكيفي.

- **[الفصل الخامس: النمذجة الديناميكية غير الخطية للقوس الكهربائي وأعطال الممانعة العالية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/05_chapter5_nonlinear_arcing_and_high_impedance_faults.md)**
  - طبيعة ومخاطر أعطال الممانعة العالية (HIF) وعجز المرحلات التقليدية.
  - حل معادلة ماير-كاسي الديناميكية المقترنة لناقلية القوس ($g_{arc}$).
  - محاكاة أكتاف العبور الصفري والتشوهات التوافقية الفردية (3rd & 5th Harmonics).
  - صياغة قيد القوس الكهربائي الفيزيائي $\mathcal{L}_{HIF}$.

- **[الفصل السادس: التكامل مع المحطات الرقمية الذكية وناقل المعالجة بمعيار IEC 61850](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/06_chapter6_smart_substations_and_iec61850_process_bus.md)**
  - بنية المحطات الرقمية وناقل المعالجة الرقمي (Process Bus).
  - إطارات عينات القيم المقاسة (Sampled Values - IEC 61850-9-2 / IEC 61869-9).
  - رسائل الفصل السريع GOOSE وآلية إعادة الإرسال الأسي.
  - التزامن الزمني فائق الدقة (IEEE 1588 PTP) وميزانية التأخير الشامل (استدلال CPU **$3.88\,\text{ms}$**، أمر فصل **$14.73\,\text{ms}$** شامل نافذة $8.0\,\text{ms}$، إخماد كلي **$34.73\,\text{ms}$**).

- **[الفصل السابع: الهندسة البرمجية، المعمارية التنفيذية، وهياكل الفئات والبيانات](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/07_chapter7_software_architecture_and_pipeline_implementation.md)**
  - فلسفة التصميم المعياري القابل للاشتقاق في بيئة PyTorch 2.0+.
  - تفصيل الحزم البرمجية: `src.physics`, `src.models`, `src.training`, `src.protection`, `src.utils`.
  - المخطط التنسوري الشامل للطبقات، ومحاكي المسافة، ومنظومة اختبارات الوحدات `tests/`.

- **[الفصل الثامن: الإعداد التجريبي، نماذج المقارنة المرجعية، وديناميكيات التدريب](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/08_chapter8_training_convergence_and_baseline_benchmarks.md)**
  - مواصفات خط التدريب المرجعي 220 kV Drake Single (L05).
  - توليد 4,400 عينة تدريب و 550 عينة تحقق متوازنة تغطي 11 فئة ومقاومات حتى $500\,\Omega$ وزوايا $0^\circ\text{–}360^\circ$ وضجيج $20\text{–}50\,\text{dB}$.
  - ديناميكيات التقارب التدريبي عبر 55 حقبة (الشكل 1) ومصفوفة الارتباك بدقة 100.0% على L05 (الشكل 2).
  - دور المركبة الصفرية التمييزي (الشكل 3) والمقارنة المرجعية الشاملة (الشكل 6).

- **[الفصل التاسع: التجربة المحورية: قابلية النقل دون إعادة معايرة عبر خطوط الجهد الفائق](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/09_chapter9_zero_shot_transferability_and_corridor_evaluation.md)**
  - تقييم التوأم المدرب على L05 عبر خمسة ممرات غير مرئية كلياً (L03, L10, L14, L18, L20؛ 132 kV إلى 765 kV؛ 220 عينة/ممر).
  - ثبات دقة PINO عند **100.00%** وخطأ موقع Non-HIF **1.90%** (**3.73%** إجمالاً شاملاً HIF حتى $500\,\Omega$) (الشكل 4).
  - الانهيار الكارثي لـ 1D-CNN الخام (**43.45%** دقة / **49.54%** MAE) وتدهور BiLSTM الخام (**91.82%** / **23.67%** MAE).
  - مخطط التشتت اللابُعدي لتحديد الموقع على L10 (الشكل 5) والتفسير الفيزيائي للنجاح.

- **[الفصل العاشر: تنسيق الحماية التكيفية، دراسات الاستئصال، وتحليل الحساسية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/10_chapter10_adaptive_protection_ablation_and_sensitivity.md)**
  - معالجة ظاهرة القصور في الوصول للمنطقة الأولى (80%) بخاصية رباعية تكيفية مثبّتة المفاعلة ($137\to 32$ على L05 و $54\to 15$ على L10 مع 0 تجاوز وصول) (الشكل 9).
  - كشف أعطال HIF تحت سلوك قوس ماير-كاسي بدقة **100.0%** وزمن كشف بالنافذة المنزلقة **2.5 ms** لعطل $250\,\Omega$ (الشكل 7).
  - دراسة الاستئصال المتكافئة الميزانية عبر الممرات الخمسة لتفكيك مساهمة كل مكون في المعمارية (الشكل 8).
  - تحليل الحساسية للضجيج، وزاوية الانطلاق ($0^\circ\text{–}360^\circ$)، وتغيرات تردد الشبكة.

- **[الفصل الحادي عشر: النشر التشغيلي اللحظي، المحاكاة عتادية المنظومة، والجاهزية الصناعية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/11_chapter11_realtime_deployment_hil_and_substation_readiness.md)**
  - العرض التوضيحي اللحظي المباشر لمحاكاة عطل خط L10 عبر 256 إطار SV ثنائي (109.26 km مقابل 107.50 km حقيقية، خطأ 0.70%) (الشكل 11).
  - التحديد اللحظي للبرج المصاب (**Tower #312**).
  - المخطط الزمني الكامل لإصدار أمر الفصل عبر ناقل المعالجة خلال **14.73 ms** وعزل العطل خلال **34.73 ms** (الشكل 10).
  - معمارية المحاكاة الحلقية العتادية (HIL via RTDS) ومؤشرات الاعتمادية (SAIDI/SAIFI).

- **[الفصل الثاني عشر: الاستنتاجات، الإسهامات العلمية المبتكرة، وآفاق البحث المستقبلي](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/12_chapter12_conclusions_and_future_directions.md)**
  - خلاصة الاستنتاجات العلمية والتحقق من فرضيات البحث الأربع.
  - القيود التقنية الحالية والتوصيات الهندسية لمصنعي أجهزة الوقاية.
  - آفاق التطوير المستقبلي: كابلات الجهد العالي المطمورة، شبكات HVDC، والشبكات ذاتية العلاج.

---

### 3. الملحقات والمراجع المعتمدة

- **[ملحق أ: الاشتقاقات الرياضية المفصلة وإثباتات المشغلات العصبية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/13_appendix_a_mathematical_proofs_and_derivations.md)**
- **[ملحق ب: الكتالوج الهندسي الشامل لقاعدة بيانات خطوط النقل العشرين](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/14_appendix_b_line_database_and_physical_catalogue.md)**
- **[ملحق ج: الدليل البرمجي الشامل للشيفرات وواجهات الاستدعاء (API Reference)](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/15_appendix_c_software_manual_and_api_reference.md)**
- **[ملحق د: التحليل الثنائي لإطارات معيار IEC 61850 واختبارات شبكات المحطات](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/16_appendix_d_iec61850_apdu_packets_and_telecom_benchmarks.md)**
- **[قائمة المراجع والمصادر العلمية الأكاديمية المعتمدة (Bibliography)](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/17_bibliography_and_references.md)**

---

## الرسوم البيانية والأشكال الأكاديمية (300 DPI Figures)

توجد جميع ملفات الأشكال التوضيحية المولدة بدقة نشر طباعية 300 DPI داخل المجلد الفرعي `figures/`:
1. `figures/01_training_convergence_curves.png`: منحنيات التقارب التدريبي لدوال الخسارة.
2. `figures/02_validation_confusion_matrix_11classes.png`: مصفوفة الارتباك للتحقق الداخلي على L05 (550 عينة) بدقة 100.0%.
3. `figures/03_zero_sequence_feature_discriminator.png`: التمايز الفيزيائي لقنوات المركبة الصفرية اللابُعدية.
4. `figures/04_zero_shot_corridors_comparison.png`: المقارنة المحورية للنقل الصفري (PINO مقابل النماذج المنافسة).
5. `figures/05_zero_shot_localization_scatter.png`: مخططات التشتت اللابُعدي لتحديد موقع العطل عبر الممرات الخمسة.
6. `figures/06_benchmarks_performance_comparison.png`: المقارنة المرجعية الشاملة للأداء وسرعة الاستدلال.
7. `figures/07_hif_dynamic_arc_detection.png`: كشف وتشخيص أعطال الممانعة العالية وديناميكا القوس.
8. `figures/08_ablation_study_breakdown.png`: تحليل الاستئصال المنهجي لمكونات المعمارية.
9. `figures/09_distance_relay_underreach_mitigation.png`: معالجة قصور الوصول للمرحل المسافي Mho.
10. `figures/10_iec61850_process_bus_timeline.png`: التسلسل الزمني اللحظي لناقل المعالجة IEC 61850.
11. `figures/11_live_demo_transient.png`: أشكال موجات العرض التوضيحي المباشر على L10 (109.26 km، البرج #312).

---
