# -*- coding: utf-8 -*-
"""
Script: run_benchmarks.py
Comprehensive Protection & Diagnostics Benchmark (100% Real Measured Evaluations):
Compares REAL trained & physics-emulated methods on BOTH:
  - L05 (220 kV, 150 km — In-Distribution Reference Corridor)
  - L10 (400 kV, 250 km — Unseen Zero-Shot Corridor)

Methods evaluated:
  1. PINO Digital Twin (Trained on L05 dimensionless Buckingham Pi waveforms)
  2. Classical 1D-CNN  (Trained on L05 standardized raw waveforms)
  3. Classical BiLSTM  (Trained on L05 standardized raw waveforms)
  4. Numerical Mho Distance Relay (Actual apparent impedance & Zone 1 under-reach)
  5. Bewley Traveling Wave (TW) Locator (Actual high-pass TKEO waveform localization)
"""

import argparse
import json
import os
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
from src.protection.distance_relay import DistanceRelay
from src.protection.traveling_wave_relay import TravelingWaveLocator
from src.utils.config_loader import load_config, set_global_seed
from src.utils.metrics import ModelEvaluator
from src.utils.visualization import plot_benchmarks_comparison


def generate_balanced_test_set(gen: FaultDatasetGenerator, count: int) -> list[dict]:
    classes = gen.FAULT_CLASSES
    n_cls = len(classes)
    return [
        gen.generate_sample(fault_type=classes[i % n_cls], include_raw=True)
        for i in range(count)
    ]


def eval_neural_model(
    model: torch.nn.Module,
    data: list[dict],
    target_line: LineParameters,
    device: torch.device,
    raw_scaler: tuple[np.ndarray, np.ndarray] | None = None,
) -> dict:
    model.eval()
    y_true, y_pred = [], []
    true_km, pred_km = [], []
    true_rf, pred_rf = [], []
    latencies = []

    def get_x(item: dict) -> torch.Tensor:
        if raw_scaler is None:
            arr = item["features_star"]
        else:
            mean, std = raw_scaler
            arr = ((item["features_raw"] - mean) / std).astype(np.float32)
        return torch.from_numpy(arr).unsqueeze(0).to(device)

    with torch.no_grad():
        if data:
            xw = get_x(data[0])
            for _ in range(3):
                _ = model(xw)

        for item in data:
            x = get_x(item)
            t0 = time.perf_counter()
            out = model(x)
            latencies.append((time.perf_counter() - t0) * 1000.0)

            y_pred.append(int(torch.argmax(out["logits"], dim=-1).item()))
            y_true.append(int(item["class_id"]))
            true_km.append(float(item["x_f_km"]))
            pred_km.append(float(out["xi_f"].item()) * target_line.length_km)
            true_rf.append(float(item["r_f_ohm"]))
            pred_rf.append(float(out["rho_f"].item()) * target_line.z1_mag)

    y_t = np.asarray(y_true, dtype=int)
    y_p = np.asarray(y_pred, dtype=int)
    t_km = np.asarray(true_km, dtype=float)
    p_km = np.asarray(pred_km, dtype=float)
    fault_mask = y_t > 0

    cls_m = ModelEvaluator.compute_classification_metrics(y_t, y_p)
    loc_m = ModelEvaluator.compute_localization_metrics(t_km, p_km, target_line.length_km, fault_mask)
    return {
        "accuracy": float(cls_m["accuracy"]),
        "macro_f1": float(cls_m["macro_f1"]),
        "loc_mae_percent": float(loc_m["mae_percent"]),
        "loc_mae_km": float(loc_m["mae_km"]),
        "latency_ms": float(np.mean(latencies)) if latencies else 0.0,
        "pred_rf_ohm": pred_rf,
    }


