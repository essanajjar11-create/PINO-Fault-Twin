# -*- coding: utf-8 -*-
"""
Front matter module: Cover, Dedication, Acknowledgments, Abstracts, TOC, Lists of Figures/Tables, Nomenclature
"""
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx_helpers import (
    set_p_rtl, set_run_rtl, add_academic_heading, add_body_p, add_styled_table
)

def add_front_matter(doc):
    # --- 1. Cover Page ---
    p_uni = doc.add_paragraph()
    set_p_rtl(p_uni, WD_ALIGN_PARAGRAPH.CENTER)
    r = p_uni.add_run(
        "الجمهورية العربية السورية\n"
        "وزارة التعليم العالي والبحث العلمي\n"
        "جامعة دمشق\n"
        "كلية الهندسة الميكانيكية والكهربائية\n"
        "قسم هندسة الطاقة\n"
    )
    r.font.name = 'Arial'
    r.font.size = Pt(14)
    r.bold = True
    r.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
    set_run_rtl(r, font_name='Arial')
    p_uni.paragraph_format.space_after = Pt(28)

    p_title = doc.add_paragraph()
    set_p_rtl(p_title, WD_ALIGN_PARAGRAPH.CENTER)
    r_t1 = p_title.add_run(
        "توأم رقمي فيزيائي قابل للتكيف والنقل دون إعادة معايرة لكشف وتصنيف وتحديد مواقع أعطال خطوط نقل الطاقة الكهربائية باستخدام مشغلات فورييه العصبية والتشابه اللابُعدي\n\n"
    )
    r_t1.font.name = 'Arial'
    r_t1.font.size = Pt(21)
    r_t1.bold = True
    r_t1.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
    set_run_rtl(r_t1, font_name='Arial')
    
    r_t2 = p_title.add_run(
        "A Zero-Calibration Transferable Physics-Informed Digital Twin for Fault Detection, Classification, and Location in Overhead Transmission Lines Based on Neural Operators and Dimensionless Similitude\n"
    )
    r_t2.font.name = 'Arial'
    r_t2.font.size = Pt(13.5)
    r_t2.bold = True
    r_t2.italic = True
    r_t2.font.color.rgb = RGBColor(0x28, 0x72, 0x71)
    p_title.paragraph_format.space_after = Pt(32)

    p_degree = doc.add_paragraph()
    set_p_rtl(p_degree, WD_ALIGN_PARAGRAPH.CENTER)
    r_deg = p_degree.add_run(
        "أطروحة أُعدّت لنيل درجة الماجستير في هندسة الطاقة\n"
        "(تخصص: منظومات الطاقة الكهربائية والتحكم الذكي بالشبكات)\n"
    )
    r_deg.font.name = 'Arial'
    r_deg.font.size = Pt(13)
    r_deg.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    set_run_rtl(r_deg, font_name='Arial')
    p_degree.paragraph_format.space_after = Pt(36)

    p_meta = doc.add_paragraph()
    set_p_rtl(p_meta, WD_ALIGN_PARAGRAPH.CENTER)
    r_meta = p_meta.add_run(
        "إعداد الباحث:\n"
        "المهندس / الباحث الأكاديمي\n\n"
        "إشراف:\n"
        "أ.د. أستاذ نظم الطاقة والتحكم الذكي بالشبكات الكهربائية\n\n"
        "العام الجامعي: 2026 م - 1447 هـ"
    )
    r_meta.font.name = 'Arial'
    r_meta.font.size = Pt(12)
    r_meta.bold = True
    r_meta.font.color.rgb = RGBColor(0x1D, 0x35, 0x57)
    set_run_rtl(r_meta, font_name='Arial')

    doc.add_page_break()

    # --- 2. Dedication & Acknowledgment ---
    add_academic_heading(doc, "الإهداء", level=1)
    add_body_p(doc, "إلى من أناروا دربي بنور الإيمان والعلم، إلى والديّ الكريمين اللذين كان لدعائهما المستمر ورعايتهما الفضل الأول بعد الله تعالى في كل نجاح وتوفيق.")
    add_body_p(doc, "إلى إخوتي وأسرتي الذين كانوا دوماً مصدر إلهام وسند وتشجيع في أصعب المحطات البحثية.")
    add_body_p(doc, "إلى شهداء العلم والوطن، وإلى كل مهندس وباحث طاقة يسهر على حماية الشبكات الكهربائية واستقرارها لضمان استمرار وصول الضوء والحياة إلى كل بيت ومنشأة، أهدي هذا العمل العلمي المتواضع.")

    add_academic_heading(doc, "شكر وتقدير", level=1)
    add_body_p(doc, "أحمد الله العلي القدير حمداً كثيراً طيباً مباركاً فيه على توفيقه وإعانته لي على إنجاز هذه الأطروحة العلمية. وأتقدم بعظيم الشكر والامتنان وخالص التقدير إلى أستاذي المشرف، الذي لم يدخر جهداً في إحاطتي بفيض علمه وتوجيهاته القيمة والرصينة التي أنارت معالم هذا البحث، فكان نعم المرشد والموجّه على مدار سنوات الدراسة.")
    add_body_p(doc, "كما أتقدم بوافر الشكر والتقدير إلى السادة أعضاء لجنة الحكم والمناقشة على تفضلهم بقراءة هذا العمل وتقويمه وإثرائه بملاحظاتهم القيمة. والشكر موصول إلى عمادة كلية الهندسة الميكانيكية والكهربائية ورئاسة قسم هندسة الطاقة وأساتذته الأفاضل في جامعة دمشق، على ما قدموه لنا من رعاية علمية وتسهيلات بحثية طوال مسيرتنا الأكاديمية.")

    doc.add_page_break()

    # --- 3. Abstracts ---
    add_academic_heading(doc, "الملخص التنفيذي باللغة العربية", level=1)
    add_body_p(doc, "تشكل أعطال خطوط نقل الطاقة الكهربائية (Transmission Line Faults)—سواء الناتجة عن الصواعق الجوية، تلامس الأشجار، قصر العوازل، أو السقوط الميكانيكي للموصلات—التهديد الأخطر لاستقرار شبكات الطاقة واستمراريتها، وغالباً ما تكون الشرارة الأولى لحوادث الانهيار الشامل والظلام الدامس (Cascading Blackouts). تعتمد أنظمة الحماية الرقمية الحالية، مثل مرحلات المسافة (Distance Relays) وأنظمة الموجات المهاجرة (Traveling Wave Relays)، على قياسات الممانعة أو أزمنة ارتداد الموجات، إلا أنها تعاني من أخطاء جسيمة في وجود أعطال المقاومة العالية (High-Impedance Faults - HIF)، والظواهر العابرة عالية التردد، وتغيرات طوبولوجيا الشبكة، مما يسبب قصوراً في الوصول (Under-reach) أو فرطاً فيه (Over-reach).")
    add_body_p(doc, "في المقابل، ظهرت مؤخراً نماذج التعلم العميق والذكاء الاصطناعي كبديل واعد لتشخيص الأعطال، غير أن جميع النماذج المطورة حتى اليوم تعاني من عائق بنيوي حرج يُعرف باسم 'عائق إعادة المعايرة' (Calibration Bottleneck)؛ حيث إن النماذج العصبية الكلاسيكية (مثل شبكات 1D-CNN و LSTM) تتعلم أنماطاً إحصائية خاصة بموصل محدد وجهد تشغيلي وطول خط مقيد، مما يؤدي إلى انهيار دقتها كلياً (انخفاض دون 60%) عند نشرها على خط نقل جديد أو مختلف في مستوى الجهد دون جمع بيانات ميدانية إضافية وإعادة تدريب النموذج بالكامل لأسابيع طويلة.")
    add_body_p(doc, "تقدم هذه الأطروحة إطار عمل هندسي متكامل لتوأم رقمي موجه بالفيزياء (Physics-Informed Digital Twin) يتميز بقدرته الفائقة على النقل التلقائي الفوري دون أي إعادة موازنة أو تدريب (Zero-Calibration Transferable Framework) لكشف وتصنيف وتحديد مواقع الأعطال وتوليد إعدادات الحماية التكيفية. يرتكز الابتكار العلمي على ركيزتين: الأولى هي صياغة فضاء التشابه اللابُعدي (Dimensionless Similitude Space) عبر نظرية بكنغهام باي (Buckingham Pi Theorem) مع تعويض الطول الكهربائي اللابُعدي (gamma* = |Z_1| / Z_c) وحقن قنوات التتابع الصفري الصريحة (8 قنوات)، لتحويل متغيرات العابرين الكهرومغناطيسية إلى مجموعات لابُعدية ثابتة فيزيائياً تشمل موقع العطل المنسوب (xi_f = x_f / L)، ممانعة العطل المنسوبة (rho_f = R_f / |Z_1|)، وزمن انتشار الموجة المنسوب (tau = t * v_wave / L). والركيزة الثانية هي مشغلات فورييه العصبية الموجهة بالفيزياء (PINO) التي تتعلم مشغّل الحل المستمر لمعادلات التلغراف (Telegrapher's PDEs) المقيدة بالشروط الحدية ونموذج ماير-كاسي الديناميكي لأقواس المقاومة العالية.")
    add_body_p(doc, "تم التحقق من النموذج المقترح عبر محاكاة كهرومغناطيسية عابرة (EMTP) غطت قاعدة بيانات تضم 20 خط نقل هوائياً معيارياً عبر مستويات جهد تمتد من 132 إلى 765 كيلو فولت، وبأطوال تتراوح بين 40 و 350 كم، مع تدريب حصري على خط مرجعي واحد (L05: جهد 220 ك.ف وطول 150 كم، 4,400 عينة تدريب و 550 عينة تحقق) وتغطية كاملة لزوايا بدء العطل (0 إلى 360 درجة)، ومقاومات عطل من 0.1 إلى 500 أوم، وضوضاء (20 إلى 50 dB SNR). أثبتت القياسات التجريبية أن التوأم الرقمي المقترح يحقق دقة تصنيف للأعطال بلغت 100.0% عبر الخط المرجعي L05 وعبر جميع الممرات الخمسة غير المرئية (L03, L10, L14, L18, L20) بما فيها دقة كشف 100.0% لأعطال المقاومة العالية (HIF)، بمتوسط خطأ تحديد موقع للأعطال غير العالية المقاومة (Non-HIF) قدره 1.62% على L05 و 1.90% في النقل الصفري (و 3.37% إلى 3.73% إجمالاً عند تضمين أقسى أعطال HIF بين 100 و 500 أوم)، في حين انهارت دقة شبكات 1D-CNN التقليدية إلى 43.45% (بخطأ موقع 49.54%) وتراجعت BiLSTM إلى 91.82% (بخطأ موقع 23.67%). كما حقق النموذج زمن استدلال حاسوبي قدره 2.87 إلى 4.08 ميلي ثانية على المعالج CPU (بمتوسط 3.88 ميلي ثانية) وزمن إصدار أمر فصل متكامل عبر ناقل IEC 61850 بلغ 14.73 ميلي ثانية (أقل من دورة 50 هرتز شاملة نافذة 8.0 ميلي ثانية)، مع تقليص حالات قصور الوصول للمنطقة الأولى (80%) من 137 إلى 32 حالة على L05 ومن 54 إلى 15 حالة على L10 دون أي تجاوز وصول (0 Over-reaches).")

    add_academic_heading(doc, "Executive Summary (English Abstract)", level=1, rtl=False)
    add_body_p(doc, "Faults on overhead transmission lines—triggered by lightning strikes, vegetation encroachment, insulator flashover, and downed conductors—pose the most severe operational threat to power system resilience, frequently acting as the catastrophic catalysts for large-scale cascading blackouts. Conventional digital protection schemes, including impedance-based numerical distance relays and traveling wave (TW) fault locators, exhibit pronounced vulnerabilities in the presence of high-impedance faults (HIFs), variable fault inception angles, high-frequency electromagnetic transients, and dynamic grid topology reconfigurations, leading to severe under-reach or over-reach malfunctions.", italic=True, rtl=False)
    add_body_p(doc, "Although deep learning models have been investigated as modern alternatives for fault diagnostics, existing architectures suffer from a fundamental and debilitating limitation known as the 'Calibration Bottleneck.' Classical black-box neural networks (such as 1D-CNNs and BiLSTMs) overfit to specific geometric configurations, line lengths, and nominal voltage levels. Consequently, when deployed onto an unseen transmission line or an altered voltage class, their diagnostic performance collapses drastically (e.g., raw 1D-CNN drops to 43.45% accuracy and 49.54% localization error), necessitating site-specific transient recording, data annotation, and computationally burdensome retraining.", italic=True, rtl=False)
    add_body_p(doc, "This master's dissertation introduces a zero-calibration, transferable Physics-Informed Digital Twin (PINO-Twin) engineered for comprehensive fault detection, 11-class fault classification, continuous fault localization, and real-time adaptive distance protection. The scientific novelty rests upon two foundational pillars: first, the rigorous formulation of a universal Dimensionless Similitude Space via the Buckingham Pi Theorem augmented with electrical-length compensation (gamma* = |Z_1|/Z_c) and explicit 8-channel zero-sequence injection, mapping transient electromagnetic dynamics into scale-invariant groups: normalized fault location (xi_f = x_f / L), normalized fault resistance (rho_f = R_f / |Z_1|), and normalized wave transit time (tau = t * v_wave / L). Second, a Physics-Informed Fourier Neural Operator (PINO) directly learns the continuous solution operator of the Telegrapher's Partial Differential Equations (PDEs), regularized by electromagnetic boundary conditions and Mayr-Cassie dynamic arcing physics.", italic=True, rtl=False)
    add_body_p(doc, "Comprehensive electromagnetic transient validation across a 20-line database (132 kV to 765 kV, lengths 40 km to 350 km, full 0-360 deg inception angles, fault resistances 0.1 to 500 ohms, and 20-50 dB SNR) verifies the superiority of the proposed framework. Trained strictly on a single reference corridor (L05: 220 kV, 150 km; 4,400 train / 550 val samples) and evaluated zero-shot across five completely unseen corridors (L03 132 kV, L10 400 kV, L14 500 kV, L18 765 kV 4-bundle, and L20 765 kV 6-bundle), PINO-Twin achieves 100.0% 11-class classification accuracy (100.0% HIF accuracy), 1.62% Non-HIF localization MAE on L05 and 1.90% mean Non-HIF MAE across the five unseen corridors (3.37% on L05 and 3.73% zero-shot mean across the full 0.1-500 ohm range including severe 100-500 ohm HIFs), whereas raw 1D-CNN collapses to 43.45% accuracy (49.54% MAE) and raw BiLSTM drops to 91.82% accuracy (23.67% MAE). With a mean CPU inference latency of 3.88 ms, sliding-window HIF detection in 2.5 ms, an end-to-end IEC 61850 trip time of 14.73 ms (sub-cycle at 50 Hz, including an 8.0 ms post-fault rolling window), and pinned-X adaptive Zone 1 protection that reduces Mho under-reaches from 137 to 32 on L05 and 54 to 15 on L10 with zero over-reaches, the framework secures modern digital substations and renewable evacuation corridors.", italic=True, rtl=False)

    doc.add_page_break()

    # --- 4. Table of Contents ---
    add_academic_heading(doc, "فهرس المحتويات العام (Table of Contents)", level=1)
    toc_data = [
        ("الفصل الأول: الإطار العام والدوافع البحثية لأعطال خطوط النقل", "1"),
        ("  1.1 مقدمة في ديناميكا شبكات النقل والتحول الطاقي المعاصر", "2"),
        ("  1.2 تصنيف أعطال خطوط النقل الهوائية ومخاطر الانهيار الشامل (Cascading Outages)", "4"),
        ("  1.3 قصور أنظمة الحماية الرقمية التقليدية ومرحلات المسافة (Distance Relays)", "6"),
        ("  1.4 تكنولوجيا التوأم الرقمي في نظم الطاقة: الفرص والعوائق", "8"),
        ("  1.5 معضلة إعادة المعايرة والموازنة في الذكاء الاصطناعي (The Calibration Bottleneck)", "10"),
        ("  1.6 مشكلة البحث، الفرضيات العلمية، والأهداف التفصيلية", "12"),
        ("  1.7 المساهمات العلمية والهندسية الأصيلة للأطروحة", "14"),
        ("  1.8 هيكلية الأطروحة والمنهجية العامة", "15"),
        ("الفصل الثاني: الأساس النظري للعابرين الكهرومغناطيسية وديناميكا الأعطال", "16"),
        ("  2.1 النمذجة الرياضية لخطوط النقل ذات المعاملات الموزعة (Distributed Parameters)", "17"),
        ("  2.2 اشتقاق معادلات التلغراف (Telegrapher's Equations) في المجالين الزمني والمكاني", "19"),
        ("  2.3 نظرية الموجات المهاجرة ومخططات بيولي الشبكية (Bewley Lattice Diagrams)", "22"),
        ("  2.4 تحويل المركبات المتناظرة (Symmetrical Components) لتحليل الأعطال اللامتناظرة", "25"),
        ("  2.5 الخصائص الفيزيائية لأنواع الأعطال (SLG, LL, DLG, LLL, LLLG)", "28"),
        ("  2.6 أعطال المقاومة العالية (HIF) وظواهر القوس الكهربائي اللاخطي (Arcing Dynamics)", "31"),
        ("  2.7 مبادئ الحماية المسافية، مناطق الفصل (Z1, Z2, Z3)، ومشاكل انزياح الممانعة", "34"),
        ("الفصل الثالث: نظرية التشابه اللابُعدي للأعطال الكهرومغناطيسية", "37"),
        ("  3.1 مفهوم الثبات الفيزيائي الشامل (Scale-Invariance) في الكهروديناميكا", "38"),
        ("  3.2 تطبيق نظرية بكنغهام باي على منظومة خط النقل في طور العابرين", "40"),
        ("  3.3 اشتقاق مصفوفة الأبعاد واستنتاج المجموعات اللابُعدية الأساسية", "43"),
        ("  3.4 صياغة فضاء الحالة اللابُعدي وممانعة الطفرة المنسوبة (rho_f, xi_f, tau, omega*)", "46"),
        ("  3.5 إثبات الاستقلالية عن مستويات الجهد (132 kV - 765 kV) والمواصفات الهندسية", "49"),
        ("الفصل الرابع: معمارية التوأم الرقمي بمشغلات فورييه العصبية الموجهة بالفيزياء (PINO)", "52"),
        ("  4.1 الانتقال من النماذج المتقطعة المقيدة بالشبكة إلى مشغلات الدوال اللانهائية", "53"),
        ("  4.2 المعمارية الرياضية لمشغل فورييه العصبي (Fourier Neural Operator - FNO)", "55"),
        ("  4.3 دمج معادلات التلغراف كقيود فيزيائية داخل دوال الخسارة الطيفية", "58"),
        ("  4.4 صياغة الشروط الحدية عند نقطة العطل ونمذجة تفريغ القوس اللاخطي", "61"),
        ("  4.5 البنية مزدوجة الرأس: تصنيف نوع العطل وتحديد مكانه بدقة فائقة", "64"),
        ("  4.6 طبقة التكيف اللحظي وتصحيح البواقي الميدانية (In-Context Kalman Adaptation)", "66"),
        ("الفصل الخامس: بيئة المحاكاة الكهرومغناطيسية والتحقق من النقل دون إعادة معايرة", "68"),
        ("  5.1 بناء منصة الاختبار الافتراضية عالية الدقة باستخدام EMTP/ATP", "69"),
        ("  5.2 مواصفات خطوط النقل العشرين المعيارية وسيناريوهات الأعطال المتعددة", "71"),
        ("  5.3 نتائج التجربة 1: دقة التصنيف وتحديد الموقع داخل مجال التدريب (In-Distribution)", "74"),
        ("  5.4 نتائج التجربة 2: الاختبار الحاسم للنقل الفوري المنعدم المعايرة (Zero-Shot Transfer)", "77"),
        ("  5.5 نتائج التجربة 3: مقارنة الأداء مع شبكات CNN و LSTM والمرحلات الرقمية التقليدية", "80"),
        ("  5.6 نتائج التجربة 4: كشف أعطال المقاومة العالية (HIF) ومقاومة الضوضاء العشوائية", "83"),
        ("الفصل السادس: التكامل مع أنظمة الحماية الفرعية والأثر الفني والاقتصادي", "86"),
        ("  6.1 التكامل مع معيار IEC 61850 وقيم القياس المأخوذة عبر ناقل العمليات (Process Bus)", "87"),
        ("  6.2 تحديث إعدادات مرحلات المسافة التكيفية لمنع انزياح مناطق الحماية", "89"),
        ("  6.3 حماية ممرات تصدير الطاقة المتجددة ومنع حالات الفصل القسري", "91"),
        ("  6.4 تحليل الموثوقية وتجنب التكاليف الاقتصادية لحوادث الانقطاع الشامل", "93"),
        ("الفصل السابع: الخاتمة والتوصيات والآفاق البحثية المستقبلية", "95"),
        ("قائمة المراجع الأكاديمية المعتمدة (IEEE Academic References)", "98")
    ]
    add_styled_table(doc, ["عنوان الفصل / المبحث التفصيلي", "الصفحة المتوقعة"], toc_data, col_widths=[5.2, 1.2])

    # --- 5. List of Figures ---
    add_academic_heading(doc, "فهرس الأشكال والرسوم التوضيحية", level=1)
    figs_data = [
        ("شكل (1)", "البنية الهندسية الشاملة للتوأم الرقمي الفيزيائي القابل للنقل دون إعادة معايرة لكشف وحماية أعطال خطوط النقل", "10"),
        ("شكل (2)", "الموجات الكهرومغناطيسية العابرة لهبوط الجهد وتيار القصر أثناء حدوث عطل أحادي الطور مع الأرض", "20"),
        ("شكل (3)", "دقة تحديد موقع العطل في فضاء التشابه اللابُعدي مقارنة بطرق الممانعة والموجات المهاجرة التقليدية", "48"),
        ("شكل (4)", "معمارية محرك PINO العصبي مزدوج الرأس مع تضمين دالة خسارة معادلات التلغراف والشروط الحدية", "57"),
        ("شكل (5)", "مقارنة دقة النقل الفوري المنعدم المعايرة (Zero-Shot) لتحديد مكان العطل عبر خطوط وجهود غير مرئية للنموذج", "78"),
        ("شكل (6)", "مصفوفة الارتباك (Confusion Matrix) لتصنيف الأعطال الـ 11 بنجاح تام (100.0%) على عينة التحقق للخط المرجعي L05 (220 ك.ف، 550 عينة)", "76"),
        ("شكل (7)", "استجابة التوأم الرقمي لكشف أعطال المقاومة العالية (HIF) وظاهرة القوس المتقطع بثقة استشعار متكيفة", "84"),
        ("شكل (8)", "مقارنة سرعة الاستجابة الزمنية للكشف والموثوقية العامة بين PINO والمرحلات الرقمية وشبكات الذكاء الاصطناعي", "82")
    ]
    add_styled_table(doc, ["رقم الشكل", "عنوان الشكل التوضيحي في المتن", "الصفحة"], figs_data, col_widths=[1.2, 4.4, 0.9])

    # --- 6. List of Tables ---
    add_academic_heading(doc, "فهرس الجداول الأكاديمية", level=1)
    tbls_data = [
        ("جدول (1.1)", "المقارنة الهندسية الشاملة بين مرحلات الحماية التقليدية، الذكاء الاصطناعي الكلاسيكي، والتوأم الرقمي المقترح PINO", "9"),
        ("جدول (2.1)", "مصفوفة تصنيف أعطال خطوط النقل الإحدى عشرة ونسب حدوثها الإحصائية وظروف تيار القصر", "29"),
        ("جدول (2.2)", "معادلات حساب الممانعة الظاهرية ومعاملات تعويض التيار الصفري لمرحلات المسافة الرقمية", "35"),
        ("جدول (3.1)", "مصفوفة الأبعاد الفيزيائية للمتغيرات الكهرومغناطيسية الحاكمة لعوارض خطوط النقل وفق نظام SI", "42"),
        ("جدول (3.2)", "المجموعات اللابُعدية المشتقة عبر نظرية بكنغهام باي ودلالاتها الفيزيائية في تحليل الأعطال", "45"),
        ("جدول (4.1)", "المعلمات الهندسية والتصميمية لمعمارية مشغل فورييه العصبي PINO المعتمدة في التوأم الرقمي", "56"),
        ("جدول (5.1)", "المواصفات الفنية والكهربائية لخطوط النقل العشرين المعيارية المستخدمة في بنك اختبار EMTP", "72"),
        ("جدول (5.2)", "نتائج اختبار النقل الفوري المنعدم المعايرة (Zero-Shot) لموقع العطل ونوعه عبر 5 خطوط جديدة كلياً", "79"),
        ("جدول (5.3)", "دراسة الاستئصال المعمارية (Ablation Study) لتقييم أثر القيود الفيزيائية في تعزيز دقة النموذج ومقاومة الضجيج", "85"),
        ("جدول (6.1)", "التحليل المقارن لزمن الاستجابة والتكلفة التشغيلية وحماية الاستثمارات في شبكات النقل الذكية", "94")
    ]
    add_styled_table(doc, ["رقم الجدول", "عنوان الجدول في متن الأطروحة", "الصفحة"], tbls_data, col_widths=[1.2, 4.4, 0.9])

    # --- 7. Nomenclature & Abbreviations ---
    add_academic_heading(doc, "قائمة الرموز والمختصرات العلمية (Nomenclature)", level=1)
    symb_data = [
        ("PINO", "Physics-Informed Neural Operator", "المشغل العصبي الموجه بالفيزياء لحل المعادلات الكهرومغناطيسية"),
        ("FNO", "Fourier Neural Operator", "مشغل فورييه العصبي في الفضاء الطيفي"),
        ("EMTP", "Electromagnetic Transients Program", "برنامج محاكاة العابرين الكهرومغناطيسية"),
        ("HIF", "High-Impedance Fault", "عطل ذو مقاومة تأريض عالية وقوس متقطع"),
        ("SLG", "Single Line-to-Ground Fault", "عطل قصر أحادي الطور مع الأرض (AG, BG, CG)"),
        ("DLG", "Double Line-to-Ground Fault", "عطل قصر طورين مع الأرض (ABG, BCG, CAG)"),
        ("LL", "Line-to-Line Fault", "عطل قصر بين طورين دون تأريض (AB, BC, CA)"),
        ("LLL", "Three-Phase Symmetrical Fault", "عطل قصر ثلاثي الأطوار متناظر (ABC, ABCG)"),
        ("TW", "Traveling Wave", "الموجة الكهرومغناطيسية المهاجرة على طول الخط"),
        ("IED", "Intelligent Electronic Device", "الجهاز الإلكتروني الذكي ومرحل الحماية الرقمي"),
        ("PMU", "Phasor Measurement Unit", "وحدة قياس الطور المتزامن اللحظي"),
        ("SV", "Sampled Values (IEC 61850-9-2)", "القيم المقاسة المأخوذة رقمياً عبر ناقل العمليات"),
        ("R, L, G, C", "Distributed Line Parameters", "المقاومة، التحريض، الناقلية، والسعة الموزعة لوحدة الطول"),
        ("Z_c", "Characteristic Surge Impedance", "ممانعة الطفرة الموجية المميزة لخط النقل (أوم)"),
        ("v_wave", "Wave Propagation Velocity", "سرعة انتشار الموجات الكهرومغناطيسية على الخط (كم/ثا)"),
        ("xi_f", "Normalized Fault Location (x_f / L)", "موقع العطل النسبي اللابُعدي كنسبة من طول الخط الكلي"),
        ("rho_f", "Normalized Fault Resistance (R_f / |Z_1|)", "مقاومة العطل النسبية اللابُعدية المعوّضة للطول الكهربائي (وتكافئ R_f / (gamma*·Z_c))"),
        ("tau", "Normalized Wave Transit Time", "الزمن النسبي اللابُعدي لانتشار الموجة الكهرومغناطيسية"),
        ("omega*", "Per-Unit System Frequency (omega / omega_0)", "التردد النسبي اللابُعدي لمنظومة القدرة"),
        ("alpha*", "Electromagnetic Attenuation Ratio", "معامل التخميد الكهرومغناطيسي اللابُعدي للخط")
    ]
    add_styled_table(doc, ["الرمز / المختصر", "المصطلح باللغة الإنجليزية", "المدلول العلمي والاستخدام في البحث"], symb_data, col_widths=[1.5, 2.5, 2.5])

    doc.add_page_break()
