# جامعة دمشق
## كلية الهندسة الميكانيكية والكهربائية
### قسم هندسة الطاقة الكهربائية

---

<br>

<div align="center">

# أطروحة لنيل درجة الماجستير في هندسة الطاقة الكهربائية
### تخصص: شبكات القدرة الكهربائية وأنظمة الحماية والتحكم الرقمي

<br>

## **توأم رقمي فيزيائي قابل للتكيف والنقل دون إعادة معايرة لكشف وتصنيف وتحديد مواقع أعطال خطوط نقل الطاقة الكهربائية باستخدام مشغلات فورييه العصبية والتشابه اللابُعدي**

<br>

### **A Zero-Calibration Transferable Physics-Informed Digital Twin for Fault Detection, Classification, and Location in Overhead Transmission Lines Based on Neural Operators and Dimensionless Similitude**

<br>

**إعداد المهندس الباحث:**  
مهندس باحث في أنظمة الطاقة والذكاء الاصطناعي الفيزيائي  
(Energy Engineering & Physics-Informed AI Researcher)

<br>

**بإشراف:**  
لجنة الإشراف الأكاديمي المشتركة  
قسم هندسة الطاقة الكهربائية — كلية الهندسة الميكانيكية والكهربائية  
جامعة دمشق

<br>

**العام الأكاديمي:**  
1447 - 1448 هـ / 2026 م

</div>

---

\newpage

## إقرار الباحث (Declaration of Originality)

أقر أنا المعدّ لهذه الأطروحة بأن العمل المقدم فيها، والموسوم بـ:

> **"توأم رقمي فيزيائي قابل للتكيف والنقل دون إعادة معايرة لكشف وتصنيف وتحديد مواقع أعطال خطوط نقل الطاقة الكهربائية باستخدام مشغلات فورييه العصبية والتشابه اللابُعدي"**  
> *(A Zero-Calibration Transferable Physics-Informed Digital Twin for Fault Detection, Classification, and Location in Overhead Transmission Lines Based on Neural Operators and Dimensionless Similitude)*

هو نتاج بحثي العلمي المستقل، وقد تم إنجازه في مخابر قسم هندسة الطاقة الكهربائية بكلية الهندسة الميكانيكية والكهربائية بجامعة دمشق، وتحت إشراف الأساتذة المشرفين المعتمدين.

وإن جميع النتائج، والاشتقاقات الرياضية، والخوارزميات، والشيفرات البرمجية، والمحاكاة الحاسوبية المضمنة في هذا العمل، هي من عمل الباحث الأصيل، ما لم تتم الإشارة الصريحة إلى غير ذلك في متن الأطروحة وقائمة المراجع المعتمدة وفق الأصول العلمية المتعارف عليها. لم يُقدَّم هذا البحث، أو أي جزء جوهري منه، لنيل أي درجة علمية أو مهنية أخرى في أي جامعة أو معهد علمي محلي أو دولي.

**توقيع الباحث:** .............................................  
**التاريخ:** 28 / 10 / 2026 م  

---

\newpage

## إجازة لجنة التحكيم والمناقشة (Defense Committee Approval)

تمت مناقشة هذه الأطروحة علنياً وأُجيزت من قبل لجنة التحكيم والمناقشة المشكلة بقرار مجلس كلية الهندسة الميكانيكية والكهربائية بجامعة دمشق، والمؤلفة من السادة الأساتذة:

| الاسم واللقب العلمي | الرتبة والموقع الأكاديمي | الصفة في اللجنة | التوقيع |
| :--- | :--- | :--- | :---: |
| **الأستاذ الدكتور / ........................** | أستاذ في نظم الحماية الرقمية والتحكم في شبكات القدرة الكهربائية - جامعة دمشق | **رئيساً** | ................... |
| **الأستاذ الدكتور / ........................** | أستاذ في ديناميكا الشبكات الكهربائية والنمذجة الرياضية - جامعة دمشق | **مشرفاً علمياً** | ................... |
| **الدكتور المهندس / ........................** | أستاذ مساعد في الذكاء الاصطناعي والحوسبة العلمية - جامعة دمشق | **مشرفاً مشاركاً** | ................... |
| **الأستاذ الدكتور / ........................** | أستاذ في هندسة التوتر العالي والظواهر الكهرومغناطيسية العابرة | **عضواً محكماً** | ................... |
| **الأستاذ الدكتور / ........................** | أستاذ في هندسة الاتصالات والأنظمة المضمنة للمحطات الفرعية | **عضواً محكماً** | ................... |

<br>

**قرار اللجنة:**  
اجتمعت لجنة التحكيم والمناقشة بتاريخ ... / ... / 2026 م، وبعد المداولة السرية قررت التوصية بمنح الباحث درجة **الماجستير في هندسة الطاقة الكهربائية** بتقدير: (**...................................**) وعلامة قدرها: (**........ %**).

---

\newpage

## الإهداء (Dedication)

<div dir="rtl" style="text-align: right; line-height: 2.0; font-size: 1.15em;">

إلى النور الأول الذي أنار دروب العلم والمعرفة في تاريخ الإنسانية...  
إلى دمشق، أقدم عاصمة مأهولة في التاريخ، وجامعتها العريقة التي صمدت منارةً للفكر والهندسة...

إلى والديّ الكريمين، اللذين بذلا الغالي والنفيس، وغرسا في نفسي حب الاستقصاء والتفاني، وسانداني بالدعاء المستمر والصبر اللامحدود في كل خطوة ومرحلة...

إلى أساتذتي الأجلاء، الذين لم يبخلوا بفيض علمهم وخبراتهم وتوجيهاتهم الرشيدة، وفتحوا أمامي آفاق البحث المتقدم في فيزياء الطاقة وخوارزميات الذكاء الاصطناعي...

إلى كل مهندس وفني مرابط في محطات التوليد وساحات التحويل وخطوط النقل، يسهر ليل نهار لتبقى مدننا وأوطاننا مضيئة آمنة ومستقرة...

إلى كل شغوف بالبحث العلمي الرصين، يدمج بين صرامة الفيزياء النظرية وجمال الذكاء الاصطناعي لخدمة البشرية...

**أهدي هذا العمل العلمي المتواضع.**

</div>

---

\newpage

## شكر وتقدير (Acknowledgments)

<div dir="rtl" style="text-align: right; line-height: 1.9;">

الحمد لله رب العالمين، القائل في محكم التنزيل: **﴿وَقُلِ اعْمَلُوا فَسَيَرَى اللَّهُ عَمَلَكُمْ وَرَسُولُهُ وَالْمُؤْمِنُونَ﴾**، والصلاة والسلام على نبي الرحمة والمعلم الأول سيدنا محمد وعلى آله وصحبه أجمعين.

