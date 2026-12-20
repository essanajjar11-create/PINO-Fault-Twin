# -*- coding: utf-8 -*-
"""
Visualization Utilities for Physics-Informed Digital Twin (PINO)
Generates comprehensive, publication-quality 300 DPI figures for:
  1. Transient 3-phase + Zero-sequence waveforms
  2. Normalized 11-Class Confusion Matrix
  3. Zero-Sequence Discriminator Analysis (LL vs DLG separation)
  4. Zero-Shot Transferability across 132 kV to 765 kV corridors
  5. Continuous Fault Localization Scatter & Error Histograms
  6. Multi-Model Protection Benchmark Comparisons
  7. High-Impedance Fault (HIF) Dynamic Arc Detection
  8. Ablation Study Feature & Physics Loss Breakdown
  9. Distance Relay R-X Under-Reach vs PINO Adaptive Reach
 10. IEC 61850 Process Bus Chronogram & Tripping Timeline
 11. Training & Validation Convergence Curves
"""

import math
import os
from typing import Optional
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle

# Styling setup
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#1D3557'
plt.rcParams['axes.linewidth'] = 1.0

# Academic Color Palette
COLOR_NAVY  = "#1D3557"
COLOR_TEAL  = "#2A9D8F"
COLOR_RED   = "#E63946"
COLOR_AMBER = "#E76F51"
COLOR_SLATE = "#457B9D"
COLOR_LIGHT = "#F1FAEE"


def _save_or_show(fig, save_path: Optional[str]):
    plt.tight_layout()
    if save_path:
        os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
        fig.savefig(save_path, dpi=300, bbox_inches="tight")
        plt.close(fig)
    else:
        plt.show()