def eval_distance_relay(
    relay: DistanceRelay,
    data: list[dict],
    pino_pred_rf: list[float] | None = None,
) -> dict:
    """
    Evaluate real numerical Mho Distance Relay on actual test fault scenarios:
      - Apparent loop impedance Z_app(xi, Rf, fault_type)
      - Zone 1 under-reach count (internal faults with xi <= zone1_reach_ratio failing Zone 1)
      - Apparent impedance distance error |clip(|Z_app|/|Z_1|, 0, 1) - xi| * 100%
      - Zone 1 dependability rate (correct Zone 1 trip decisions across internal Zone 1 faults)
      - PINO Adaptive Quad mitigation rate (when pino_pred_rf is supplied)
    """
    under_reaches = 0
    z1_internal_faults = 0
    total_faults = 0
    correct_z1_decisions = 0
    loc_errors_pct = []
    compute_lat_ms = []

    adaptive_under_reaches = 0
    adaptive_over_reaches = 0
    z1_external_faults = 0

    for idx, item in enumerate(data):
        if item["class_id"] <= 0:
            continue
        total_faults += 1
        xi = float(item["xi_f"])
        rf = float(item["r_f_ohm"])
        ft = str(item["fault_type"])

        t0 = time.perf_counter()
        z_app = relay.synthesize_apparent_impedance(xi, rf, fault_type=ft)
        mho_res = relay.evaluate_mho_trip(z_app)
        is_under = relay.check_under_reach(xi, rf, fault_type=ft)
        compute_lat_ms.append((time.perf_counter() - t0) * 1000.0)

        in_z1 = xi <= relay.zone1_reach_ratio
        if in_z1:
            z1_internal_faults += 1
            if is_under:
                under_reaches += 1
        else:
            z1_external_faults += 1

        if bool(mho_res["trip_z1"]) == in_z1:
            correct_z1_decisions += 1

        # Apparent impedance-based fault distance estimate (clipped to line length)
        xi_est = float(np.clip(abs(z_app) / max(abs(relay.z1_line), 1e-6), 0.0, 1.0))
        loc_errors_pct.append(abs(xi_est - xi) * 100.0)

        if pino_pred_rf is not None:
            adapt = relay.compute_adaptive_zone1_reach(estimated_rf_ohm=pino_pred_rf[idx], safety_margin=0.05)
            adapt_trip = relay.evaluate_adaptive_quad_trip(z_app, adapt)
            if in_z1 and not adapt_trip:
                adaptive_under_reaches += 1
            if (not in_z1) and adapt_trip:
                adaptive_over_reaches += 1

    z1_decision_acc = (correct_z1_decisions / max(1, total_faults)) * 100.0
    # Full-cycle 50 Hz phasor estimation window (20.0 ms) + measured relay decision compute time
    mho_latency_ms = 20.0 + (float(np.mean(compute_lat_ms)) if compute_lat_ms else 0.0)

    return {
        "zone1_decision_accuracy": float(z1_decision_acc),
        "under_reaches": int(under_reaches),
        "z1_internal_faults": int(z1_internal_faults),
        "total_faults": int(total_faults),
        "under_reach_rate_percent": float((under_reaches / max(1, z1_internal_faults)) * 100.0),
        "loc_mae_percent": float(np.mean(loc_errors_pct)) if loc_errors_pct else 0.0,
        "latency_ms": float(mho_latency_ms),
        "adaptive_under_reaches": int(adaptive_under_reaches),
        "adaptive_over_reaches": int(adaptive_over_reaches),
        "z1_external_faults": int(z1_external_faults),
    }


def eval_traveling_wave_locator(
    tw: TravelingWaveLocator,
    data: list[dict],
    sampling_rate_hz: float,
) -> dict:
    """
    Evaluate real TravelingWaveLocator (high-pass TKEO single-ended localization)
    directly on actual 3-phase fault current waveforms from the test set.
    """
    dt = 1.0 / float(sampling_rate_hz)
    errors_pct = []
    detected_faults = 0
    total_faults = 0
    latencies_ms = []

    for item in data:
        if item["class_id"] <= 0:
            continue
        total_faults += 1
        i_abc_raw = item["features_raw"][4:7, :]  # (3, N) physical 3-phase currents [A]

        t0 = time.perf_counter()
        x_est_km = tw.locate_from_waveform(i_abc_raw, dt=dt, threshold=0.25)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        if x_est_km > 0.0:
            detected_faults += 1
        err_pct = abs(x_est_km - float(item["x_f_km"])) / tw.length_km * 100.0
        errors_pct.append(err_pct)

    # Physical round-trip observation wait (2 * L / v_wave in ms) + measured TKEO compute latency
    rt_wait_ms = (2.0 * tw.length_km / tw.v_wave_km_s) * 1000.0
    total_lat_ms = rt_wait_ms + (float(np.mean(latencies_ms)) if latencies_ms else 0.0)

    return {
        "wavefront_detection_rate": float((detected_faults / max(1, total_faults)) * 100.0),
        "loc_mae_percent": float(np.mean(errors_pct)) if errors_pct else 0.0,
        "loc_median_percent": float(np.median(errors_pct)) if errors_pct else 0.0,
        "latency_ms": float(total_lat_ms),
        "compute_ms": float(np.mean(latencies_ms)) if latencies_ms else 0.0,
    }