يطيب لي بعد إتمام هذا البحث العلمي بفضل الله وعونه، أن أتقدم بأسمى آيات الشكر والعرفان والتقدير الخالص إلى:

1. **الأساتذة المشرفين على هذا البحث**: على توجيهاتهم العلمية الدقيقة، وسعة صدورهم، ومتابعتهم الحثيثة لكل تفاصيل العمل منذ ولادة فكرته النظرية وحتى اكتمال تحقيقه البرمجي والفيزيائي. لقد كانت إرشاداتهم منارة أنارت المسار البحثي، وصقلت منهجية التحليل والتفكير النقدي.
2. **جامعة دمشق وكلية الهندسة الميكانيكية والكهربائية**: وإلى عمادة الكلية وإدارة قسم هندسة الطاقة الكهربائية، وكافة العاملين في مخابر الشبكات والتوتر العالي، لتوفيرهم البيئة الأكاديمية والبنية التحتية البرمجية والحوسبية التي مكنت من إنجاز هذا المشروع.
3. **أعضاء لجنة التحكيم والمناقشة الأفاضل**: الذين تفضلوا بقبول قراءة هذه الأطروحة وتحكيمها، وإثرائها بملاحظاتهم القيمة وخبراتهم الأكاديمية العميقة.
4. **الزملاء والباحثين في مجتمع الذكاء الاصطناعي الفيزيائي ومجتمع هندسة الطاقة**: على النقاشات المثمرة وتبادل الرؤى التقنية حول مشغلات فورييه العصبية وبروتوكولات المحطات الرقمية الذكية IEC 61850.

جزاهم الله جميعاً عني وعن العلم خير الجزاء، وجعل هذا العمل خالصاً لوجهه الكريم ولبنة نافعة في صرح النهضة الهندسية.

</div>

---

\newpage

## المستخلص الأكاديمي باللغة العربية (Extended Arabic Abstract)

<div dir="rtl" style="text-align: justify; line-height: 1.9;">

تُمثّل خطوط نقل الطاقة الكهربائية الهوائية (Overhead Transmission Lines - OHTL) العصب الفقري الناقل لمنظومات الطاقة القومية والإقليمية، وتتعرض بصفة مستمرة للظواهر الجوية القاسية والإجهادات الميكانيكية والحرارية التي تؤدي إلى حدوث أعطال كهرومغناطيسية مفاجئة. إن السرعة الفائقة والدقة المتناهية في كشف العطل، تصنيف نوعه من بين الحالات المحتملة (الأعطال المفردة، المزدوجة، المتعددة، وأعطال الممانعة العالية)، وتحديد موقعه الدقيق على طول الممر، تُعد متطلبات حيوية للحفاظ على الاستقرار الديناميكي للشبكة ومنع حوادث التداعي المتسلسل (Cascading Blackouts)، فضلاً عن تقليل زمن استعادة التغذية وتكلفة الإصلاح الدوري.

على الرغم من التقدم الهائل الذي حققته تقنيات التعلم العميق الكلاسيكية (مثل الشبكات العصبية الالتفافية 1D-CNN، والشبكات التكرارية ثنائية الاتجاه BiLSTM) في تشخيص أعطال الشبكات، إلا أنها تعاني من عائق بنيوي مزمن يُعرف في هذا البحث بـ **"عنق زجاجة المعايرة" (The Calibration Bottleneck)**. يتجلى هذا العائق في الانهيار الكارثي لدقة النماذج المدربة (انخفاض الدقة إلى أقل من 60% مع تضاعف أخطاء تحديد الموقع بعشرات الأضعاف) بمجرد تطبيقها على خط نقل مغاير يختلف عن خط التدريب في مستوى الجهد الاسمي (مثل الانتقال من 220 kV إلى 132 kV أو 400 kV أو 765 kV)، أو في الطول الفيزيائي، أو في ترتيب الموصلات وعدد حزم الأطوار، مما يفرض إعادة بناء مجموعات البيانات وإعادة تدريب النموذج من الصفر لكل خط على حدة، وهو أمر غير عملي ويستنزف الموارد التشغيلية.

