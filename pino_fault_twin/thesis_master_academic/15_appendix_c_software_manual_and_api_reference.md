# الملحق ج: الدليل البرمجي الشامل للشيفرات وواجهات الاستدعاء (API Reference)
## (Appendix C: Complete Source Code Reference & Software API Manual)

---

### ج.1 متطلبات التشغيل والتهيئة البرمجية (Installation & Environment Setup)
تم بناء مستودع المشروع `pino_fault_twin` ليعمل بسلاسة على بيئات بايثون الحديثة (Python 3.10 فما فوق).

#### 1. تثبيت المتطلبات الأساسية (Prerequisites):
```bash
# الانتقال إلى المجلد الرئيسي للمشروع
cd pino_fault_twin

# تثبيت الحزم والمكتبات المعتمدة
pip install -r requirements.txt

# تثبيت الحزمة المحلية في وضع التطوير
pip install -e .
```

#### 2. التحقق من سلامة البنية بتشغيل الاختبارات الأوتوماتيكية الأربعة:
```bash
python -B tests/test_physics.py
python -B tests/test_pino_model.py
python -B tests/test_zero_shot.py
python -B tests/test_protection.py
```

---

### ج.2 الدليل المرجعي لفئات النمذجة الكهرومغناطيسية (`src.physics`)

#### 1. فئة `LineParameters`:
```python
class LineParameters:
    """
    تحسب وتغلف المعاملات الكهربائية الموزعة لخطوط النقل، وممانعة الموجة، وسرعة الانتشار.
    
    المعاملات:
        name (str): اسم الخط المعرّف
        voltage_kv (float): مستوى الجهد الاسمي بالفولت المتناوب
        length_km (float): الطول الفيزيائي الإجمالي بالكيلومتر
        r_ohm_per_km (float): المقاومة الموزعة لوحدة الطول
        l_mh_per_km (float): المحاثة الموزعة بالميلي هنري لكل كم
        c_nf_per_km (float): السعة الموزعة بالنانو فاراد لكل كم
        g_us_per_km (float, optional): الناقلية الموزعة بالميكرو سيمنز لكل كم (افتراضي 0.1)
        frequency_hz (float, optional): التردد الاسمي للشبكة (افتراضي 50.0 Hz)
    """
```

#### 2. فئة `EMTPTransientSimulator`:
```python
class EMTPTransientSimulator:
    """
    محاكي عالي الدقة للظواهر الكهرومغناطيسية العابرة وموجات السير وانعكاسات شبكة بيولي.
    
    الطرائق الأساسية:
        simulate(fault_type="AG", fault_location_ratio=0.5, fault_resistance_ohm=5.0,
                 inception_angle_deg=45.0, snr_db=None) -> dict:
            تُنفذ المحاكاة الزمنية الكاملة وتعيد قاموساً يضم مصفوفات الجهد والتيار اللحظية
            والزمن وهوية العطل وموقعه ومقاومته.
    """
```

#### 3. فئة `SimilitudeTransformer`:
```python
class SimilitudeTransformer:
    """
    محرك التحويل اللابُعدي بمبرهنة باكنغهام باي.
    
    الطرائق الأساسية:
        forward_transform(v_abc, i_abc, t) -> (v_star, i_star, tau):
            تحول الموجات من وحدات الفولت والأمبير إلى القيم اللابُعدية.
        forward_transform_fault_params(x_f_km, r_f_ohm) -> (xi_f, rho_f):
            تسقط موقع العطل ومقاومته في الفضاء اللابُعدي.
        inverse_transform_fault_params(xi_f, rho_f, target_line=None) -> (x_f_km, r_f_ohm):
            تستعيد الوحدات الهندسية لخط الهدف المحدد (النقل الصفري).
    """
```

#### 4. فئة `MayrCassieArcModel`:
```python
class MayrCassieArcModel:
    """
    الحل العددي للمعادلة التفاضلية غير الخطية المقترنة لناقلية القوس الكهربائي في أعطال HIF.
    
    الطرائق:
        simulate_arc(v_applied, dt, r_ground=150.0) -> (i_arc, u_arc, g_arc):
            تحسب تطور تيار وهبوط جهد وناقلية القوس خطوة بخطوة.
        compute_arc_residual(u_arc_tensor, i_arc_tensor, g_arc_tensor, dt) -> torch.Tensor:
            تحسب باقي معادلة ماير لدالة الخسارة الفيزيائية في بايتورش.
    """
```

---

### ج.3 الدليل المرجعي للمشغلات والنماذج العصبية (`src.models`)

#### 1. فئة `SpectralConv1d`:
```python
class SpectralConv1d(nn.Module):
    """
    طبقة الالتفاف الطيفي في فضاء فورييه (الكتلة الأساسية لمشغل FNO).
    
    المعاملات:
        in_channels (int): عدد القنوات الداخلة
        out_channels (int): عدد القنوات الخارجة
        modes (int): عدد الأنماط الطيفية المستبقاة (k_max)
    """
```

