# -*- coding: utf-8 -*-
"""
Script: run_zero_shot_eval.py
The Decisive Master's Thesis Experiment:
Evaluates the REAL trained PINO Digital Twin alongside REAL trained 1D-CNN and BiLSTM
baselines (all trained ONLY on 220 kV L05) across 5 completely unseen transmission
corridors spanning 132 kV to 765 kV WITHOUT ANY RETRAINING OR RECALIBRATION.

Zero hardcoded or mocked baseline formulas — every metric is measured from real checkpoints.
"""

import argparse
import json
import os
import shutil
import sys
import time

import numpy as np
import torch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from src.models.baselines import Baseline1DCNN, BaselineBiLSTM
from src.models.pino_fault_twin import PINOFaultTwin
from src.physics.fault_generator import FaultDatasetGenerator
from src.physics.line_parameters import LineParameters
from src.utils.config_loader import load_config, set_global_seed
from src.utils.metrics import ModelEvaluator
from src.utils.visualization import plot_zero_shot_comparison, plot_zero_shot_scatter


def generate_balanced_test_set(gen: FaultDatasetGenerator, count: int) -> list[dict]:
    """Generate class-balanced evaluation samples across all 11 fault classes."""
    classes = gen.FAULT_CLASSES
    n_cls = len(classes)
    return [
        gen.generate_sample(fault_type=classes[i % n_cls], include_raw=True)
        for i in range(count)
    ]


def load_trained_pino(ckpt_path: str, cfg: dict, device: torch.device) -> PINOFaultTwin:
    if not os.path.exists(ckpt_path):
        raise FileNotFoundError(
            f"Trained PINO checkpoint not found at '{ckpt_path}'. "
            f"Run scripts/run_training.py first."
        )
    model_cfg = cfg.get("model", {})
    model = PINOFaultTwin(
        in_channels=int(model_cfg.get("in_channels", 8)),
        hidden_channels=int(model_cfg.get("hidden_channels", 64)),
        modes=int(model_cfg.get("modes", 16)),
        num_layers=int(model_cfg.get("num_layers", 4)),
        num_classes=int(model_cfg.get("num_classes", 11)),
        dropout=float(model_cfg.get("dropout", 0.05)),
    ).to(device)
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    return model


def load_trained_baseline(ckpt_path: str, kind: str, device: torch.device):
    if not os.path.exists(ckpt_path):
        raise FileNotFoundError(
            f"Trained {kind} checkpoint not found at '{ckpt_path}'. "
            f"Run scripts/run_training.py (without --skip-baselines) first."
        )
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    in_ch = int(ckpt.get("in_channels", 8))
    num_cls = int(ckpt.get("num_classes", 11))
    if kind == "cnn":
        model = Baseline1DCNN(in_channels=in_ch, num_classes=num_cls).to(device)
    elif kind == "lstm":
        hidden_dim = int(ckpt.get("hidden_dim", 64))
        model = BaselineBiLSTM(in_channels=in_ch, hidden_dim=hidden_dim, num_classes=num_cls).to(device)
    else:
        raise ValueError(f"Unknown baseline kind: {kind}")

    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    mean = np.asarray(ckpt["feature_mean"], dtype=np.float32)
    std = np.asarray(ckpt["feature_std"], dtype=np.float32)
    return model, mean, std