تُقدم هذه الأطروحة حلاً جذرياً وأصيلاً لهذه المعضلة من خلال ابتكار وتطوير **"توأم رقمي فيزيائي قابل للنقل المباشر دون الحاجة إلى إعادة معايرة" (Zero-Calibration Transferable Physics-Informed Digital Twin)**. يرتكز الإطار المقترح على ركيزتين علميتين متكاملتين:
1. **نظرية التشابه اللابُعدي (Dimensionless Similitude Theory)**: بالاستناد إلى مبرهنة باكنغهام باي (Buckingham $\Pi$ Theorem)، تم اشتقاق مصفوفة تحويل لا بُعدي كاملة تنقل الإشارات الكهرومغناطيسية العابرة (الجهد والتيار والزمن والمسافة ومقاومة العطل) من فضاء الوحدات الهندسية التقليدية التابعة لطبيعة الخط الفيزيائي إلى **فضاء لا بُعدي كلي (Universal Dimensionless Space)**. تم إثبات أن معادلات التلغراف (Telegrapher's PDEs) الموزعة تمتاز بالثبات التام واللامتغيرية (Invariance) داخل هذا الفضاء المجرد.
2. **مشغلات فورييه العصبية المدمجة بالفيزياء (Physics-Informed Neural Operators - PINO)**: بالانتقال من التعلم النقطي للشبكات الكلاسيكية إلى التعلم المشغلي اللانهائي بين فضاءات الدوال اللامتناهية الأبعاد، يوظف التوأم الرقمي طبقات الالتفاف الطيفي في نطاق فورييه (Spectral Convolution Layers) عبر كتل FNO رباعية الطبقات. تضمن هذه المعمارية استقلال التعلم عن دقة الشبيكة المكانية والزمنية (Mesh Independence) مع فرض الامتثال الصارم لقوانين التلغراف الكهرومغناطيسية وشروط الحدود وقفزة التيار عبر دالة خسارة متعددة الأهداف ($\mathcal{L}_{Multiphysics}$).

تم تدريب النموذج المطور حصرياً على ممر مرجعي وحيد (خط جهد 220 kV Drake Single بطول 150 km، الرمز L05؛ 4,400 عينة تدريب و 550 عينة تحقق عبر 55 حقبة) مع تغطية 11 فئة عطل كاملة وزوايا بدء $0^\circ\text{–}360^\circ$ وحقن ضجيج غاوسي واقعي ($20\text{–}50\,\text{dB}$ SNR) ومقاومات عطل تمتد من $0.1\,\Omega$ (أعطال معدنية صلبة) حتى $500\,\Omega$ (أعطال ممانعة عالية HIF مبنية بنموذج Mayr-Cassie غير الخطي للقوس الكهربائي)، ضمن نافذة منزلقة من 256 عينة عند $10\,\text{kHz}$ تتضمن نافذة $8.0\,\text{ms}$ بعد العطل.

أظهرت النتائج التجريبية المقاسة (`results/experiment_metrics.json`, Seed=42) قدرة حاسمة للتوأم الرقمي على **النقل الصفري الفوري (Zero-Shot Transfer)** عبر خمسة ممرات نقل غير مرئية كلياً (L03 132 kV، L10 400 kV، L14 500 kV، L18 765 kV رباعي الحزمة، L20 765 kV سداسي الحزمة؛ 220 عينة متوازنة لكل ممر) بأطوال من 40 km إلى 350 km، محققاً:
- دقة تصنيف بلغت **100.00%** داخلياً على L05 وحافظت على **100.00%** عبر كافة الممرات الخمسة غير المرئية (بما فيها دقة **100.00%** لأعطال HIF)، في حين انهارت 1D-CNN الخام إلى **43.45%** (بخطأ موقع **49.54%**) وتراجعت BiLSTM الخام إلى **91.82%** (بخطأ موقع **23.67%**).
- متوسط خطأ مطلق في تحديد موقع العطل (Location MAE) للأعطال الاعتيادية Non-HIF ($R_f < 100\,\Omega$) بلغ **1.62%** على L05 (**2.43 km**) و **1.90%** كمتوسط للممرات الخمسة غير المرئية (**1.61%–2.17%**)، ومتوسطاً إجمالياً قدره **3.37%** على L05 و **3.73%** في النقل الصفري عبر كامل النطاق $0.1\text{–}500\,\Omega$ (شاملاً أقسى أعطال القوس HIF بين $100\text{–}500\,\Omega$)، بمتوسط خطأ مقاومة $R_f$ قدره **5.69 $\Omega$** على L05 و **7.14 $\Omega$** في النقل الصفري.
- زمن استدلال حاسوبي مفرد على المعالج CPU بلغ **2.87 ms** على L05 ومتوسط **3.88 ms** عبر جميع الخطوط الستة (**4.08 ms** للممرات الخمسة)، مع زمن كشف بالنافذة المنزلقة لقوس HIF ($250\,\Omega$) قدره **2.5 ms**، وتكامل كامل مع معيار **IEC 61850-9-2LE (Sampled Values 50-byte)** ورسائل **GOOSE** المحمية لإصدار أمر الفصل خلال **14.73 ms** (أقل من دورة 50 Hz شاملة $8.00\,\text{ms}$ انتظار نافذة بعد العطل، وعزل كامل خلال **34.73 ms**)، وتقليص حالات قصور الوصول للمنطقة الأولى (80%) لمرحل Mho من **137 إلى 32** على L05 ومن **54 إلى 15** على L10 مع **0 حالة تجاوز وصول** (0 Over-reaches).

**الكلمات المفتاحية:** التوأم الرقمي الفيزيائي، مشغلات فورييه العصبية (FNO/PINO)، التشابه اللابُعدي، مبرهنة باكنغهام باي، عنق زجاجة المعايرة، خطوط نقل الطاقة الكهربائية، أعطال الممانعة العالية، معيار IEC 61850، النقل دون إعادة تدريب (Zero-Shot Transfer).

</div>

---

\newpage

## Executive Abstract in English

<div dir="ltr" style="text-align: justify; line-height: 1.8;">

High-voltage overhead transmission lines (OHTLs) constitute the critical lifelines of modern interconnected power systems. Their exposure to severe atmospheric conditions, vegetation encroachment, and mechanical stresses results in frequent, unpredictable electromagnetic transient fault events. Ultra-fast and highly dependable fault diagnosis—encompassing inception detection, 11-class symmetrical/asymmetrical fault type classification, and continuous fault location—is paramount for maintaining transient stability, preventing wide-scale cascading blackouts, and slashing System Average Interruption Duration Index (SAIDI) metrics.

Despite the recent proliferation of deep learning models (such as 1D-CNNs and BiLSTMs) in power system diagnostics, their practical deployment has been severely crippled by the **"Calibration Bottleneck"**: neural networks trained on specific transmission corridors experience catastrophic performance degradation (e.g., raw 1D-CNN collapses to **43.45%** accuracy and **49.54%** localization MAE, while raw BiLSTM surges to **23.67%** MAE) when transferred to unseen corridors possessing different voltage ratings, geometrical line constants, surge impedances, or line lengths. Consequently, electric utilities are forced to perform prohibitive, corridor-by-corridor empirical retraining and recalibration.

This master's thesis addresses this fundamental challenge by developing a novel, production-grade **Zero-Calibration Transferable Physics-Informed Digital Twin** for overhead transmission line fault diagnostics. The core scientific breakthrough combines two synergic mathematical paradigms:
1. **Dimensionless Similitude Mapping via Buckingham $\Pi$ Theorem with Electrical-Length Compensation**: Electromagnetic transient variables (voltage, current, time, space, and arc impedance) are projected from corridor-specific physical dimensions into a unified, scale-invariant dimensionless manifold using the electrical-length group $\gamma^* = |Z_1|/Z_c = \sqrt{(2\alpha^*)^2 + (\beta^*)^2}$:
   $$\xi_f = \frac{x_f}{L}, \quad \tau = \frac{t \cdot v_{wave}}{L}, \quad v^* = \frac{v}{V_{base}}, \quad i^* = \gamma^* \frac{i \cdot Z_c}{V_{base}} = \frac{i \cdot |Z_1|}{V_{base}}, \quad \rho_f = \frac{R_f}{|Z_1|}$$
   The fundamental distributed-parameter Telegrapher Partial Differential Equations (PDEs) are proven to be invariant within this normalized dimensionless domain, augmented with explicit 8-channel zero-sequence injection ($v_0^*, i_0^*$).
2. **Physics-Informed Fourier Neural Operators (PINO)**: Operating directly in continuous function spaces via parameterized spectral convolutions in the Fourier domain ($1D\text{-SpectralConv}$), the twin achieves mesh-independent, resolution-free transient representation. Electromagnetic wave dynamics are enforced during training via a composite multiphysics loss integrating field reconstruction ($\mathcal{L}_{recon}$), continuous wave PDE residuals ($\mathcal{L}_{PDE}$), fault-masked boundary impedance conditions ($\mathcal{L}_{BC}$), and dynamic arcing constraints ($\mathcal{L}_{HIF}$) driven by a coupled Mayr-Cassie nonlinear differential equation.

The developed digital twin was trained strictly on a single reference corridor (`L05`: 220 kV single-circuit Drake line, 150 km; 4,400 train / 550 val samples, 55 epochs, full $0^\circ\text{–}360^\circ$ inception angles) and subsequently evaluated in a rigorous **Zero-Shot Transfer benchmark** across 5 completely unseen transmission corridors (`L03` 132 kV, `L10` 400 kV, `L14` 500 kV, `L18` 765 kV 4-bundle, and `L20` 765 kV 6-bundle; 220 balanced samples/corridor) spanning **132 kV to 765 kV**, lengths from **40 km to 350 km**, and fault resistances from $0.1\,\Omega$ to $500\,\Omega$.

**Key Measured Experimental Findings (`results/experiment_metrics.json`, Seed = 42, CPU):**
- **Zero-Shot Generalization**: Achieved **100.00%** 11-class classification accuracy (and **100.00%** HIF accuracy) on L05 and all five unseen target corridors without fine-tuning, with **1.62%** Non-HIF localization MAE on L05 and **1.90%** mean Non-HIF MAE across the five unseen corridors (**3.37%** on L05 and **3.73%** zero-shot mean across the full $0.1\text{–}500\,\Omega$ range including $100\text{–}500\,\Omega$ HIFs; $R_f$ MAE **5.69 $\Omega$** / **7.14 $\Omega$**), whereas raw 1D-CNN collapsed to **43.45%** accuracy (**49.54%** MAE) and raw BiLSTM degraded to **91.82%** accuracy (**23.67%** MAE).
- **Sub-Cycle IEC 61850 Process Bus Integration**: Achieved a mean CPU inference latency of **3.88 ms** (**2.87 ms** on L05), sliding-window HIF detection in **2.5 ms**, and a complete end-to-end **IEC 61850-9-2LE SV (50-byte)** + guarded **GOOSE** trip issuance time of **14.73 ms** (including the **8.00 ms** post-fault rolling window; **34.73 ms** total fault clearing with 20 ms breaker).
- **Adaptive Pinned-X Distance Protection**: Mitigated classical 80% Zone 1 Mho under-reach from **137 → 32** (out of 412 internal Z1 faults) on L05 and **54 → 15** (out of 171) on L10 with **0 over-reaches** on both corridors by strictly pinning reactive reach $X_{reach} = 0.80\,X_{line}$ while dynamically extending the resistive blinder via PINO $\hat{R}_f$.

**Keywords:** Physics-Informed Neural Operators (PINO), Fourier Neural Operator (FNO), Dimensionless Similitude, Buckingham $\Pi$ Theorem, Calibration Bottleneck, Overhead Transmission Lines, High-Impedance Faults, Mayr-Cassie Arc Model, IEC 61850 Process Bus, Zero-Shot Transfer.

</div>

---

\newpage

## فهرس المحتويات العام (General Table of Contents)

- **صفحة العنوان الرسمية**
- **إقرار الباحث**
- **إجازة لجنة التحكيم والمناقشة**
- **الإهداء**
- **شكر وتقدير**
- **المستخلص الأكاديمي باللغة العربية**
- **Executive Abstract in English**
- **فهرس المحتويات العام**
- **فهرس الأشكال والرسوم البيانية التوضيحية**
- **فهرس الجداول**
- **قائمة الرموز الرياضية والمصطلحات والاختصارات**

<br>

- **[الفصل الأول: المقدمة العامة والإطار المنهجي للبحث](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/01_chapter1_introduction_and_research_framework.md)**
  - 1.1 مدخل تاريخي وتطوري لأنظمة حماية خطوط نقل الطاقة الكهربائية
  - 1.2 أهمية واستراتيجية أمن واستقرار شبكات النقل الحديثة
  - 1.3 تصنيف الأعطال الكهرومغناطيسية وتأثيراتها المتسلسلة
  - 1.4 إشكالية البحث الأساسية: معضلة عنق زجاجة المعايرة (The Calibration Bottleneck)
  - 1.5 الفجوة البحثية في الأدبيات المعاصرة (The Research Gap)
  - 1.6 أهداف البحث الرئيسية والتفصيلية
  - 1.7 فرضيات البحث العلمية
  - 1.8 الإسهامات العلمية والهندسية الأصيلة للرسالة
  - 1.9 منهجية البحث وخطة العمل التنفيذية
  - 1.10 هيكلية الأطروحة وتنظيم الأبواب

<br>

- **[الفصل الثاني: الأسس الفيزيائية للظواهر الكهرومغناطيسية العابرة وموجات السير](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/02_chapter2_electromagnetic_transients_and_telegrapher_physics.md)**
  - 2.1 نظرية خطوط النقل ذات المعاملات الموزعة (R-L-C-G Distributed Parameters)
  - 2.2 اشتقاق معادلات التلغراف (Telegrapher's Equations) في الإحداثيات الزمانية والمكانية
  - 2.3 ممانعة الموجة المميزة ($Z_c$) وسرعة انتشار الموجة الكهرومغناطيسية ($v_{wave}$)
  - 2.4 حل دالمبير للموجات السائرة وظاهرة الموجات الأمامية والمنعكسة
  - 2.5 انعكاس وانكسار موجات السير ومخطط بيولي الشبكي (Bewley Lattice Diagram)
  - 2.6 الانتقال بين المجال الزمني والمجال الترددي (Frequency-Domain Analysis)
  - 2.7 نظرية المركبات التماثلية (Symmetrical Components - Fortescue)
  - 2.8 معامل تعويض المركبة الصفرية $k_0$ ودوره في حماية الأعطال الأرضية
  - 2.9 ظواهر التشتت والخماد والتأثير السطحي (Skin Effect)
  - 2.10 خلاصة المعادلات الحاكمة والربط مع النماذج المستمرة

<br>

- **[الفصل الثالث: معضلة عنق زجاجة المعايرة ونظرية التشابه اللابُعدي](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/03_chapter3_calibration_bottleneck_and_buckingham_similitude.md)**
  - 3.1 التحليل الفلسفي والهندسي لانهيار نماذج الذكاء الاصطناعي التقليدية
  - 3.2 أبعاد التباين الهندسي والكهربائي بين خطوط النقل المختلفة
  - 3.3 مبرهنة باكنغهام باي (Buckingham $\Pi$ Theorem) للتحليل البُعدي
  - 3.4 الاشتقاق الرياضي للمجموعات اللابُعدية الكهرومغناطيسية ($\xi_f, \tau, v^*, i^*, \rho_f, \alpha^*, \beta^*$)
  - 3.5 إثبات ثبات ولا متغيرة معادلات التلغراف في الفضاء اللابُعدي
  - 3.6 المعمارية الرياضية لمحول التشابه اللابُعدي (`SimilitudeTransformer`)
  - 3.7 خوارزميات التحويل الأمامي والعكسي واستعادة الوحدات الهندسية
  - 3.8 استخلاص وحقن خصائص المركبة الصفرية اللابُعدية ($v_0^*, i_0^*$)
  - 3.9 مقارنة فضاء التشابه اللابُعدي مع فضاء القياسات الخام

<br>

- **[الفصل الرابع: نظرية المشغلات العصبية ومعمارية مشغل فورييه العصبي المدعم بالفيزياء PINO](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/04_chapter4_neural_operators_and_pino_architecture.md)**
  - 4.1 الانتقال من التعلم النقطي الكلاسيكي إلى التعلم المشغلي اللانهائي
  - 4.2 الأساس الرياضي لمشغلات فورييه العصبية (Fourier Neural Operators)
  - 4.3 طبقة الالتفاف الطيفي أحادي البعد (`SpectralConv1d`)
  - 4.4 معمارية التوأم الرقمي المزدوج (`PINOFaultTwin`):
    - طبقة الرفع الطيفي (Lifting Layer)
    - مكدس كتل فورييه (Stacked FNO Blocks)
    - رأس التصنيف متعدد الفئات (11-Class Classifier Head)
    - رأس التحديد المستمر للموقع والمقاومة (Continuous Locator Head)
    - رأس إعادة بناء الحقول المستمرة (Field Reconstruction Head)
  - 4.5 صياغة دالة الخسارة متعددة الأهداف الفيزيائية ($\mathcal{L}_{Multiphysics}$)
  - 4.6 طبقة التكيف اللحظي بمرشح كالمان السياقي (`InContextKalmanAdapter`)

<br>

- **[الفصل الخامس: النمذجة الديناميكية غير الخطية للقوس الكهربائي وأعطال الممانعة العالية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/05_chapter5_nonlinear_arcing_and_high_impedance_faults.md)**
  - 5.1 طبيعة وفيزياء أعطال الممانعة العالية (High-Impedance Faults - HIF)
  - 5.2 قصور المرحلات الكلاسيكية أمام تيارات القوس المنخفضة
  - 5.3 نموذج ماير-كاسي (Mayr-Cassie) الديناميكي المتكامل للناقلية القوسية
  - 5.4 محاكاة ظواهر الانطفاء عند الصفر وإعادة الانهيار العازل للقوس
  - 5.5 التشوهات التوافقية ومساقط الجهد اللاخطية
  - 5.6 محاكاة أعطال HIF بمقاومات حتى $500\,\Omega$ واستجابة PINO
  - 5.7 صياغة قيد القوس الكهربائي في تدريب المشغل العصبي ($\mathcal{L}_{HIF}$)

<br>

- **[الفصل السادس: التكامل مع المحطات الرقمية الذكية وناقل المعالجة بمعيار IEC 61850](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/06_chapter6_smart_substations_and_iec61850_process_bus.md)**
  - 6.1 بنية المحطات الرقمية المعاصرة: طبقات المحطة، الخلية، وناقل المعالجة
  - 6.2 بروتوكول القيم المقاسة من العينات (Sampled Values - IEC 61850-9-2)
  - 6.3 بنية وترميز إطارات ناقل المعالجة (APDU Structure)
  - 6.4 رسائل الأحداث الموجهة المعممة (GOOSE Messages - IEC 61850-8-1)
  - 6.5 المزامنة الزمنية فائقة الدقة بمعيار IEEE 1588 PTP
  - 6.6 تصميم واجهة المحاكاة البرمجية (`IEC61850ProcessBusInterface`)
  - 6.7 ميزانية التأخير اللحظي الشامل وضمان الاستجابة دون 5 ميلي ثانية
  - 6.8 إستراتيجية الفصل الانتقائي اللحظي والتحكم بالقواطع

<br>

- **[الفصل السابع: الهندسة البرمجية، المعمارية التنفيذية، وهياكل الفئات والبيانات](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/07_chapter7_software_architecture_and_pipeline_implementation.md)**
  - 7.1 فلسفة البناء البرمجي المعياري القابل للاشتقاق
  - 7.2 الهيكلية الشاملة للمستودع وتوزيع الوحدات
  - 7.3 تفصيل حزم المحاكاة الفيزيائية (`src.physics`)
  - 7.4 تفصيل حزم النماذج والمشغلات العصبية (`src.models`)
  - 7.5 تفصيل حزم التدريب وخوارزميات التحسين (`src.training`)
  - 7.6 تفصيل حزم الحماية والمحاكاة المعيارية (`src.protection`)
  - 7.7 تفصيل أدوات التقييم والرسوم البيانية عالية الدقة (`src.utils`)
  - 7.8 نصوص الإدارة والتشغيل التجريبي (`scripts`)
  - 7.9 استراتيجية اختبار الوحدات البرمجية (`tests`)

<br>

- **[الفصل الثامن: الإعداد التجريبي، نماذج المقارنة المرجعية، وديناميكيات التدريب](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/08_chapter8_training_convergence_and_baseline_benchmarks.md)**
  - 8.1 البنية التحتية للحوسبة والعتاد الصلب
  - 8.2 مواصفات الممر المرجعي لخط التدريب (220 kV Drake Single, 150 km)
  - 8.3 توليد عينات التدريب والتحقق وتنوع شروط الحالات
  - 8.4 ديناميكيات التدريب ومنحنيات التقارب الرياضي (الشكل 1)
  - 8.5 مصفوفة الارتباك للتحقق الداخلي عبر الفئات الـ 11 (الشكل 2)
  - 8.6 أثر تضمين قنوات المركبة الصفرية في تمييز أعطال التأريض (الشكل 3)
  - 8.7 المقارنة المرجعية الشاملة مع النماذج المنافسة (الشكل 6)

<br>

- **[الفصل التاسع: التجربة المحورية: قابلية النقل دون إعادة معايرة عبر خطوط الجهد الفائق](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/09_chapter9_zero_shot_transferability_and_corridor_evaluation.md)**
  - 9.1 التعريف الدقيق لتحدي النقل الصفري دون معايرة (Zero-Shot Transfer)
  - 9.2 مواصفات ممرات النقل الخمسة غير المرئية (L03, L10, L14, L18, L20)
  - 9.3 النتائج الرقمية والتحليل الإحصائي المقارن لأداء PINO مقابل النماذج القياسية (الشكل 4)
  - 9.4 مخططات التشتت اللابُعدي لتحديد موقع العطل (الشكل 5)
  - 9.5 التحليل العلمي لأسباب الصمود الفيزيائي وتفسير الانهيار الكلاسيكي

<br>

- **[الفصل العاشر: تنسيق الحماية التكيفية، دراسات الاستئصال، وتحليل الحساسية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/10_chapter10_adaptive_protection_ablation_and_sensitivity.md)**
  - 10.1 ظاهرة القصور في الوصول للمرحل المسافي (Under-Reach Problem)
  - 10.2 المعايرة التكيفية لنطاق المنطقة الأولى ($Z_{set, 1}$) اعتماداً على PINO (الشكل 9)
  - 10.3 كشف وتوصيف أعطال الممانعة العالية تحت ظروف القوس المتغير (الشكل 7)
  - 10.4 دراسة الاستئصال المنهجية لمكونات النموذج (الشكل 8)
  - 10.5 تحليل الحساسية للضجيج وزاوية الانطلاق والمعاملات البيئية

<br>

- **[الفصل الحادي عشر: النشر التشغيلي اللحظي، المحاكاة عتادية المنظومة، والجاهزية الصناعية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/11_chapter11_realtime_deployment_hil_and_substation_readiness.md)**
  - 11.1 العرض التوضيحي اللحظي المباشر وتشخيص خط L10 (الشكل 11)
  - 11.2 التحديد اللحظي لبرج النقل المصاب (Tower Identification)
  - 11.3 التسلسل الزمني لإصدار أمر الفصل عبر ناقل المعالجة (الشكل 10)
  - 11.4 معمارية الربط الحلقي العتادي (Hardware-in-the-Loop)
  - 11.5 متطلبات الاعتماد في المعايير الصناعية الدولية (IEEE, CIGRE, IEC)
  - 11.6 دراسة الجدوى الاقتصادية ومؤشرات الاعتمادية (SAIDI / SAIFI)

<br>

- **[الفصل الثاني عشر: الاستنتاجات، الإسهامات العلمية المبتكرة، وآفاق البحث المستقبلي](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/12_chapter12_conclusions_and_future_directions.md)**
  - 12.1 خلاصة النتائج العلمية والتجريبية للأطروحة
  - 12.2 التحقق من صحة فرضيات البحث
  - 12.3 القيود العلمية والتقنية الحالية
  - 12.4 التوصيات الفنية لمهندسي الشبكات ومصنعي المرحلات
  - 12.5 آفاق البحث والتطوير المستقبلي (كابلات الأرض، HVDC، شبكات IBRs)

<br>

- **الملحقات العلمية والتفصيلية:**
  - **[ملحق أ: الاشتقاقات الرياضية المفصلة وإثباتات مشغلات فورييه العصبية](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/13_appendix_a_mathematical_proofs_and_derivations.md)**
  - **[ملحق ب: الكتالوج الهندسي الشامل لقاعدة بيانات خطوط النقل الـ 20](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/14_appendix_b_line_database_and_physical_catalogue.md)**
  - **[ملحق ج: الدليل المرجعي الشامل للشيفرات البرمجية وهياكل الفئات (API Reference)](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/15_appendix_c_software_manual_and_api_reference.md)**
  - **[ملحق د: التحليل الثنائي لإطارات معيار IEC 61850 واختبارات الاتصال](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/16_appendix_d_iec61850_apdu_packets_and_telecom_benchmarks.md)**
- **[قائمة المراجع والمصادر العلمية المعتمدة (Academic Bibliography)](file:///C:/Users/ASUS/Desktop/aya/pino_fault_twin/thesis_master_academic/17_bibliography_and_references.md)**

---

\newpage

## فهرس الأشكال والرسوم البيانية التوضيحية (List of Figures)

| رقم الشكل | عنوان الشكل ووصف المحتوى الفني | المرجع في النص | ملف الصورة |
| :---: | :--- | :--- | :--- |
| **الشكل 1** | **ديناميكيات التقارب التدريبي**: تقارب دالة الخسارة الإجمالية ودوال الخسارة الفرعية وتصاعد دقة التحقق (100.0%) وهبوط خطأ الموقع عبر 55 حقبة تدريبية على L05 (أفضل حقبة 49 بخسارة تحقق 0.7070). | الفصل 8 | `figures/01_training_convergence_curves.png` |
| **الشكل 2** | **مصفوفة الارتباك للتحقق الداخلي**: مصفوفة الأداء التصنيفي الدقيق عبر الفئات الـ 11 لعينة التحقق المستقلة للخط المرجعي L05 (550 عينة متوازنة) بدقة بلغت 100.0%. | الفصل 8 | `figures/02_validation_confusion_matrix_11classes.png` |
| **الشكل 3** | **المميز الفيزيائي لقنوات المركبة الصفرية اللابُعدية**: مقارنة موجات AB و ABG وتوزيع نسبة فورتسكيو الحقيقية $|I_0|/|I_1|$ (`0.0000` مقابل `0.187–0.257` لـ DLG و `0.629–0.676` لـ SLG). | الفصل 8 | `figures/03_zero_sequence_feature_discriminator.png` |
| **الشكل 4** | **المقارنة المحورية للنقل الصفري (Zero-Shot Transfer)**: ثبات دقة PINO عند 100.0% وخطأ Non-HIF 1.90% (إجمالي 3.73%) مقابل انهيار 1D-CNN الخام (43.45% / 49.54%) و BiLSTM الخام (91.82% / 23.67%) عبر 5 ممرات غير مرئية (L03..L20). | الفصل 9 | `figures/04_zero_shot_corridors_comparison.png` |
| **الشكل 5** | **مخطط التشتت اللابُعدي لتحديد الموقع**: مقارنة الموقع الحقيقي والمتنبأ به على الممر غير المرئي L10 (400 kV، 250 km) بخطأ Non-HIF قدره 1.61% (4.04 km) وإجمالي 3.67% (9.16 km) عبر كامل نطاق المقاومات حتى $500\,\Omega$. | الفصل 9 | `figures/05_zero_shot_localization_scatter.png` |
| **الشكل 6** | **المقارنة المرجعية الشاملة للأداء والحوسبة**: مقارنة الأداء والسرعة وخطأ الموقع على L05 و L10 بين PINO و 1D-CNN و BiLSTM ومرحل Mho (80% Z1) ومحدد الموجات المهاجرة TKEO. | الفصل 8 | `figures/06_benchmarks_performance_comparison.png` |
| **الشكل 7** | **كشف وتشخيص أعطال الممانعة العالية (HIF)**: تيار وجهد قوس ماير-كاسي الديناميكي (L05, AG, $250\,\Omega$) ومنحنى ثقة PINO بالنافذة المنزلقة عابراً عتبة 85% خلال 2.5 ms (بأقصى ثقة 99.9%). | الفصل 10 | `figures/07_hif_dynamic_arc_detection.png` |
| **الشكل 8** | **تحليل الاستئصال المتكافئ الميزانية (Ablation Study)**: تفكيك الأثر الكمي لكل مكون عبر الممرات الخمسة L03..L20 (إلغاء التشابه اللابُعدي، قنوات التتابع الصفري، وخسائر PDE و BC و HIF). | الفصل 10 | `figures/08_ablation_study_breakdown.png` |
| **الشكل 9** | **معالجة قصور الوصول للمرحل المسافي (Under-Reach Mitigation)**: مسار الممانعة الظاهرية الحقيقي بتحويل فورييه ($Z_{app} = 33.9 + j32.5\,\Omega$) لعطل AG ($R_f=45\,\Omega$) على L05 ومقارنة دائرة Mho (80% Z1) مع الخاصية الرباعية التكيفية مثبّتة المفاعلة ($X_{reach}=48.25\,\Omega$). | الفصل 10 | `figures/09_distance_relay_underreach_mitigation.png` |
| **الشكل 10** | **المخطط الزمني الشامل لناقل المعالجة IEC 61850**: الميزانية الزمنية الحقيقية من SV (0.25 ms) + انتظار نافذة ما بعد العطل (8.00 ms) + استدلال PINO (3.88 ms) + GOOSE (1.30 ms) + التلامسات (1.30 ms) = 14.73 ms أمر فصل و 34.73 ms إخماد كامل. | الفصل 11 | `figures/10_iec61850_process_bus_timeline.png` |
| **الشكل 11** | **العرض التوضيحي اللحظي للعطل على ممر 400 kV (L10)**: أشكال موجات الجهد والتيار والمركبة الصفرية الممررة عبر 256 إطار SV ثنائي (50 بايت) لعطل AG عند 107.5 km (تنبؤ PINO: 109.26 km، خطأ 0.70%، البرج #312). | الفصل 11 | `figures/11_live_demo_transient.png` |

---

\newpage

## فهرس الجداول (List of Tables)

| رقم الجدول | عنوان الجدول ووصفه الأكاديمي | المرجع في النص |
| :---: | :--- | :--- |
| **الجدول 1.1** | مقارنة خصائص وأنماط أعطال خطوط نقل الطاقة الكهربائية الإحدى عشرة. | الفصل 1 |
| **الجدول 2.1** | المعاملات الكهربائية الموزعة لخطوط النقل ونطاقات قيمها النموذجية لمختلف مستويات الجهد. | الفصل 2 |
| **الجدول 3.1** | المتغيرات الفيزيائية وأبعادها الأساسية ومجموعات باكنغهام باي اللابُعدية المشتقة. | الفصل 3 |
| **الجدول 4.1** | المعلمات الفائقة لمعمارية التوأم الرقمي المزدوج PINO ومواصفات الطبقات الطيفية. | الفصل 4 |
| **الجدول 5.1** | المعاملات الفيزيائية لنموذج ماير-كاسي الديناميكي للقوس الكهربائي. | الفصل 5 |
| **الجدول 6.1** | التوزيع التفصيلي للميزانية الزمنية لاستدلال التوأم الرقمي وتكامل ناقل المعالجة IEC 61850. | الفصل 6 |
| **الجدول 7.1** | التوصيف البرمجي المعياري لهيكلية الوحدات والفئات في مشروع `pino_fault_twin`. | الفصل 7 |
| **الجدول 8.1** | المواصفات الفيزيائية والهندسية لخط التدريب المرجعي 220 kV Drake Single. | الفصل 8 |
| **الجدول 8.2** | المقارنة المرجعية للأداء الداخلي (In-Distribution Performance) بين PINO والنماذج القياسية. | الفصل 8 |
| **الجدول 9.1** | المواصفات الفنية لخطوط النقل الخمسة المستخدمة في اختبار النقل الصفري (Zero-Shot). | الفصل 9 |
| **الجدول 9.2** | مصفوفة نتائج النقل الصفري المقارنة (دقة التصنيف وخطأ تحديد الموقع) عبر الخطوط الخمسة. | الفصل 9 |
| **الجدول 10.1** | نتائج دراسة الاستئصال الكمية (Ablation Study Breakdown). | الفصل 10 |
| **الجدول 11.1** | مقارنة اقتصادية لتقليل مؤشرات انقطاع التغذية (SAIDI/SAIFI) وتوفير تكاليف الصيانة. | الفصل 11 |
| **الجدول ب.1** | جدول المعاملات الكامل للخطوط العشرين في قاعدة بيانات خطوط النقل (`line_database.json`). | ملحق ب |

---

\newpage

## قائمة الرموز الرياضية والمصطلحات والاختصارات (Nomenclature & Abbreviations)

### 1. الرموز اللاتينية (Latin Symbols)
- $a, b, c$: مؤشرات أطوار شبكة التيار المتناوب ثلاثية الأطوار.
- $C$: السعة الكهربائية الموزعة للخط لوحدة الأطوال $[\text{F/m}]$.
- $d_v$: البعد الطيفي الداخلي لطبقات فورييه العصبية (Hidden spectral dimension).
- $f_0$: التردد الاسمي لمنظومة القدرة الكهربائية ($50\,\text{Hz}$ أو $60\,\text{Hz}$).
- $f_s$: تردد أخذ العينات الرقمية $[\text{Hz}]$.
- $G$: الناقلية الكهربائية الموزعة للخط لوحدة الأطوال $[\text{S/m}]$.
- $g_{arc}$: الناقلية اللحظية للقوس الكهربائي $[\text{S}]$.
- $i(x, t)$: تيار الخط اللحظي كتابع للمسافة والزمن $[\text{A}]$.
- $i^*$: التيار اللابُعدي المنظم في فضاء باكنغهام باي.
- $i_0$: تيار المركبة الصفرية التماثلية $[\text{A}]$.
- $I_{base}$: التيار الاسمي العياري للخط $[\text{A}]$.
- $k_0$: معامل تعويض المركبة الصفرية للمرحل المسافي (Zero-sequence compensation factor).
- $k_{max}$: العدد الأقصى لأنماط فورييه الطيفية المستبقاة (Retained Fourier modes).
- $L$: الطول الفيزيائي الإجمالي لخط النقل $[\text{km}]$ أو $[\text{m}]$.
- $l$: المحاثة الكهربائية الموزعة للخط لوحدة الأطوال $[\text{H/m}]$.
- $P_0$: استطاعة التبريد والتشتت الحراري الثابتة لعمود القوس الكهربائي $[\text{W}]$.
- $R$: المقاومة الكهربائية الموزعة للخط لوحدة الأطوال $[\Omega/\text{m}]$.
- $R_f$: مقاومة مسار العطل الكلية $[\Omega]$.
- $t$: الزمن الفيزيائي المستمر $[\text{s}]$.
- $u_{arc}$: هبوط الجهد اللحظي عبر عمود القوس الكهربائي $[\text{V}]$.
- $v(x, t)$: جهد الخط اللحظي كتابع للمسافة والزمن $[\text{V}]$.
- $v^*$: الجهد اللابُعدي المنظم في فضاء باكنغهام باي.
- $v_0$: جهد المركبة الصفرية التماثلية $[\text{V}]$.
- $V_{base}$: الجهد الاسمي العياري المطالي للخط $[\text{V}]$.
- $v_{wave}$: سرعة انتشار الموجة الكهرومغناطيسية السائرة على الخط $[\text{m/s}]$.
- $x$: الإحداثي المكاني الممتد على طول خط النقل $[\text{km}]$ أو $[\text{m}]$.
- $x_f$: البعد الفيزيائي الحقيقي لنقطة حدوث العطل عن محطة القياس $[\text{km}]$.
- $Z_c$: ممانعة الموجة المميزة لخط النقل (Surge / Characteristic Impedance) $[\Omega]$.
- $Z_1, Z_2, Z_0$: الممانعات التماثلية للخط: الموجبة، السالبة، والصفرية $[\Omega]$.
- $Z_{app}$: الممانعة الظاهرية المقاسة بواسطة مرحل المسافة الرقمي $[\Omega]$.
- $Z_{set, 1}$: معيار ضبط ممانعة وصول المنطقة الأولى لمرحل المسافة $[\Omega]$.

### 2. الرموز الإغريقية (Greek Symbols)
- $\alpha$: ثابت التخميد للموجة الكهرومغناطيسية $[\text{Np/m}]$.
- $\alpha^*$: معامل التخميد اللابُعدي المنظم.
- $\beta$: ثابت الطور للموجة الكهرومغناطيسية $[\text{rad/m}]$.
- $\beta^*$: معامل زاوية الطور اللابُعدي المنظم.
- $\gamma$: ثابت الانتشار الكهرومغناطيسي العقدي $\gamma = \alpha + j\beta$.
- $\Gamma_R$: معامل انعكاس موجة السير عند نهايات الخط ومحطة التحويل.
- $\theta$: الثابت الزمني الحراري لانتقال طاقة القوس الكهربائي في نموذج ماير $[\text{s}]$.
- $\lambda$: معاملات الترجيح لأهداف دالة الخسارة المتعددة الفيزيائية في تدريب PINO.
- $\xi_f$: موقع العطل اللابُعدي المنظم $\xi_f = x_f / L \in [0, 1]$.
- $\rho_f$: مقاومة العطل اللابُعدية المنظمة المعوّضة للطول الكهربائي $\rho_f = R_f / |Z_1|$ (بمعامل الطول الكهربائي $\gamma^* = |Z_1|/Z_c$).
- $\tau$: الزمن اللابُعدي المقاس بدلالة زمن عبور الموجة الكهرومغناطيسية لطول الخط.
- $\omega$: التردد الزاوي لمنظومة القدرة الكهربائية $\omega = 2\pi f_0$ $[\text{rad/s}]$.

### 3. الاختصارات والمصطلحات الدولية (Acronyms & Abbreviations)
- **1D-CNN**: One-Dimensional Convolutional Neural Network (شبكة عصبية التفافية أحادية البعد)
- **APDU**: Application Protocol Data Unit (وحدة بيانات بروتوكول التطبيق)
- **BiLSTM**: Bidirectional Long Short-Term Memory (شبكة الذاكرة طويلة المدى ثنائية الاتجاه)
- **CIGRE**: International Council on Large Electric Systems (المجلس العالمي لنظم الطاقة الكهربائية الكبيرة)
- **DFR**: Digital Fault Recorder (مسجل الأعطال الرقمي)
- **EMTP**: Electromagnetic Transients Program (برنامج محاكاة الظواهر الكهرومغناطيسية العابرة)
- **FFT / IFFT**: Fast Fourier Transform / Inverse Fast Fourier Transform (تحويل فورييه السريع / العكسي)
- **FNO**: Fourier Neural Operator (مشغل فورييه العصبي)
- **GELU**: Gaussian Error Linear Unit (وحدة خطية لخطأ غاوس)
- **GOOSE**: Generic Object-Oriented Substation Events (أحداث المحطات الموجهة المعممة)
- **HIF**: High-Impedance Fault (عطل الممانعة العالية)
- **HIL**: Hardware-in-the-Loop (محاكاة العتاد داخل الحلقة)
- **IBR**: Inverter-Based Resource (موارد الطاقة القائمة على العواكس الإلكترونية)
- **IEC**: International Electrotechnical Commission (اللجنة الكهروتقنية الدولية)
- **IEEE**: Institute of Electrical and Electronics Engineers (معهد مهندسي الكهرباء والإلكترونيات)
- **MAE**: Mean Absolute Error (متوسط الخطأ المطلق)
- **MLP**: Multi-Layer Perceptron (مدرك متعدد الطبقات)
- **OHTL**: Overhead Transmission Line (خط النقل الهوائي)
- **PDE**: Partial Differential Equation (معادلة تفاضلية جزئية)
- **PINO**: Physics-Informed Neural Operator (مشغل عصبي مدعم بالفيزياء)
- **PTP**: Precision Time Protocol - IEEE 1588 (بروتوكول التوقيت فائق الدقة)
- **RMSE**: Root Mean Square Error (جذر متوسط مربع الخطأ)
- **SAIDI**: System Average Interruption Duration Index (مؤشر متوسط مدة انقطاع التغذية للنظام)
- **SAIFI**: System Average Interruption Frequency Index (مؤشر متوسط تكرار انقطاع التغذية للنظام)
- **SNR**: Signal-to-Noise Ratio (نسبة الإشارة إلى الضجيج)
- **SV**: Sampled Values - IEC 61850-9-2 (القيم المأخوذة من العينات)
- **TW**: Traveling Wave (موجة السير الكهرومغناطيسية)

---