#### 2. فئة `PINOFaultTwin`:
```python
class PINOFaultTwin(nn.Module):
    """
    معمارية التوأم الرقمي المزدوج PINO للتصنيف وتحديد الموقع والمقاومة وإعادة بناء الحقول.
    
    الدخل:
        x (torch.Tensor): مصفوفة لابُعدية بحجم (Batch, 8, Time_samples)
    
    المخرجات:
        dict يضم:
            'logits': لوجيتس الفئات الإحدى عشرة (Batch, 11)
            'xi_f': الموقع النسبي المتنبأ به في [0, 1]
            'rho_f': مقاومة العطل اللابُعدية المتنبأ بها >= 0
            'reconstructed_fields': الحقول المستمرة المعاد بناؤها (Batch, 8, Time_samples)
    """
```

#### 3. فئة `InContextKalmanAdapter`:
```python
class InContextKalmanAdapter:
    """
    طبقة التكيف اللحظي بمرشح كالمان السياقي لتعقب التحيز المتبقي دون تعديل أوزان الشبكة.
    
    الطرائق:
        update(pino_prediction, measured_reference) -> adapted_prediction:
            تحدث تقدير التحيز وتعيد التنبؤ المصحح فائق الاستقرار.
    """
```

---

### ج.4 الدليل المرجعي لأنظمة الحماية والتحكم (`src.protection`)

#### 1. فئة `DistanceRelay`:
```python
class DistanceRelay:
    """
    محاكي المرحل المسافي العددي المعتمد على دوائر مو (80% Z1) والخاصية الرباعية التكيفية مثبّتة المفاعلة.
    
    الطرائق الأساسية:
        compute_apparent_impedance(v_a, v_b, v_c, i_a, i_b, i_c, fault_type) -> complex:
            تحسب الممانعة الظاهرية لحلقة العطل المناسبة (AG/AB/LLL) مع معامل تعويض الأرض k0.
        evaluate_mho_trip(z_app) -> dict:
            تختبر وقوع الممانعة داخل المناطق 1 و 2 و 3 وتحدد زمن الفصل.
        check_under_reach(true_location_ratio, fault_resistance, fault_type="AG") -> bool:
            ترصد حدوث ظاهرة القصور في الوصول للمنطقة الأولى.
        compute_adaptive_zone1_reach(estimated_rf_ohm, safety_margin=0.05) -> dict:
            تحسب الخاصية الرباعية التكيفية بتثبيت X_reach = 0.80 * X_line لمنع تجاوز الوصول.
        evaluate_adaptive_quad_trip(z_app, adaptive_settings) -> bool:
            تقيّم شرط الفصل داخل الخاصية الرباعية التكيفية.
    """
```

#### 2. فئة `IEC61850ProcessBusInterface`:
```python
class IEC61850ProcessBusInterface:
    """
    واجهة أتمتة المحطات الذكية لناقل المعالجة بمعيار IEC 61850.
    
    الطرائق:
        pack_sv_frame(v_a, v_b, v_c, i_a, i_b, i_c, quality=0) -> bytes:
            تُجمّع الإشارات في إطار ثنائي 50 بايت (>HiIiIiIiIiIiI) بمقياس 10 mV/LSB و 1 mA/LSB.
        unpack_sv_frame(payload: bytes) -> dict:
            تفك تغليف الإطار الثنائي وتستعيد الجهود والتيارات وكلمات الجودة uint32.
        publish_goose_trip(fault_type, fault_location_km, latency_ms, relay_zone=1) -> dict:
            تُصدر رسالة فصل GOOSE المحمية (وتحظر الفصل تلقائياً عند NORMAL/NO_FAULT/NONE).
    """
```

---

### ج.5 الدليل التنفيذي لنصوص التشغيل الرئيسية (`scripts`)

```bash
# 1. تدريب التوأم الرقمي PINO (55 حقبة) والنماذج المرجعية CNN/BiLSTM (30 حقبة) على L05:
python -B scripts/run_training.py --epochs 55 --baseline-epochs 30 --train-samples 4400 --val-samples 550 --batch-size 32

# 2. تنفيذ تجربة النقل الصفري عبر 5 ممرات غير مرئية (L03..L20) دون إعادة تدريب:
python -B scripts/run_zero_shot_eval.py --samples-per-line 220

# 3. تشغيل المقارنة المرجعية الشاملة مع 1D-CNN و BiLSTM ومرحل Mho و TW:
python -B scripts/run_benchmarks.py

# 4. تشغيل العرض التوضيحي اللحظي التفاعلي على L10 ببث 256 إطار SV وأمر GOOSE:
python -B scripts/run_live_demo.py --line-id L10 --fault-type AG --location-ratio 0.43 --resistance-ohm 15.0

# 5. توليد كافة الأشكال الـ 11 (300 DPI) ودراسة الاستئصال وملف experiment_metrics.json:
python -B scripts/generate_all_results_figures.py --samples-per-line 220 --val-samples 550
```

---