def evaluate_on_corridor(
    model: torch.nn.Module,
    test_samples: list[dict],
    line: LineParameters,
    device: torch.device,
    use_raw_scaler: tuple[np.ndarray, np.ndarray] | None = None,
) -> dict:
    """Evaluate a trained model on a target corridor with real latency measurement."""
    model.eval()
    y_true, y_pred = [], []
    true_km, pred_km = [], []
    true_rf, pred_rf = [], []
    is_hif_flags = []
    latencies_ms = []

    def get_input(sample: dict) -> torch.Tensor:
        if use_raw_scaler is None:
            arr = sample["features_star"]
        else:
            mean, std = use_raw_scaler
            arr = ((sample["features_raw"] - mean) / std).astype(np.float32)
        return torch.from_numpy(arr).unsqueeze(0).to(device)

    with torch.no_grad():
        # Warm-up passes to stabilize CPU/GPU timing
        if test_samples:
            x_warm = get_input(test_samples[0])
            for _ in range(3):
                _ = model(x_warm)

        for sample in test_samples:
            x_tensor = get_input(sample)
            t0 = time.perf_counter()
            out = model(x_tensor)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

            pred_c = int(torch.argmax(out["logits"], dim=-1).item())
            pred_xi = float(out["xi_f"].item())
            pred_rho = float(out["rho_f"].item())

            y_pred.append(pred_c)
            y_true.append(int(sample["class_id"]))
            true_km.append(float(sample["x_f_km"]))
            pred_km.append(pred_xi * line.length_km)
            true_rf.append(float(sample["r_f_ohm"]))
            pred_rf.append(pred_rho * line.z1_mag)
            is_hif_flags.append(bool(sample["is_hif"]))

    y_true_arr = np.asarray(y_true, dtype=int)
    y_pred_arr = np.asarray(y_pred, dtype=int)
    true_km_arr = np.asarray(true_km, dtype=float)
    pred_km_arr = np.asarray(pred_km, dtype=float)
    true_rf_arr = np.asarray(true_rf, dtype=float)
    pred_rf_arr = np.asarray(pred_rf, dtype=float)
    is_hif_arr = np.asarray(is_hif_flags, dtype=bool)

    fault_mask = y_true_arr > 0
    non_hif_mask = fault_mask & (~is_hif_arr)
    hif_mask = fault_mask & is_hif_arr

    cls_m = ModelEvaluator.compute_classification_metrics(y_true_arr, y_pred_arr)
    loc_all = ModelEvaluator.compute_localization_metrics(true_km_arr, pred_km_arr, line.length_km, fault_mask)
    loc_non_hif = ModelEvaluator.compute_localization_metrics(true_km_arr, pred_km_arr, line.length_km, non_hif_mask)
    loc_hif = ModelEvaluator.compute_localization_metrics(true_km_arr, pred_km_arr, line.length_km, hif_mask)

    rf_mae = float(np.mean(np.abs(pred_rf_arr[fault_mask] - true_rf_arr[fault_mask]))) if np.any(fault_mask) else 0.0
    hif_acc = float(np.mean(y_pred_arr[hif_mask] == y_true_arr[hif_mask]) * 100.0) if np.any(hif_mask) else 0.0

    return {
        "accuracy": float(cls_m["accuracy"]),
        "macro_f1": float(cls_m["macro_f1"]),
        "loc_mae_km": float(loc_all["mae_km"]),
        "loc_mae_percent": float(loc_all["mae_percent"]),
        "loc_std_err_km": float(loc_all["std_err_km"]),
        "non_hif_loc_mae_percent": float(loc_non_hif["mae_percent"]),
        "hif_loc_mae_percent": float(loc_hif["mae_percent"]),
        "hif_accuracy": hif_acc,
        "rf_mae_ohm": rf_mae,
        "latency_ms": float(np.mean(latencies_ms)) if latencies_ms else 0.0,
        "y_true_arr": y_true_arr,
        "y_pred_arr": y_pred_arr,
        "true_km_arr": true_km_arr,
        "pred_km_arr": pred_km_arr,
        "fault_mask": fault_mask,
    }