def plot_transient_sample(
    time_ms: np.ndarray,
    v_abc: np.ndarray,
    i_abc: np.ndarray,
    fault_type: str,
    fault_location_km: float,
    v_0: Optional[np.ndarray] = None,
    i_0: Optional[np.ndarray] = None,
    save_path: Optional[str] = None
):
    """Plots 3-phase + zero-sequence voltage and current transient waveforms."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True, dpi=300)

    # Voltage Subplot
    ax1.plot(time_ms, v_abc[0] / 1000.0, label="Phase A", color=COLOR_RED, lw=1.5)
    ax1.plot(time_ms, v_abc[1] / 1000.0, label="Phase B", color=COLOR_TEAL, lw=1.5)
    ax1.plot(time_ms, v_abc[2] / 1000.0, label="Phase C", color=COLOR_NAVY, lw=1.5)
    if v_0 is not None:
        ax1.plot(time_ms, v_0 / 1000.0, label="Zero-Seq $V_0$", color=COLOR_AMBER, lw=1.8, linestyle="--")

    ax1.set_ylabel("Voltage [kV]", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax1.set_title(
        f"Transient Response - Fault Type: {fault_type} at {fault_location_km:.1f} km",
        fontsize=12, fontweight="bold", color=COLOR_NAVY
    )
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.legend(loc="upper right", framealpha=0.9, fontsize=9)

    # Current Subplot
    ax2.plot(time_ms, i_abc[0], label="Phase A", color=COLOR_RED, lw=1.5)
    ax2.plot(time_ms, i_abc[1], label="Phase B", color=COLOR_TEAL, lw=1.5)
    ax2.plot(time_ms, i_abc[2], label="Phase C", color=COLOR_NAVY, lw=1.5)
    if i_0 is not None:
        ax2.plot(time_ms, i_0, label="Zero-Seq $I_0$", color=COLOR_AMBER, lw=1.8, linestyle="--")

    ax2.set_xlabel("Time [ms]", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax2.set_ylabel("Current [A]", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax2.grid(True, linestyle="--", alpha=0.6)
    ax2.legend(loc="upper right", framealpha=0.9, fontsize=9)

    _save_or_show(fig, save_path)


def plot_confusion_matrix(
    cm: np.ndarray,
    class_names: list[str],
    title: str = "Fault Classification Confusion Matrix",
    save_path: Optional[str] = None
):
    """Plots normalized confusion matrix with high precision annotation."""
    fig, ax = plt.subplots(figsize=(10, 8.5), dpi=300)
    cm_arr = np.asarray(cm, dtype=float)
    cm_norm = cm_arr / np.maximum(cm_arr.sum(axis=1)[:, np.newaxis], 1.0)
    im = ax.imshow(cm_norm, interpolation='nearest', cmap=plt.cm.Blues)
    cbar = ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.set_ylabel("Normalized Probability", rotation=-90, va="bottom", fontsize=10, fontweight="bold")

    ax.set(
        xticks=np.arange(cm_arr.shape[1]),
        yticks=np.arange(cm_arr.shape[0]),
        xticklabels=class_names,
        yticklabels=class_names,
        title=title,
        ylabel='True Fault Class',
        xlabel='PINO Predicted Class'
    )
    ax.set_title(title, fontsize=13, fontweight="bold", color=COLOR_NAVY, pad=12)
    ax.set_xlabel('PINO Predicted Class', fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax.set_ylabel('True Fault Class', fontsize=11, fontweight="bold", color=COLOR_NAVY)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor", fontsize=9)
    plt.setp(ax.get_yticklabels(), fontsize=9)

    fmt = '.2f'
    thresh = cm_norm.max() / 2.0
    for i in range(cm_arr.shape[0]):
        for j in range(cm_arr.shape[1]):
            val = cm_norm[i, j]
            if val > 0.005:
                ax.text(
                    j, i, format(val, fmt),
                    ha="center", va="center",
                    color="white" if val > thresh else "black",
                    fontsize=8, fontweight="bold" if i == j else "normal"
                )

    _save_or_show(fig, save_path)


def plot_training_convergence(
    history: dict,
    save_path: Optional[str] = None
):
    """Plots multi-objective training and validation convergence curves with dynamic axis scaling."""
    train_loss = np.asarray(history.get("train_loss", []), dtype=float)
    val_loss = np.asarray(history.get("val_loss", []), dtype=float)
    val_acc = np.asarray(history.get("val_acc", []), dtype=float)
    val_loc_err = np.asarray(history.get("val_loc_error", []), dtype=float)

    epochs = np.arange(1, len(train_loss) + 1)

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(16, 4.8), dpi=300)

    # 1. Total Loss
    ax1.plot(epochs, train_loss, label="Train Loss", color=COLOR_NAVY, lw=2.0)
    if len(val_loss) == len(epochs):
        ax1.plot(epochs, val_loss, label="Val Loss", color=COLOR_RED, lw=2.0, linestyle="--")
    ax1.set_xlabel("Epoch", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Multiphysics Loss", fontsize=11, fontweight="bold")
    ax1.set_title("(a) Total Loss Convergence", fontsize=12, fontweight="bold", color=COLOR_NAVY)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(framealpha=0.9)

    # 2. Classification Accuracy (dynamically scaled from min(val_acc), never clipped!)
    acc_epochs = np.arange(1, len(val_acc) + 1)
    ax2.plot(acc_epochs, val_acc, label="Validation Acc", color=COLOR_TEAL, lw=2.0)
    ax2.axhline(y=99.0, color="#888888", linestyle=":", label="99% Reference")
    ax2.set_xlabel("Epoch", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Accuracy [%]", fontsize=11, fontweight="bold")
    ax2.set_title("(b) 11-Class Accuracy Progression", fontsize=12, fontweight="bold", color=COLOR_NAVY)
    if len(val_acc) > 0:
        min_acc = float(np.min(val_acc))
        max_acc = float(np.max(val_acc))
        y_low = max(0.0, math.floor((min_acc - 5.0) / 5.0) * 5.0)
        y_high = min(102.0, max(101.0, max_acc + 2.0))
        ax2.set_ylim(y_low, y_high)
    else:
        ax2.set_ylim(0.0, 102.0)
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend(loc="lower right", framealpha=0.9)

    # 3. Location Error
    loc_epochs = np.arange(1, len(val_loc_err) + 1)
    ax3.plot(loc_epochs, val_loc_err, label="Localization MAE", color=COLOR_AMBER, lw=2.0)
    ax3.axhline(y=0.5, color="#888888", linestyle=":", label="0.5% Reference")
    ax3.set_xlabel("Epoch", fontsize=11, fontweight="bold")
    ax3.set_ylabel("MAE [% of Line Length]", fontsize=11, fontweight="bold")
    ax3.set_title("(c) Fault Location Error", fontsize=12, fontweight="bold", color=COLOR_NAVY)
    ax3.set_ylim(bottom=0.0)
    ax3.grid(True, linestyle="--", alpha=0.5)
    ax3.legend(loc="upper right", framealpha=0.9)

    _save_or_show(fig, save_path)


def plot_zero_sequence_discriminator(
    time_ms: np.ndarray,
    i_ab: np.ndarray,      # 3-phase currents for Phase-to-Phase (AB)
    i_abg: np.ndarray,     # 3-phase currents for Double Phase-to-Ground (ABG)
    i0_ab: np.ndarray,     # zero-seq for AB
    i0_abg: np.ndarray,    # zero-seq for ABG
    ratio_labels: list[str],
    ratio_values: list[float],
    save_path: Optional[str] = None
):
    """Demonstrates elimination of LL vs DLG ambiguity via zero-sequence injection."""
    fig = plt.figure(figsize=(15, 6.5), dpi=300)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.2, 1.0])

    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[1, 0], sharex=ax1)
    ax3 = fig.add_subplot(gs[:, 1])

    # Waveform AB (Pure LL)
    ax1.plot(time_ms, i_ab[0], color=COLOR_RED, lw=1.3, label="$I_A$")
    ax1.plot(time_ms, i_ab[1], color=COLOR_TEAL, lw=1.3, label="$I_B$")
    ax1.plot(time_ms, i_ab[2], color="#888888", lw=1.0, label="$I_C$ (Healthy)")
    ax1.plot(time_ms, i0_ab, color=COLOR_NAVY, lw=2.2, linestyle="--", label="$I_0$ (Zero-Seq $\\approx 0$)")
    ax1.set_ylabel("Current [A]", fontsize=10, fontweight="bold")
    ax1.set_title(r"Phase-to-Phase Fault (AB): $I_A + I_B = 0 \rightarrow I_0 \approx 0$", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(loc="upper right", fontsize=8, framealpha=0.9)

    # Waveform ABG (DLG)
    ax2.plot(time_ms, i_abg[0], color=COLOR_RED, lw=1.3, label="$I_A$")
    ax2.plot(time_ms, i_abg[1], color=COLOR_TEAL, lw=1.3, label="$I_B$")
    ax2.plot(time_ms, i_abg[2], color="#888888", lw=1.0, label="$I_C$ (Healthy)")
    ax2.plot(time_ms, i0_abg, color=COLOR_AMBER, lw=2.2, linestyle="-", label="$I_0$ (Ground Return > 0)")
    ax2.set_xlabel("Time [ms]", fontsize=10, fontweight="bold")
    ax2.set_ylabel("Current [A]", fontsize=10, fontweight="bold")
    ax2.set_title(r"Double Phase-to-Ground (ABG): Earth Discharge $\rightarrow I_0 > 0$", fontsize=11, fontweight="bold", color=COLOR_AMBER)
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend(loc="upper right", fontsize=8, framealpha=0.9)

    # Ratio Bar Chart across classes
    colors = [COLOR_NAVY if v < 0.05 else COLOR_AMBER for v in ratio_values]
    bars = ax3.barh(ratio_labels, ratio_values, color=colors, edgecolor=COLOR_NAVY, height=0.6)
    ax3.axvline(x=0.05, color=COLOR_RED, linestyle="--", lw=1.5, label="Ground Disambiguation Boundary")
    ax3.set_xlabel("Normalized Sequence Ratio $|I_0| / |I_1|$", fontsize=10, fontweight="bold")
    ax3.set_title("Physics Discriminator: Sequence Ratio $|I_0|/|I_1|$", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax3.grid(True, linestyle="--", alpha=0.5, axis="x")
    ax3.legend(loc="lower right", fontsize=9, framealpha=0.9)

    for bar in bars:
        w = bar.get_width()
        ax3.text(w + 0.02, bar.get_y() + bar.get_height() / 2.0, f"{w:.2f}",
                 va='center', ha='left', fontsize=8, fontweight="bold")

    _save_or_show(fig, save_path)


def plot_zero_shot_comparison(
    line_names: list[str],
    pino_acc: list[float],
    cnn_acc: list[float],
    lstm_acc: list[float],
    loc_errors: Optional[list[float]] = None,
    cnn_loc_errors: Optional[list[float]] = None,
    lstm_loc_errors: Optional[list[float]] = None,
    save_path: Optional[str] = None
):
    """
    Plots zero-shot transfer comparison across target corridors.
    When no localization error series are supplied, renders a single clean accuracy subplot.
    """
    has_loc = any(err is not None for err in (loc_errors, cnn_loc_errors, lstm_loc_errors))
    if has_loc:
        fig, (ax1, ax2) = plt.subplots(
            1, 2, figsize=(14, 5.2), dpi=300, gridspec_kw={'width_ratios': [1.3, 1.0]}
        )
    else:
        fig, ax1 = plt.subplots(1, 1, figsize=(9.5, 5.2), dpi=300)
        ax2 = None

    x = np.arange(len(line_names))
    width = 0.25

    # Bar Chart Accuracies
    ax1.bar(x - width, pino_acc, width, label='PINO Digital Twin (Ours)', color=COLOR_NAVY)
    ax1.bar(x, cnn_acc, width, label='1D-CNN Baseline', color=COLOR_RED)
    ax1.bar(x + width, lstm_acc, width, label='BiLSTM Baseline', color=COLOR_TEAL)

    ax1.set_ylabel('Classification Accuracy [%]', fontsize=11, fontweight="bold")
    title_a = (
        '(a) Zero-Shot Accuracy across Unseen Corridors'
        if has_loc else 'Zero-Shot Accuracy across Unseen Corridors'
    )
    ax1.set_title(title_a, fontsize=12, fontweight="bold", color=COLOR_NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(line_names, rotation=20, ha="right", fontsize=9)

    all_accs = list(pino_acc) + list(cnn_acc) + list(lstm_acc)
    min_a = float(min(all_accs)) if all_accs else 0.0
    ax1.set_ylim(max(0.0, math.floor((min_a - 10.0) / 10.0) * 10.0), 105.0)
    ax1.grid(True, linestyle="--", alpha=0.5, axis="y")
    ax1.legend(loc='lower right', framealpha=0.95, fontsize=9)

    # Line Chart Localization Errors (strictly using passed arrays, zero hardcoded fallbacks)
    if ax2 is not None:
        if loc_errors is not None:
            ax2.plot(
                range(len(loc_errors)), loc_errors,
                marker='o', color=COLOR_NAVY, lw=2.2, markersize=8,
                label="PINO Location Error"
            )
        if cnn_loc_errors is not None:
            ax2.plot(
                range(len(cnn_loc_errors)), cnn_loc_errors,
                marker='s', color=COLOR_RED, lw=1.8, linestyle="--", markersize=6,
                label="1D-CNN Location Error"
            )
        if lstm_loc_errors is not None:
            ax2.plot(
                range(len(lstm_loc_errors)), lstm_loc_errors,
                marker='^', color=COLOR_TEAL, lw=1.8, linestyle=":", markersize=6,
                label="BiLSTM Location Error"
            )
        ax2.set_ylabel('Localization Error [% of Line Length]', fontsize=11, fontweight="bold")
        ax2.set_title('(b) Zero-Shot Spatial Localization Error', fontsize=12, fontweight="bold", color=COLOR_NAVY)
        ax2.set_xticks(range(len(line_names)))
        ax2.set_xticklabels(line_names, rotation=20, ha="right", fontsize=9)
        ax2.set_ylim(bottom=0.0)
        ax2.grid(True, linestyle="--", alpha=0.5)
        ax2.legend(loc='upper left', framealpha=0.95, fontsize=9)

    _save_or_show(fig, save_path)


def plot_zero_shot_scatter(
    true_km: np.ndarray,
    pred_km: np.ndarray,
    length_km: float,
    line_name: str = "400 kV Line (200 km)",
    save_path: Optional[str] = None
):
    """Scatter plot of continuous predicted location vs true location."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5), dpi=300, gridspec_kw={'width_ratios': [1.2, 1.0]})

    true_arr = np.asarray(true_km, dtype=float)
    pred_arr = np.asarray(pred_km, dtype=float)

    # Scatter
    ax1.scatter(true_arr, pred_arr, alpha=0.75, color=COLOR_NAVY, edgecolors=COLOR_TEAL, s=40, label="Test Fault Events")
    ax1.plot([0, length_km], [0, length_km], color=COLOR_RED, lw=2.0, linestyle="--", label="Ideal Prediction ($y=x$)")

    # Margin bands
    margin = 0.01 * length_km
    ax1.fill_between(
        [0, length_km], [-margin, length_km - margin], [margin, length_km + margin],
        color="#E63946", alpha=0.1, label=r"$\pm 1\%$ Error Band"
    )

    ax1.set_xlabel("True Fault Location [km]", fontsize=11, fontweight="bold")
    ax1.set_ylabel("PINO Estimated Location [km]", fontsize=11, fontweight="bold")
    ax1.set_title(f"(a) Spatial Localization Scatter on {line_name}", fontsize=12, fontweight="bold", color=COLOR_NAVY)
    ax1.set_xlim(0, length_km)
    ax1.set_ylim(0, length_km)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(loc="upper left", framealpha=0.9, fontsize=9)

    # Error Histogram
    if len(true_arr) > 0 and length_km > 0:
        errors_percent = np.abs(pred_arr - true_arr) / length_km * 100.0
        ax2.hist(errors_percent, bins=25, color=COLOR_TEAL, edgecolor=COLOR_NAVY, alpha=0.85, rwidth=0.85)
        mae = float(np.mean(errors_percent))
        max_err = float(np.max(errors_percent))
        ax2.axvline(mae, color=COLOR_RED, linestyle="-", lw=2.0, label=f"MAE = {mae:.2f}%")
        ax2.axvline(max_err, color=COLOR_AMBER, linestyle=":", lw=2.0, label=f"Max Error = {max_err:.2f}%")

    ax2.set_xlabel("Localization Error [% of Line Length]", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Number of Fault Cases", fontsize=11, fontweight="bold")
    ax2.set_title("(b) Localization Error Distribution", fontsize=12, fontweight="bold", color=COLOR_NAVY)
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend(loc="upper right", framealpha=0.9, fontsize=9)

    _save_or_show(fig, save_path)


def plot_benchmarks_comparison(
    models: list[str],
    in_dist_acc: list[float],
    zero_shot_acc: list[float],
    latencies_ms: list[float],
    loc_errors: list[float],
    radar_scores: Optional[dict[str, list[float]]] = None,
    radar_categories: Optional[list[str]] = None,
    save_path: Optional[str] = None
):
    """
    Compares PINO against 1D-CNN, BiLSTM, Distance Relay, and Traveling Waves.
    The radar panel uses explicitly provided `radar_scores` or derives normalized
    [0, 1] scores directly from the measured benchmark arrays (zero hardcoded scores).
    """
    fig = plt.figure(figsize=(14, 10), dpi=300)
    ax1 = fig.add_subplot(2, 2, 1)
    ax2 = fig.add_subplot(2, 2, 2)
    ax3 = fig.add_subplot(2, 2, 3)
    ax_radar = fig.add_subplot(2, 2, 4, polar=True)

    # 1. Accuracies
    x = np.arange(len(models))
    w = 0.35
    ax1.bar(x - w / 2.0, in_dist_acc, w, label="In-Distribution", color=COLOR_NAVY)
    ax1.bar(x + w / 2.0, zero_shot_acc, w, label="Zero-Shot Transfer", color=COLOR_AMBER)
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, rotation=15, ha="right", fontsize=9)
    ax1.set_ylabel("Accuracy [%]", fontsize=10, fontweight="bold")
    ax1.set_title("(a) Classification Accuracy Generalization", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    all_acc = list(in_dist_acc) + list(zero_shot_acc)
    min_acc = float(min(all_acc)) if all_acc else 0.0
    ax1.set_ylim(max(0.0, math.floor((min_acc - 10.0) / 10.0) * 10.0), 105.0)
    ax1.grid(True, linestyle="--", alpha=0.5, axis="y")
    ax1.legend(loc="lower right", fontsize=8)

    # 2. Location Errors
    ax2.bar(x, loc_errors, color=COLOR_TEAL, edgecolor=COLOR_NAVY, width=0.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, rotation=15, ha="right", fontsize=9)
    ax2.set_ylabel("Localization MAE [%]", fontsize=10, fontweight="bold")
    ax2.set_title("(b) Fault Distance Estimation Error", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    max_err = max(loc_errors) if loc_errors else 1.0
    ax2.set_ylim(0.0, max(1.0, max_err) * 1.14)
    ax2.grid(True, linestyle="--", alpha=0.5, axis="y")
    for i, v in enumerate(loc_errors):
        ax2.text(i, v + 0.03 * max(1.0, max_err), f"{v:.2f}%", ha='center', fontsize=9, fontweight="bold")

    # 3. Latencies
    bars_lat = ax3.bar(x, latencies_ms, color=COLOR_RED, edgecolor=COLOR_NAVY, width=0.5)
    ax3.set_xticks(x)
    ax3.set_xticklabels(models, rotation=15, ha="right", fontsize=9)
    ax3.axhline(y=20.0, color="#555555", linestyle="--", label="1-Cycle Limit (20 ms at 50 Hz)")
    ax3.set_ylabel("Inference / Decision Latency [ms]", fontsize=10, fontweight="bold")
    ax3.set_title("(c) Processing Latency", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    max_lat = max(latencies_ms) if latencies_ms else 1.0
    ax3.set_ylim(0.0, max(22.0, max_lat * 1.14))
    ax3.grid(True, linestyle="--", alpha=0.5, axis="y")
    ax3.legend(loc="upper left", fontsize=8)
    for bar in bars_lat:
        h = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width() / 2.0, h + 0.03 * max(1.0, max_lat), f"{h:.1f} ms", ha='center', fontsize=9, fontweight="bold")

    # 4. Radar Chart of Overall Multi-Metric Capability (derived or caller-provided)
    if radar_scores is not None and len(radar_scores) > 0:
        scores_map = {k: list(v) for k, v in radar_scores.items()}
        n_cats = len(next(iter(scores_map.values())))
        if radar_categories is not None and len(radar_categories) == n_cats:
            categories = list(radar_categories)
        elif n_cats == 4:
            categories = ['In-Dist Acc', 'Zero-Shot', 'Speed', 'Loc Precision']
        elif n_cats == 5:
            categories = ['Accuracy', 'Zero-Shot', 'Speed', 'Loc Precision', 'Robustness']
        else:
            categories = [f'Metric {i + 1}' for i in range(n_cats)]
    else:
        categories = ['In-Dist Acc', 'Zero-Shot', 'Speed', 'Loc Precision']
        lat_scale = max(25.0, (max(latencies_ms) * 1.1) if latencies_ms else 25.0)
        err_scale = max(10.0, (max(loc_errors) * 1.1) if loc_errors else 10.0)
        scores_map = {}
        for idx, name in enumerate(models):
            s_in = float(np.clip(in_dist_acc[idx] / 100.0, 0.0, 1.0))
            s_zs = float(np.clip(zero_shot_acc[idx] / 100.0, 0.0, 1.0))
            s_spd = float(np.clip(1.0 - latencies_ms[idx] / lat_scale, 0.05, 1.0))
            s_loc = float(np.clip(1.0 - loc_errors[idx] / err_scale, 0.05, 1.0))
            scores_map[name] = [s_in, s_zs, s_spd, s_loc]

    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]

    palette = [COLOR_NAVY, COLOR_RED, COLOR_TEAL, COLOR_AMBER, COLOR_SLATE]
    styles = ["-", "--", ":", "-.", (0, (3, 1, 1, 1))]
    for idx, (label, vals) in enumerate(scores_map.items()):
        closed = list(vals) + [vals[0]]
        col = palette[idx % len(palette)]
        ls = styles[idx % len(styles)]
        lw = 2.2 if idx == 0 else 1.5
        ax_radar.plot(angles, closed, color=col, lw=lw, linestyle=ls, label=label)
        if idx == 0:
            ax_radar.fill(angles, closed, color=col, alpha=0.15)

    ax_radar.set_xticks(angles[:-1])
    ax_radar.set_xticklabels(categories, fontsize=9, fontweight="bold")
    ax_radar.tick_params(axis="x", pad=12)
    ax_radar.set_ylim(0.0, 1.05)
    ax_radar.set_title("(d) Multidimensional Performance Radar", fontsize=11, fontweight="bold", color=COLOR_NAVY, pad=15)
    ax_radar.legend(loc="upper right", bbox_to_anchor=(1.35, 1.12), fontsize=8)

    _save_or_show(fig, save_path)


def plot_hif_dynamic_arc(
    time_ms: np.ndarray,
    i_arc: np.ndarray,
    v_arc: np.ndarray,
    pino_prob: np.ndarray,
    rf_ohm: Optional[float] = None,
    trip_threshold_percent: float = 85.0,
    save_path: Optional[str] = None
):
    """Plots Mayr-Cassie nonlinear arcing fault current and PINO detection probability."""
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(11, 8), sharex=True, dpi=300)

    # 1. Arc Current
    ax1.plot(time_ms, i_arc, color=COLOR_RED, lw=1.6, label="Nonlinear Arcing Current $i_{arc}(t)$")
    ax1.set_ylabel("Current [A]", fontsize=10, fontweight="bold")
    title = (
        rf"High-Impedance Fault (HIF) with Mayr-Cassie Dynamic Arc ($R_f = {rf_ohm:.0f}\ \Omega$)"
        if rf_ohm is not None
        else "High-Impedance Fault (HIF) with Mayr-Cassie Dynamic Arc"
    )
    ax1.set_title(title, fontsize=12, fontweight="bold", color=COLOR_NAVY)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(loc="upper right", fontsize=9)

    # 2. Arc Voltage
    ax2.plot(time_ms, v_arc / 1000.0, color=COLOR_NAVY, lw=1.5, label="Arc Voltage $u_{arc}(t)$")
    ax2.set_ylabel("Voltage [kV]", fontsize=10, fontweight="bold")
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend(loc="upper right", fontsize=9)

    # 3. PINO Probability
    prob_pct = np.asarray(pino_prob, dtype=float) * 100.0
    ax3.plot(time_ms, prob_pct, color=COLOR_TEAL, lw=2.2, label="PINO Fault Confidence [%]")
    ax3.axhline(
        y=trip_threshold_percent, color=COLOR_RED, linestyle="--", lw=1.5,
        label=f"Protection Tripping Threshold ({trip_threshold_percent:.0f}%)"
    )
    ax3.fill_between(
        time_ms, trip_threshold_percent, prob_pct,
        where=(prob_pct >= trip_threshold_percent),
        color=COLOR_TEAL, alpha=0.25, label="Trip Issued Zone"
    )
    ax3.set_xlabel("Time [ms]", fontsize=10, fontweight="bold")
    ax3.set_ylabel("Confidence [%]", fontsize=10, fontweight="bold")
    ax3.set_ylim(0, 105)
    ax3.grid(True, linestyle="--", alpha=0.5)
    ax3.legend(loc="lower right", fontsize=9)

    _save_or_show(fig, save_path)


