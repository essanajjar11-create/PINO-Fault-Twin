# PINO Transmission Line Fault Digital Twin
### A Zero-Calibration Transferable Framework Based on Physics-Informed Neural Operators and Dimensionless Similitude

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-ee4c2c.svg)](https://pytorch.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

---

## 1. Overview (نظرة عامة على المشروع)

This repository contains the complete, production-grade Python implementation of the master's research:
> **"توأم رقمي فيزيائي قابل للتكيف والنقل دون إعادة معايرة لكشف وتصنيف وتحديد مواقع أعطال خطوط نقل الطاقة الكهربائية باستخدام مشغلات فورييه العصبية والتشابه اللابُعدي"**  
> *(A Zero-Calibration Transferable Physics-Informed Digital Twin for Fault Detection, Classification, and Location in Overhead Transmission Lines Based on Neural Operators and Dimensionless Similitude)*  
> **Faculty of Mechanical and Electrical Engineering — Energy Engineering Department, Damascus University, 2026.**

The system solves the chronic **"Calibration Bottleneck"** of AI in power systems: conventional neural networks (1D-CNN, BiLSTM) degrade severely when deployed on unseen lines with different voltages, conductor bundles, or line lengths without site-specific retraining (e.g., raw 1D-CNN collapses to **43.45%** accuracy and **49.54%** localization MAE across unseen corridors). By transforming continuous electromagnetic transients into a universal **Dimensionless Similitude Space** via the **Buckingham $\Pi$ Theorem** (with electrical-length compensation $\gamma^* = |Z_1|/Z_c$) and training a **Physics-Informed Neural Operator (PINO)** regularized by **Telegrapher PDE, boundary, and Mayr-Cassie HIF arc losses**, this digital twin achieves **instant zero-shot transfer** across transmission corridors from **132 kV to 765 kV** with **100.0% 11-class classification accuracy** (including **100.0%** HIF accuracy), **1.90% Non-HIF localization MAE** (**3.73%** overall across the full $0.1\text{–}500\,\Omega$ range including severe $100\text{–}500\,\Omega$ HIFs), and **3.88 ms** mean CPU inference latency (**14.73 ms** complete IEC 61850 trip issuance including the **8.0 ms** post-fault rolling buffer, well under one 50 Hz cycle).

---

## 2. Core Scientific & Engineering Contributions

1. **Telegrapher PDE Physics Loss ($\mathcal{L}_{PDE}$)**: Enforces continuous wave dynamics directly inside the spectral Fourier layers:
   $$\frac{\partial v^*}{\partial \xi} + \alpha^* i^* + \frac{\partial i^*}{\partial \tau} = 0, \qquad \frac{\partial i^*}{\partial \xi} + \beta^* v^* + \frac{\partial v^*}{\partial \tau} = 0$$
2. **Dimensionless Similitude Space (Buckingham $\Pi$ + Electrical-Length Compensation)**:
   - Normalized Fault Location: $\xi_f = \frac{x_f}{L} \in [0, 1]$
   - Normalized Fault Impedance (electrical-length invariant): $\rho_f = \frac{R_f}{|Z_1|}$ (with $\gamma^* = \frac{|Z_1|}{Z_c} = \sqrt{(2\alpha^*)^2 + (\beta^*)^2}$, eliminating length-dependent current shifts between 40 km and 350 km lines)
   - Normalized Wave Transit Time: $\tau = \frac{t \cdot v_{wave}}{L}$
   - Explicit 8-Channel Zero-Sequence Injection: $[v_a^*, v_b^*, v_c^*, v_0^*, i_a^*, i_b^*, i_c^*, i_0^*]$ (cleanly separating LL from DLG faults where $|I_0|/|I_1| = 0.0000$ vs. $0.187\text{–}0.257$)
3. **Mayr-Cassie Nonlinear Arcing Model**: Accurately detects High-Impedance Faults (HIF up to $500\,\Omega$) by modeling dynamic arc conductance (achieving **2.5 ms** sliding-window detection on a $250\,\Omega$ AG arc with **100.0%** HIF classification accuracy):
   $$\frac{1}{g_{arc}} \frac{d g_{arc}}{d t} = \frac{1}{\theta} \left( \frac{u_{arc} \cdot i_{arc}}{P_0} - 1 \right)$$
4. **IEC 61850 Process Bus Integration**: Packs 50-byte emulated IEC 61850-9-2LE Sampled Values (`>HiIiIiIiIiIiI`, 10 mV/LSB voltage & 1 mA/LSB current scaling, uint32 quality words) and publishes guarded GOOSE trip commands (blocking `NORMAL` states) in **14.73 ms** total trip time (**0.25 ms** SV + **8.00 ms** post-fault rolling window + **3.88 ms** measured CPU inference + **1.30 ms** GOOSE + **1.30 ms** relay contact; **34.73 ms** total clearing with 20 ms breaker).
5. **Adaptive Pinned-X Distance Protection (80% Zone 1)**: Eliminates Zone 1 over-reach by pinning reactive reach $X_{reach} = 0.80\,X_{line}$ while dynamically extending the resistive blinder using real-time PINO $\hat{R}_f$ estimates—cutting Mho Zone 1 under-reaches from **137 → 32** on L05 and **54 → 15** on L10 with **0 over-reaches** on both corridors.

---

## 3. Directory Layout

```
pino_fault_twin/
├── README.md                      # Complete documentation & usage guide
├── requirements.txt               # Dependencies
├── setup.py                       # Package installation
├── config/
│   ├── default_config.yaml        # System & training hyperparameters
│   └── line_database.json         # 20 standard transmission lines (132 kV - 765 kV)
├── src/
│   ├── physics/
│   │   ├── line_parameters.py     # Distributed R-L-C-G, Z_c, wave velocity, k0
│   │   ├── emtp_transient_sim.py  # High-fidelity traveling wave transient simulator
│   │   ├── fault_generator.py     # 11-class fault synthesizer with noise injection
│   │   ├── hif_arc_model.py       # Mayr-Cassie nonlinear arcing ODE solver
│   │   └── similitude.py          # Buckingham Pi dimensionless transformer
│   ├── models/
│   │   ├── spectral_conv.py       # 1D Spectral Convolution (FNO Fourier Block)
│   │   ├── pino_fault_twin.py     # Dual-Head PINO Model (Classifier + Locator)
│   │   ├── baselines.py           # 1D-CNN, BiLSTM, MLP comparison models
│   │   └── kalman_adapter.py      # In-context online Kalman filter layer
│   ├── training/
│   │   ├── dataset.py             # PyTorch Dataset and DataLoader
│   │   ├── losses.py              # Multiphysics loss (Data + PDE + Boundary + HIF)
│   │   └── trainer.py             # AdamW, Cosine scheduler & early stopping
│   ├── protection/
│   │   ├── distance_relay.py      # Numerical Mho relay (80% Z1) & pinned-X adaptive quad
│   │   ├── traveling_wave_relay.py# High-pass TKEO traveling wave locator
│   │   └── iec61850_interface.py  # IEC 61850-9-2LE SV (50-byte) & guarded GOOSE publisher
│   └── utils/
│       ├── config_loader.py       # YAML configuration loader & global reproducibility seeding
│       ├── metrics.py             # Academic classification and localization metrics
│       └── visualization.py       # Publication-ready 300 DPI figures
├── scripts/
│   ├── run_training.py            # Train PINO + 1D-CNN + BiLSTM on L05 (220 kV, 150 km)
│   ├── run_zero_shot_eval.py      # Zero-Shot transfer test across 5 unseen lines (L03..L20)
│   ├── run_benchmarks.py          # Comparative benchmarks (PINO vs. CNN, BiLSTM, Mho, TW)
│   ├── run_live_demo.py           # Real-time CLI IEC 61850 SV streaming & GOOSE trip demo
│   └── generate_all_results_figures.py  # Master real pipeline: 11 300-DPI figures + metrics JSON
├── results/
│   ├── experiment_metrics.json    # Single source of truth for all measured metrics (seed=42)
│   └── 01..11_*.png               # 11 publication-quality 300 DPI experimental figures
└── tests/
    ├── test_physics.py            # Physics, Fortescue, Mayr-Cassie & similitude tests
    ├── test_pino_model.py         # Neural operator shape, GroupNorm & multiphysics loss tests
    ├── test_zero_shot.py          # Dimensionless invariance & zero-shot unit tests
    └── test_protection.py         # Distance relay, adaptive quad, TW & IEC 61850 unit tests
```

---

## 4. Quick Start & Installation

### Prerequisites
- Python 3.9+ (Tested on Python 3.10 - 3.14)
- PyTorch 2.0+

```bash
cd pino_fault_twin
pip install -r requirements.txt
pip install -e .
```

### Running Unit Tests
```bash
python -B tests/test_physics.py
python -B tests/test_pino_model.py
python -B tests/test_zero_shot.py
python -B tests/test_protection.py
```

---

## 5. Execution Guide

### 1. Training the PINO Digital Twin & Raw Baselines
Train PINO (55 epochs) alongside raw 1D-CNN and BiLSTM baselines (30 epochs) on the primary reference corridor (Line L05: 220 kV Drake Single, 150 km; 4,400 train / 550 val samples, full $0^\circ\text{–}360^\circ$ inception angles):
```bash
python -B scripts/run_training.py --epochs 55 --baseline-epochs 30 --train-samples 4400 --val-samples 550 --batch-size 32
```
*Outputs:*
- Trained checkpoints saved to `checkpoints/best_pino_twin.pt`, `checkpoints/baseline_cnn.pt`, and `checkpoints/baseline_lstm.pt`
- Real training history saved to `results/training_history.json`
- Validation confusion matrix saved to `results/validation_confusion_matrix.png`

### 2. Zero-Shot Transferability Evaluation (The Thesis Experiment)
Test the trained checkpoints directly on **5 completely unseen transmission lines** (`L03` 132 kV, `L10` 400 kV, `L14` 500 kV, `L18` 765 kV 4-bundle, `L20` 765 kV 6-bundle) **without retraining**:
```bash
python -B scripts/run_zero_shot_eval.py --samples-per-line 220
```
*Outputs:*
- Full comparison table and JSON (`results/zero_shot_eval_results.json`) across all 5 unseen corridors
- Publication-quality comparison chart saved to `results/zero_shot_transfer_comparison.png`

### 3. Comprehensive Benchmarking
Compare PINO against raw 1D-CNN, raw BiLSTM, 80% Zone 1 Numerical Mho Distance Relay (+ PINO Adaptive Quad), and High-Pass TKEO Traveling Wave Locator on L05 and L10:
```bash
python -B scripts/run_benchmarks.py
```

### 4. Master Results & All 11 Publication Figures
Regenerate all 11 publication-quality 300 DPI figures, matched-budget 5-corridor ablations, and `results/experiment_metrics.json`:
```bash
python -B scripts/generate_all_results_figures.py --samples-per-line 220 --val-samples 550
```

### 5. Interactive Real-Time Substation Demo
Simulate an incoming fault event on unseen corridor L10 (400 kV, 250 km), stream 256 real 50-byte IEC 61850-9-2LE SV frames, execute PINO inference in ~3.8 ms, locate the tower, update the adaptive Zone 1 quadrilateral reach, and issue a guarded GOOSE trip:
```bash
python -B scripts/run_live_demo.py --line-id L10 --fault-type AG --location-ratio 0.43 --resistance-ohm 15.0
```
*Outputs:*
- Instantaneous diagnosis (~3.84 ms inference on CPU; 109.26 km vs. 107.50 km true, 0.70% error)
- Guarded IEC 61850 GOOSE message published (automatically blocked on `--fault-type NORMAL`)
- Adaptive pinned-X Zone 1 quadrilateral reach setting ($X_{reach} = 0.80\,X_{line}$)
- 3-phase transient waveform plot saved to `results/live_demo_transient.png`

---

## 6. Key Experimental Results (`results/experiment_metrics.json`, Seed = 42, CPU)

All metrics below are directly measured from the real trained checkpoints evaluated on balanced 11-class datasets covering full $0^\circ\text{–}360^\circ$ inception angles, $20\text{–}50\,\text{dB}$ SNR, and $R_f \in [0.1, 500]\,\Omega$ (including Mayr-Cassie dynamic arcing HIFs for $R_f \ge 100\,\Omega$).

### 6.1 Primary Benchmark Comparison (In-Distribution L05 vs. Zero-Shot Transfer)

| Method / Architecture | In-Dist Acc (L05, %) | In-Dist Loc MAE: Non-HIF / Overall (%) | Zero-Shot Acc (5-Line Mean, %) | Zero-Shot Loc MAE: Non-HIF / Overall (%) | Single-Sample Inference / Decision Latency |
|:---|:---:|:---:|:---:|:---:|:---:|
| **PINO-Twin (Proposed)** | **100.00%** | **1.62%** / **3.37%** | **100.00%** *(100% on all 5)* | **1.90%** / **3.73%** | **2.87 ms** *(L05)* / **4.08 ms** *(5-line mean)* |
| 1D-CNN (Raw, L05 z-scored) | 100.00% | 2.87% / 5.35% | 43.45% *(Collapsed)* | 49.70% / 49.54% | 0.39 ms *(L05)* / 0.48 ms *(mean)* |
| BiLSTM (Raw, L05 z-scored) | 99.82% | 3.62% / 7.43% | 91.82% *(L03: 77.3%)* | 23.92% / 23.67% | 2.48 ms *(L05)* / 6.84 ms *(mean)* |
| Mho Distance Relay (80% Z1) | 72.6% *(Z1 Acc)* | 15.32% *(137/412 under-reach)* | 73.0% *(L10 Z1 Acc)* | 16.17% *(L10: 54/171 under-reach)* | 20.00 ms *(1-cycle DFT)* |
| Traveling Wave Locator (10 kHz TKEO) | 100.0% *(Det)* | 24.74% *(Med: 11.27%)* | 100.0% *(L10 Det)* | 21.85% *(L10 Med: 8.35%)* | 1.05 ms *(L05)* / 1.73 ms *(L10)* |

### 6.2 Per-Corridor Zero-Shot Transfer Breakdown (220 Balanced Samples / Corridor)

| Unseen Corridor | Rating & Geometry | PINO Acc / HIF Acc | PINO Loc MAE: Non-HIF / Overall | PINO $R_f$ MAE | 1D-CNN Acc / MAE | BiLSTM Acc / MAE |
|:---|:---|:---:|:---:|:---:|:---:|:---:|
| **L03** | 132 kV, 120 km, Dove (1x) | **100.0%** / **100.0%** | **2.17%** (2.60 km) / **4.00%** (4.80 km) | **7.10 $\Omega$** | 12.3% / 45.75% | 77.3% / 21.38% |
| **L10** | 400 kV, 250 km, 2x Curlew | **100.0%** / **100.0%** | **1.61%** (4.04 km) / **3.67%** (9.16 km) | **6.35 $\Omega$** | 70.5% / 46.47% | 99.1% / 18.98% |
| **L14** | 500 kV, 300 km, 3x Bluebird | **100.0%** / **100.0%** | **1.78%** (5.35 km) / **3.50%** (10.50 km) | **6.06 $\Omega$** | 54.1% / 54.25% | 96.4% / 23.96% |
| **L18** | 765 kV, 350 km, 4x Lapwing | **100.0%** / **100.0%** | **1.88%** (6.58 km) / **3.43%** (12.01 km) | **7.45 $\Omega$** | 37.3% / 52.19% | 95.0% / 27.01% |
| **L20** | 765 kV, 350 km, 6x Chukar | **100.0%** / **100.0%** | **2.04%** (7.15 km) / **4.04%** (14.13 km) | **8.73 $\Omega$** | 43.2% / 49.05% | 91.4% / 27.02% |
| **5-Corridor Mean** | **132 kV – 765 kV** | **100.0%** / **100.0%** | **1.90%** / **3.73%** | **7.14 $\Omega$** | **43.45%** / **49.54%** | **91.82%** / **23.67%** |

### 6.3 Protection & Real-Time Timing Highlights
- **Adaptive Distance Relay Under-Reach Mitigation**: PINO-guided pinned-X adaptive quadrilateral Zone 1 protection reduces Zone 1 under-reaches from **137 → 32** (out of 412 internal Z1 faults) on L05 and from **54 → 15** (out of 171 internal Z1 faults) on L10, with **0 over-reaches** on both corridors. On the L05 case study ($\xi = 0.72$, $R_f = 45\,\Omega$), steady 1-cycle DFT $Z_{app} = (33.9 + j32.5)\,\Omega$ fails Mho Zone 1 (`Trip = False`), whereas PINO estimates $\hat{R}_f = 43.6\,\Omega$ and triggers adaptive quadrilateral Zone 1 (`Trip = True`) with $X_{reach} = 48.25\,\Omega$ strictly pinned.
- **HIF Dynamic Arcing (Mayr-Cassie, 250 $\Omega$ AG)**: Sliding-window PINO crosses the 85% trip threshold in **2.5 ms** (post-fault max confidence **99.9%**, pre-fault max **3.58%**) while capturing real arc conductance oscillation ($\sigma_g / \mu_g = 0.615$) and odd-harmonic distortion ($H_3/H_1 = 10.6\%$, $H_5/H_1 = 4.7\%$).
- **IEC 61850 End-to-End Protection Chronogram**: SV acquisition & transport (**0.25 ms**) + post-fault rolling window buffer (**8.00 ms**, 80 samples @ 10 kHz) + measured CPU PINO inference (**3.88 ms** 6-line average) + GOOSE multicast (**1.30 ms**) + relay contact (**1.30 ms**) = **14.73 ms Trip Issued** (< 1 cycle at 50 Hz) and **34.73 ms Total Fault Clearing** (with 20 ms breaker).

---

## 7. Citation

If using this code or research framework in academic publications:
```bibtex
@mastersthesis{pino_fault_twin_2026,
  title={A Zero-Calibration Transferable Physics-Informed Digital Twin for Fault Detection, Classification, and Location in Overhead Transmission Lines Based on Neural Operators and Dimensionless Similitude},
  author={Academic Energy Engineering Researcher},
  school={Damascus University, Faculty of Mechanical and Electrical Engineering, Energy Engineering Department},
  year={2026}
}
```