def main():
    parser = argparse.ArgumentParser(description="Zero-Shot Transferability Evaluation across Unseen Corridors")
    parser.add_argument("--config", type=str, default=None, help="Path to YAML config file")
    parser.add_argument("--samples-per-line", type=int, default=None, help="Test samples generated per unseen line")
    parser.add_argument("--checkpoint", type=str, default=None, help="Path to trained PINO checkpoint")
    parser.add_argument("--cnn-checkpoint", type=str, default=None, help="Path to trained 1D-CNN checkpoint")
    parser.add_argument("--lstm-checkpoint", type=str, default=None, help="Path to trained BiLSTM checkpoint")
    parser.add_argument("--seed", type=int, default=None, help="Global random seed")
    parser.add_argument("--device", type=str, default=None, help="Device: auto, cpu, or cuda")
    args = parser.parse_args()

    cfg = load_config(args.config)
    sys_cfg = cfg.get("system", {})
    data_cfg = cfg.get("data_generation", {})

    seed = int(args.seed if args.seed is not None else sys_cfg.get("random_seed", 42))
    set_global_seed(seed + 100)  # Separate deterministic seed offset from training split

    samples_per_line = int(
        args.samples_per_line if args.samples_per_line is not None
        else data_cfg.get("test_samples_per_line", 220)
    )
    dev_cfg = args.device if args.device is not None else str(sys_cfg.get("device", "auto"))
    device = torch.device("cuda" if (dev_cfg == "auto" and torch.cuda.is_available()) else ("cpu" if dev_cfg == "auto" else dev_cfg))

    print("=" * 96)
    print("ZERO-SHOT TRANSFERABILITY EVALUATION WITHOUT RECALIBRATION (100% REAL TRAINED MODELS)")
    print(f"Device: {device} | Samples per unseen line: {samples_per_line} | Seed: {seed + 100}")
    print("=" * 96)

    # 1. Load Line Database
    db_path = os.path.join(PROJECT_ROOT, "config", "line_database.json")
    with open(db_path, "r", encoding="utf-8") as f:
        db = json.load(f)

    # 2. Load Real Trained Checkpoints (PINO, 1D-CNN, BiLSTM)
    ckpt_dir = os.path.join(PROJECT_ROOT, "checkpoints")
    pino_ckpt = args.checkpoint or os.path.join(ckpt_dir, "best_pino_twin.pt")
    cnn_ckpt = args.cnn_checkpoint or os.path.join(ckpt_dir, "baseline_cnn.pt")
    lstm_ckpt = args.lstm_checkpoint or os.path.join(ckpt_dir, "baseline_lstm.pt")

    pino_model = load_trained_pino(pino_ckpt, cfg, device)
    cnn_model, cnn_mean, cnn_std = load_trained_baseline(cnn_ckpt, "cnn", device)
    lstm_model, lstm_mean, lstm_std = load_trained_baseline(lstm_ckpt, "lstm", device)
    print(f"Loaded PINO:   {pino_ckpt}")
    print(f"Loaded 1D-CNN: {cnn_ckpt}")
    print(f"Loaded BiLSTM: {lstm_ckpt}")

    # 3. Evaluate All 3 Real Models on 5 Unseen Target Corridors (132 kV to 765 kV)
    target_line_ids = ["L03", "L10", "L14", "L18", "L20"]
    by_id = {item["id"]: LineParameters.from_dict(item) for item in db["lines"]}
    target_lines = [by_id[lid] for lid in target_line_ids]

    results_table = []
    line_display_names = []
    pino_accuracies, cnn_accuracies, lstm_accuracies = [], [], []
    pino_loc_errors, cnn_loc_errors, lstm_loc_errors = [], [], []

    scatter_data = None

    for lid, line in zip(target_line_ids, target_lines):
        print(f"\nEvaluating on Unseen Line {lid}: {line.name} ({line.voltage_kv:.0f} kV, {line.length_km:.0f} km, {line.conductor})...")
        gen = FaultDatasetGenerator(line, config=cfg, include_raw=True)
        test_samples = generate_balanced_test_set(gen, samples_per_line)

        pino_res = evaluate_on_corridor(pino_model, test_samples, line, device, use_raw_scaler=None)
        cnn_res = evaluate_on_corridor(cnn_model, test_samples, line, device, use_raw_scaler=(cnn_mean, cnn_std))
        lstm_res = evaluate_on_corridor(lstm_model, test_samples, line, device, use_raw_scaler=(lstm_mean, lstm_std))

        line_display_names.append(f"{lid}: {line.voltage_kv:.0f}kV ({line.length_km:.0f}km)")
        pino_accuracies.append(pino_res["accuracy"])
        cnn_accuracies.append(cnn_res["accuracy"])
        lstm_accuracies.append(lstm_res["accuracy"])
        pino_loc_errors.append(pino_res["loc_mae_percent"])
        cnn_loc_errors.append(cnn_res["loc_mae_percent"])
        lstm_loc_errors.append(lstm_res["loc_mae_percent"])

        results_table.append({
            "id": lid,
            "line_name": line.name,
            "voltage_kv": float(line.voltage_kv),
            "length_km": float(line.length_km),
            "conductor": line.conductor,
            "pino_accuracy": pino_res["accuracy"],
            "pino_f1": pino_res["macro_f1"],
            "pino_loc_mae_km": pino_res["loc_mae_km"],
            "pino_loc_mae_percent": pino_res["loc_mae_percent"],
            "pino_non_hif_loc_mae_percent": pino_res["non_hif_loc_mae_percent"],
            "pino_hif_loc_mae_percent": pino_res["hif_loc_mae_percent"],
            "pino_hif_accuracy": pino_res["hif_accuracy"],
            "pino_rf_mae_ohm": pino_res["rf_mae_ohm"],
            "pino_latency_ms": pino_res["latency_ms"],
            "cnn_accuracy": cnn_res["accuracy"],
            "cnn_f1": cnn_res["macro_f1"],
            "cnn_loc_mae_percent": cnn_res["loc_mae_percent"],
            "cnn_latency_ms": cnn_res["latency_ms"],
            "lstm_accuracy": lstm_res["accuracy"],
            "lstm_f1": lstm_res["macro_f1"],
            "lstm_loc_mae_percent": lstm_res["loc_mae_percent"],
            "lstm_latency_ms": lstm_res["latency_ms"],
        })

        # Keep L10 (canonical 400 kV 250 km unseen corridor) for fault-masked scatter plot
        if lid == "L10":
            scatter_data = (line, pino_res)

    # 4. Print Academic Formatted Results Table
    print("\n" + "=" * 114)
    print(
        f"{'Unseen Corridor':<32} | {'PINO Acc':<8} | {'CNN Acc':<8} | {'LSTM Acc':<8} | "
        f"{'PINO MAE':<9} | {'CNN MAE':<8} | {'LSTM MAE':<8} | {'Latency':<8}"
    )
    print("-" * 114)
    for r in results_table:
        print(
            f"{r['line_name'][:32]:<32} | "
            f"{r['pino_accuracy']:>6.1f}%  | "
            f"{r['cnn_accuracy']:>6.1f}%  | "
            f"{r['lstm_accuracy']:>6.1f}%  | "
            f"{r['pino_loc_mae_percent']:>7.2f}%  | "
            f"{r['cnn_loc_mae_percent']:>6.2f}%  | "
            f"{r['lstm_loc_mae_percent']:>6.2f}%  | "
            f"{r['pino_latency_ms']:>5.2f}ms"
        )
    print("=" * 114)

    summary = {
        "mean_pino_accuracy": float(np.mean(pino_accuracies)),
        "mean_cnn_accuracy": float(np.mean(cnn_accuracies)),
        "mean_lstm_accuracy": float(np.mean(lstm_accuracies)),
        "mean_pino_loc_mae_percent": float(np.mean(pino_loc_errors)),
        "mean_pino_non_hif_loc_mae_percent": float(np.mean([r["pino_non_hif_loc_mae_percent"] for r in results_table])),
        "mean_cnn_loc_mae_percent": float(np.mean(cnn_loc_errors)),
        "mean_lstm_loc_mae_percent": float(np.mean(lstm_loc_errors)),
        "mean_pino_latency_ms": float(np.mean([r["pino_latency_ms"] for r in results_table])),
    }
    print(f"Overall Zero-Shot Accuracy:    PINO={summary['mean_pino_accuracy']:.2f}% | CNN={summary['mean_cnn_accuracy']:.2f}% | BiLSTM={summary['mean_lstm_accuracy']:.2f}%")
    print(f"Overall Zero-Shot Loc MAE (%): PINO={summary['mean_pino_loc_mae_percent']:.2f}% (Non-HIF: {summary['mean_pino_non_hif_loc_mae_percent']:.2f}%) | CNN={summary['mean_cnn_loc_mae_percent']:.2f}% | BiLSTM={summary['mean_lstm_loc_mae_percent']:.2f}%")
    print(f"Average PINO Inference Latency: {summary['mean_pino_latency_ms']:.2f} ms")

    # 5. Save Real Plots & JSON Results
    out_dir = os.path.join(PROJECT_ROOT, "results")
    os.makedirs(out_dir, exist_ok=True)

    plot_path = os.path.join(out_dir, "04_zero_shot_corridors_comparison.png")
    plot_zero_shot_comparison(
        line_display_names,
        pino_accuracies,
        cnn_accuracies,
        lstm_accuracies,
        loc_errors=pino_loc_errors,
        cnn_loc_errors=cnn_loc_errors,
        lstm_loc_errors=lstm_loc_errors,
        save_path=plot_path,
    )
    try:
        shutil.copyfile(plot_path, os.path.join(out_dir, "zero_shot_transfer_comparison.png"))
    except OSError:
        pass
    print(f"Saved zero-shot comparison figure to: {plot_path}")

    # Strictly apply fault_mask = (y_true_arr > 0) before scatter plot so NORMAL samples never pollute localization!
    scatter_line, scatter_res = scatter_data
    fault_mask = scatter_res["fault_mask"]
    scatter_path = os.path.join(out_dir, "05_zero_shot_localization_scatter.png")
    plot_zero_shot_scatter(
        scatter_res["true_km_arr"][fault_mask],
        scatter_res["pred_km_arr"][fault_mask],
        length_km=scatter_line.length_km,
        line_name=f"Unseen {scatter_line.voltage_kv:.0f} kV Line ({scatter_line.length_km:.0f} km)",
        save_path=scatter_path,
    )
    print(f"Saved zero-shot spatial localization scatter figure to: {scatter_path}")

    json_path = os.path.join(out_dir, "zero_shot_eval_results.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"per_corridor": results_table, "summary": summary}, f, indent=2)
    print(f"Saved zero-shot evaluation metrics JSON to: {json_path}")


if __name__ == "__main__":
    main()