def main():
    parser = argparse.ArgumentParser(description="Comprehensive Real Protection Benchmark")
    parser.add_argument("--config", type=str, default=None, help="Path to YAML config file")
    parser.add_argument("--n-test", type=int, default=None, help="Number of test cases per corridor")
    parser.add_argument("--checkpoint", type=str, default=None, help="Trained PINO checkpoint path")
    parser.add_argument("--cnn-checkpoint", type=str, default=None, help="Trained 1D-CNN checkpoint path")
    parser.add_argument("--lstm-checkpoint", type=str, default=None, help="Trained BiLSTM checkpoint path")
    parser.add_argument("--seed", type=int, default=None, help="Global random seed")
    parser.add_argument("--device", type=str, default=None, help="Device: auto, cpu, or cuda")
    args = parser.parse_args()

    cfg = load_config(args.config)
    sys_cfg = cfg.get("system", {})
    model_cfg = cfg.get("model", {})
    data_cfg = cfg.get("data_generation", {})
    relay_cfg = cfg.get("protection_benchmark", {}).get("distance_relay", {})

    seed = int(args.seed if args.seed is not None else sys_cfg.get("random_seed", 42))
    set_global_seed(seed + 200)

    n_test = int(args.n_test if args.n_test is not None else data_cfg.get("test_samples_per_line", 220))
    dev_cfg = args.device if args.device is not None else str(sys_cfg.get("device", "auto"))
    device = torch.device("cuda" if (dev_cfg == "auto" and torch.cuda.is_available()) else ("cpu" if dev_cfg == "auto" else dev_cfg))

    print("=" * 94)
    print("COMPREHENSIVE BENCHMARK: PINO vs 1D-CNN vs BiLSTM vs MHO RELAY vs TRAVELING WAVE (100% REAL)")
    print(f"Device: {device} | Test cases per corridor: {n_test} | Seed: {seed + 200}")
    print("=" * 94)

    db_path = os.path.join(PROJECT_ROOT, "config", "line_database.json")
    with open(db_path, "r", encoding="utf-8") as f:
        db = json.load(f)

    line_ref = LineParameters.from_dict(next(item for item in db["lines"] if item["id"] == "L05"))
    line_unseen = LineParameters.from_dict(next(item for item in db["lines"] if item["id"] == "L10"))

    gen_ref = FaultDatasetGenerator(line_ref, config=cfg, include_raw=True)
    gen_unseen = FaultDatasetGenerator(line_unseen, config=cfg, include_raw=True)

    print(f"Generating {n_test} balanced test cases for Reference Line L05 (220 kV) and Unseen Line L10 (400 kV)...")
    data_ref = generate_balanced_test_set(gen_ref, n_test)
    data_unseen = generate_balanced_test_set(gen_unseen, n_test)

    # Load real trained checkpoints
    ckpt_dir = os.path.join(PROJECT_ROOT, "checkpoints")
    pino_ckpt_path = args.checkpoint or os.path.join(ckpt_dir, "best_pino_twin.pt")
    cnn_ckpt_path = args.cnn_checkpoint or os.path.join(ckpt_dir, "baseline_cnn.pt")
    lstm_ckpt_path = args.lstm_checkpoint or os.path.join(ckpt_dir, "baseline_lstm.pt")

    for label, path in [("PINO", pino_ckpt_path), ("1D-CNN", cnn_ckpt_path), ("BiLSTM", lstm_ckpt_path)]:
        if not os.path.exists(path):
            raise FileNotFoundError(f"{label} checkpoint missing at '{path}'. Run scripts/run_training.py first.")

    pino = PINOFaultTwin(
        in_channels=int(model_cfg.get("in_channels", 8)),
        hidden_channels=int(model_cfg.get("hidden_channels", 64)),
        modes=int(model_cfg.get("modes", 16)),
        num_layers=int(model_cfg.get("num_layers", 4)),
        num_classes=int(model_cfg.get("num_classes", 11)),
        dropout=float(model_cfg.get("dropout", 0.05)),
    ).to(device)
    pino.load_state_dict(torch.load(pino_ckpt_path, map_location=device, weights_only=False)["model_state_dict"])

    cnn_ckpt = torch.load(cnn_ckpt_path, map_location=device, weights_only=False)
    cnn = Baseline1DCNN(
        in_channels=int(cnn_ckpt.get("in_channels", 8)),
        num_classes=int(cnn_ckpt.get("num_classes", 11)),
    ).to(device)
    cnn.load_state_dict(cnn_ckpt["model_state_dict"])
    cnn_scaler = (np.asarray(cnn_ckpt["feature_mean"], dtype=np.float32), np.asarray(cnn_ckpt["feature_std"], dtype=np.float32))

    lstm_ckpt = torch.load(lstm_ckpt_path, map_location=device, weights_only=False)
    lstm = BaselineBiLSTM(
        in_channels=int(lstm_ckpt.get("in_channels", 8)),
        hidden_dim=int(lstm_ckpt.get("hidden_dim", 64)),
        num_classes=int(lstm_ckpt.get("num_classes", 11)),
    ).to(device)
    lstm.load_state_dict(lstm_ckpt["model_state_dict"])
    lstm_scaler = (np.asarray(lstm_ckpt["feature_mean"], dtype=np.float32), np.asarray(lstm_ckpt["feature_std"], dtype=np.float32))

    # Distance Relay & Traveling Wave Locator
    z1_pct = float(relay_cfg.get("zone1_reach_percent", 80.0))
    z2_pct = float(relay_cfg.get("zone2_reach_percent", 120.0))
    z3_pct = float(relay_cfg.get("zone3_reach_percent", 150.0))

    mho_ref = DistanceRelay(line_ref, zone1_reach_percent=z1_pct, zone2_reach_percent=z2_pct, zone3_reach_percent=z3_pct)
    mho_unseen = DistanceRelay(line_unseen, zone1_reach_percent=z1_pct, zone2_reach_percent=z2_pct, zone3_reach_percent=z3_pct)
    tw_ref = TravelingWaveLocator(line_ref)
    tw_unseen = TravelingWaveLocator(line_unseen)

    print("\nEvaluating all 5 methods on L05 (In-Distribution, 220 kV)...")
    pino_ref = eval_neural_model(pino, data_ref, line_ref, device, raw_scaler=None)
    cnn_ref = eval_neural_model(cnn, data_ref, line_ref, device, raw_scaler=cnn_scaler)
    lstm_ref = eval_neural_model(lstm, data_ref, line_ref, device, raw_scaler=lstm_scaler)
    relay_ref = eval_distance_relay(mho_ref, data_ref, pino_pred_rf=pino_ref["pred_rf_ohm"])
    tw_res_ref = eval_traveling_wave_locator(tw_ref, data_ref, sampling_rate_hz=gen_ref.fs)

    print("Evaluating all 5 methods on L10 (Zero-Shot Transfer, 400 kV)...")
    pino_un = eval_neural_model(pino, data_unseen, line_unseen, device, raw_scaler=None)
    cnn_un = eval_neural_model(cnn, data_unseen, line_unseen, device, raw_scaler=cnn_scaler)
    lstm_un = eval_neural_model(lstm, data_unseen, line_unseen, device, raw_scaler=lstm_scaler)
    relay_un = eval_distance_relay(mho_unseen, data_unseen, pino_pred_rf=pino_un["pred_rf_ohm"])
    tw_res_un = eval_traveling_wave_locator(tw_unseen, data_unseen, sampling_rate_hz=gen_unseen.fs)

    print("\n" + "=" * 102)
    print(f"{'Method / Model':<24} | {'L05 Acc/Dep':<12} | {'L05 Loc MAE':<14} | {'L10 Acc/Dep':<12} | {'L10 Loc MAE':<14} | {'Latency':<9}")
    print("-" * 102)
    print(f"{'PINO Twin (Ours)':<24} | {pino_ref['accuracy']:>10.1f}% | {pino_ref['loc_mae_percent']:>12.2f}% | {pino_un['accuracy']:>10.1f}% | {pino_un['loc_mae_percent']:>12.2f}% | {pino_ref['latency_ms']:>6.2f} ms")
    print(f"{'1D-CNN Baseline':<24} | {cnn_ref['accuracy']:>10.1f}% | {cnn_ref['loc_mae_percent']:>12.2f}% | {cnn_un['accuracy']:>10.1f}% | {cnn_un['loc_mae_percent']:>12.2f}% | {cnn_ref['latency_ms']:>6.2f} ms")
    print(f"{'BiLSTM Baseline':<24} | {lstm_ref['accuracy']:>10.1f}% | {lstm_ref['loc_mae_percent']:>12.2f}% | {lstm_un['accuracy']:>10.1f}% | {lstm_un['loc_mae_percent']:>12.2f}% | {lstm_ref['latency_ms']:>6.2f} ms")
    print(f"{'Mho Distance Relay':<24} | {relay_ref['zone1_decision_accuracy']:>10.1f}% | {relay_ref['loc_mae_percent']:>12.2f}% | {relay_un['zone1_decision_accuracy']:>10.1f}% | {relay_un['loc_mae_percent']:>12.2f}% | {relay_ref['latency_ms']:>6.2f} ms")
    print(f"{'Traveling Wave (TKEO)':<24} | {tw_res_ref['wavefront_detection_rate']:>10.1f}% | {tw_res_ref['loc_mae_percent']:>12.2f}% | {tw_res_un['wavefront_detection_rate']:>10.1f}% | {tw_res_un['loc_mae_percent']:>12.2f}% | {tw_res_ref['latency_ms']:>6.2f} ms")
    print("=" * 102)
    print(
        f"Mho Zone 1 Under-Reaches: L05={relay_ref['under_reaches']}/{relay_ref['z1_internal_faults']} "
        f"(PINO Adaptive Quad: {relay_ref['adaptive_under_reaches']}, Over-Reach: {relay_ref['adaptive_over_reaches']}) | "
        f"L10={relay_un['under_reaches']}/{relay_un['z1_internal_faults']} "
        f"(PINO Adaptive Quad: {relay_un['adaptive_under_reaches']}, Over-Reach: {relay_un['adaptive_over_reaches']})"
    )

    # Save Real Benchmark Figure & JSON
    out_dir = os.path.join(PROJECT_ROOT, "results")
    os.makedirs(out_dir, exist_ok=True)
    bench_path = os.path.join(out_dir, "06_benchmarks_performance_comparison.png")

    models = ["PINO (Ours)", "1D-CNN", "BiLSTM", "Mho Relay", "TW Locator"]
    in_dist_scores = [
        pino_ref["accuracy"],
        cnn_ref["accuracy"],
        lstm_ref["accuracy"],
        relay_ref["zone1_decision_accuracy"],
        tw_res_ref["wavefront_detection_rate"],
    ]
    zero_shot_scores = [
        pino_un["accuracy"],
        cnn_un["accuracy"],
        lstm_un["accuracy"],
        relay_un["zone1_decision_accuracy"],
        tw_res_un["wavefront_detection_rate"],
    ]
    latencies = [
        pino_ref["latency_ms"],
        cnn_ref["latency_ms"],
        lstm_ref["latency_ms"],
        relay_ref["latency_ms"],
        tw_res_ref["latency_ms"],
    ]
    # Zero-shot L10 localization MAE (%) directly highlights real transfer accuracy
    loc_errors_zs = [
        pino_un["loc_mae_percent"],
        cnn_un["loc_mae_percent"],
        lstm_un["loc_mae_percent"],
        relay_un["loc_mae_percent"],
        tw_res_un["loc_mae_percent"],
    ]

    plot_benchmarks_comparison(
        models=models,
        in_dist_acc=in_dist_scores,
        zero_shot_acc=zero_shot_scores,
        latencies_ms=latencies,
        loc_errors=loc_errors_zs,
        save_path=bench_path,
    )
    print(f"Saved benchmark performance comparison figure to: {bench_path}")

    def _strip_lists(d: dict) -> dict:
        return {k: v for k, v in d.items() if not isinstance(v, list)}

    bench_json = {
        "n_test_per_line": n_test,
        "in_dist_L05": {
            "PINO": _strip_lists(pino_ref),
            "1D-CNN": _strip_lists(cnn_ref),
            "BiLSTM": _strip_lists(lstm_ref),
            "Mho_Distance_Relay": relay_ref,
            "Traveling_Wave_Locator": tw_res_ref,
        },
        "zero_shot_L10": {
            "PINO": _strip_lists(pino_un),
            "1D-CNN": _strip_lists(cnn_un),
            "BiLSTM": _strip_lists(lstm_un),
            "Mho_Distance_Relay": relay_un,
            "Traveling_Wave_Locator": tw_res_un,
        },
    }
    json_path = os.path.join(out_dir, "benchmark_results.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(bench_json, f, indent=2)
    print(f"Saved benchmark metrics JSON to: {json_path}")


if __name__ == "__main__":
    main()