def plot_ablation_study(
    variants: list[str],
    accuracies: list[float],
    loc_errors: list[float],
    f1_dlg_ll: list[float],
    save_path: Optional[str] = None
):
    """Plots architectural ablation study breakdown with dynamic score axis scaling."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5), dpi=300)
    y_pos = np.arange(len(variants))

    # Accuracy & F1
    ax1.barh(y_pos - 0.18, accuracies, height=0.35, label="Zero-Shot Accuracy [%]", color=COLOR_NAVY)
    ax1.barh(y_pos + 0.18, f1_dlg_ll, height=0.35, label="LL / DLG F1-Score [%]", color=COLOR_TEAL)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(variants, fontsize=9)
    ax1.set_xlabel("Score [%]", fontsize=10, fontweight="bold")
    ax1.set_title("(a) Accuracy & Disambiguation Impact", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    all_scores = list(accuracies) + list(f1_dlg_ll)
    min_s = float(min(all_scores)) if all_scores else 0.0
    ax1.set_xlim(max(0.0, math.floor((min_s - 10.0) / 10.0) * 10.0), 105.0)
    ax1.grid(True, linestyle="--", alpha=0.5, axis="x")
    ax1.legend(loc="lower left", fontsize=8)

    # Location MAE
    colors_err = [COLOR_TEAL if e < 1.0 else COLOR_RED for e in loc_errors]
    bars_err = ax2.barh(y_pos, loc_errors, height=0.5, color=colors_err, edgecolor=COLOR_NAVY)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(variants, fontsize=9)
    ax2.set_xlabel("Localization MAE [% of Line Length]", fontsize=10, fontweight="bold")
    ax2.set_title("(b) Spatial Location Degradation upon Feature Removal", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax2.set_xlim(left=0.0)
    ax2.grid(True, linestyle="--", alpha=0.5, axis="x")
    max_e = max(loc_errors) if loc_errors else 1.0
    for bar in bars_err:
        w = bar.get_width()
        ax2.text(w + 0.02 * max(1.0, max_e), bar.get_y() + bar.get_height() / 2.0, f"{w:.2f}%",
                 va='center', fontsize=8, fontweight="bold")

    _save_or_show(fig, save_path)


def plot_distance_relay_underreach(
    r_app: np.ndarray,
    x_app: np.ndarray,
    r_line: float,
    x_line: float,
    zone1_reach_percent: float = 80.0,
    estimated_rf_ohm: float = 45.0,
    safety_margin: float = 0.05,
    save_path: Optional[str] = None
):
    """
    Plots R-X impedance trajectory showing conventional Mho Zone 1 under-reach
    vs PINO adaptive quadrilateral boundary (reactive reach pinned strictly to
    zone1_reach_percent * X_line to prevent over-reach).
    """
    fig, ax = plt.subplots(figsize=(8.5, 8.5), dpi=300)

    r_arr = np.asarray(r_app, dtype=float)
    x_arr = np.asarray(x_app, dtype=float)

    # Protected Line Vector
    ax.plot([0, r_line], [0, x_line], color=COLOR_NAVY, lw=2.5, label="Protected Line Impedance $Z_{line}$")

    # Zone 1 Mho Circle (matches DistanceRelay & default_config.yaml)
    z1_ratio = float(zone1_reach_percent) / 100.0
    r_z1 = z1_ratio * r_line
    x_z1 = z1_ratio * x_line
    z1_mag = float(np.hypot(r_z1, x_z1))
    center_r = 0.5 * r_z1
    center_x = 0.5 * x_z1
    radius = 0.5 * z1_mag

    mho_circle = Circle(
        (center_r, center_x), radius,
        color=COLOR_RED, fill=False, lw=2.0, linestyle="--",
        label=f"Conventional Mho Zone 1 ({zone1_reach_percent:.0f}%)"
    )
    ax.add_patch(mho_circle)

    # PINO Adaptive Quadrilateral Reach (matches DistanceRelay.compute_adaptive_zone1_reach)
    rf_est = max(0.0, float(estimated_rf_ohm))
    margin = max(0.0, float(safety_margin))
    min_r_blinder = max(2.0, 0.15 * z1_mag)
    r_blinder = max(min_r_blinder, rf_est * (1.0 + margin))
    r_reach = r_z1 + r_blinder
    r_left = -0.15 * x_z1

    poly_pts = np.array([
        [0.0, 0.0],
        [r_blinder, 0.0],
        [r_reach, x_z1],
        [r_left, x_z1]
    ])
    pino_poly = Polygon(poly_pts, color=COLOR_TEAL, alpha=0.25, label="PINO Adaptive Zone 1 Quad $Z_{set,1}^{adapt}$")
    pino_poly_edge = Polygon(poly_pts, color=COLOR_TEAL, fill=False, lw=2.2, linestyle="-")
    ax.add_patch(pino_poly)
    ax.add_patch(pino_poly_edge)

    # Apparent Impedance Trajectory
    ax.plot(
        r_arr, x_arr, marker='o', markersize=5, color=COLOR_AMBER, lw=1.8,
        label=rf"Fault Trajectory ($R_f = {rf_est:.1f}\ \Omega$)"
    )
    ax.scatter([r_arr[-1]], [x_arr[-1]], color=COLOR_RED, s=120, zorder=5, label="Steady-State Fault Operating Point")

    # Truthful operating-point annotation
    in_mho = math.hypot(r_arr[-1] - center_r, x_arr[-1] - center_x) <= radius
    r_max_at_x = (r_z1 / max(x_z1, 1e-6)) * max(0.0, x_arr[-1]) + r_blinder
    r_min_at_x = (r_left / max(x_z1, 1e-6)) * max(0.0, x_arr[-1])
    in_quad = (x_arr[-1] <= x_z1) and (x_arr[-1] >= -r_arr[-1] * math.tan(math.radians(10.0))) and (r_min_at_x <= r_arr[-1] <= r_max_at_x)

    if (not in_mho) and in_quad:
        note = "Under-Reach Mitigated\n(Outside Mho, Inside PINO Quad)"
        note_col = COLOR_RED
    elif in_mho:
        note = "Zone 1 Fault Point\n(Inside Mho & PINO Quad)"
        note_col = COLOR_TEAL
    else:
        note = "Fault Operating Point"
        note_col = COLOR_NAVY

    ax.annotate(
        note,
        xy=(r_arr[-1], x_arr[-1]),
        xytext=(r_arr[-1] + 0.04 * max(10.0, r_reach), x_arr[-1] - 0.08 * max(10.0, x_line)),
        fontsize=9, fontweight="bold", color=note_col,
        arrowprops=dict(arrowstyle="->", color=note_col, lw=1.2)
    )

    ax.set_xlabel(r"Resistance $R$ [$\Omega$]", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax.set_ylabel(r"Reactance $X$ [$\Omega$]", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax.set_title("R-X Complex Plane: Mho Under-Reach Mitigation via PINO", fontsize=12, fontweight="bold", color=COLOR_NAVY)

    r_min = min(r_left - 5.0, center_r - radius - 3.0, float(np.min(r_arr)) - 5.0, -10.0)
    r_max = max(r_line, r_reach, float(np.max(r_arr))) + 15.0
    x_min = min(-10.0, center_x - radius - 3.0, float(np.min(x_arr)) - 5.0)
    x_max = max(x_line, x_z1, float(np.max(x_arr))) + 15.0
    ax.set_xlim(r_min, r_max)
    ax.set_ylim(x_min, x_max)
    ax.grid(True, linestyle="--", alpha=0.5)
    ax.legend(loc="upper left", framealpha=0.9, fontsize=8.5)

    _save_or_show(fig, save_path)


def plot_iec61850_substation_timeline(
    sv_delay_ms: float = 0.25,
    buffer_wait_ms: float = 6.0,
    inference_ms: float = 4.2,
    goose_ms: float = 1.3,
    relay_contact_ms: float = 1.3,
    breaker_ms: float = 20.0,
    save_path: Optional[str] = None
):
    """
    Plots IEC 61850 Process Bus Chronogram & Tripping Timeline using true
    measured / configured acquisition, inference, GOOSE, and breaker timings.
    """
    fig, ax = plt.subplots(figsize=(13, 5.8), dpi=300)

    t_inception = 0.0
    t_sv = float(sv_delay_ms)
    t_buf = t_sv + float(buffer_wait_ms)
    t_inf = t_buf + float(inference_ms)
    t_goose = t_inf + float(goose_ms)
    t_contact = t_goose + float(relay_contact_ms)
    t_clear = t_contact + float(breaker_ms)

    milestones = [
        ("Fault Inception", t_inception, COLOR_RED),
        ("SV Frame Emitted\n(Merging Unit)", t_sv, COLOR_SLATE),
        ("PINO Window Ready\n(Post-Fault Buffer)", t_buf, COLOR_SLATE),
        ("PINO Inference Done\n(Class & Loc Decided)", t_inf, COLOR_NAVY),
        ("GOOSE Message\nPublished on Bus", t_goose, COLOR_AMBER),
        ("Trip Coil Energized\n(Relay Contact)", t_contact, COLOR_AMBER),
        ("Arc Extinguished\n(Breaker Cleared)", t_clear, COLOR_TEAL),
    ]

    # Draw timeline bar
    ax.plot([0.0, t_clear * 1.05], [0.0, 0.0], color=COLOR_NAVY, lw=4.0)

    # Plot milestone markers and non-overlapping staggered annotations
    # Pairs on the same side (top: t_buf vs t_goose; bottom: t_sv vs t_inf vs t_contact)
    # are split horizontally (right vs left alignment) and staggered vertically.
    span = max(10.0, t_clear)
    dx_nudge = 0.008 * span
    layout = [
        ( 1.05, "right", -dx_nudge),  # 0: Fault Inception (top-left)
        (-1.40, "left",   dx_nudge),  # 1: SV Frame Emitted (lower-right of t=0.25)
        ( 1.00, "right", -dx_nudge),  # 2: PINO Window Ready (top-left of t_buf)
        (-0.90, "right", -dx_nudge),  # 3: PINO Inference Done (bottom-left of t_inf)
        ( 1.25, "left",   dx_nudge),  # 4: GOOSE Message Published (top-right of t_goose)
        (-1.40, "left",   dx_nudge),  # 5: Trip Coil Energized (bottom-right of t_contact)
        ( 1.05, "center", 0.0),       # 6: Arc Extinguished (top-center of t_clear)
    ]
    for i, (label, t, col) in enumerate(milestones):
        y_off, ha, dx = layout[i]
        ax.scatter([t], [0.0], color=col, s=120, zorder=4, edgecolor=COLOR_NAVY, lw=1.5)
        ax.plot([t, t], [0.0, y_off * 0.72], color=col, lw=1.5, linestyle=":")
        ax.text(
            t + dx, y_off * 0.78, f"t = {t:.2f} ms\n{label}",
            ha=ha, va='bottom' if y_off > 0 else 'top',
            fontsize=8.5, fontweight="bold", color=col
        )

    # Highlight timing intervals dynamically
    ax.fill_between(
        [t_sv, t_buf], [-0.2, -0.2], [0.2, 0.2],
        color=COLOR_SLATE, alpha=0.28,
        label=f"Post-Fault Buffer Wait = {buffer_wait_ms:.2f} ms"
    )
    ax.fill_between(
        [t_buf, t_inf], [-0.2, -0.2], [0.2, 0.2],
        color=COLOR_NAVY, alpha=0.35,
        label=f"PINO Spectral Inference = {inference_ms:.2f} ms"
    )
    ax.fill_between(
        [t_inf, t_contact], [-0.2, -0.2], [0.2, 0.2],
        color=COLOR_AMBER, alpha=0.35,
        label=f"GOOSE + Relay Contact = {goose_ms + relay_contact_ms:.2f} ms"
    )
    ax.fill_between(
        [t_contact, t_clear], [-0.2, -0.2], [0.2, 0.2],
        color=COLOR_TEAL, alpha=0.22,
        label=f"Circuit Breaker Opening = {breaker_ms:.1f} ms (Total: {t_clear:.2f} ms)"
    )

    ax.set_xlim(-0.12 * max(10.0, t_clear), t_clear * 1.12)
    ax.set_ylim(-2.1, 2.1)
    ax.set_xlabel("Time from Fault Inception [ms]", fontsize=11, fontweight="bold", color=COLOR_NAVY)
    ax.set_title(
        f"IEC 61850 Process Bus Chronogram: Trip Issued at {t_contact:.2f} ms, Cleared at {t_clear:.2f} ms",
        fontsize=12, fontweight="bold", color=COLOR_NAVY
    )
    ax.set_yticks([])
    ax.grid(True, linestyle="--", alpha=0.3, axis="x")
    ax.legend(loc="lower right", framealpha=0.92, fontsize=8.5)

    _save_or_show(fig, save_path)
