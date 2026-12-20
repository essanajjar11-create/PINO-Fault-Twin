# -*- coding: utf-8 -*-
"""
Script: run_training.py
Trains the PINO Digital Twin model (and raw-domain 1D-CNN / BiLSTM baselines)
on the reference 220 kV transmission line (L05).

Saves:
  - checkpoints/best_pino_twin.pt
  - checkpoints/baseline_cnn.pt
  - checkpoints/baseline_lstm.pt
  - results/training_history.json
  - results/01_training_convergence_curves.png
  - results/02_validation_confusion_matrix_11classes.png (+ validation_confusion_matrix.png)
"""

import argparse
import json
import os
import random
import shutil
import sys
import time

import numpy as np
import torch

# Add project root to system path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from src.models.baselines import Baseline1DCNN, BaselineBiLSTM
from src.models.pino_fault_twin import PINOFaultTwin
from src.physics.fault_generator import FaultDatasetGenerator
from src.physics.line_parameters import LineParameters
from src.training.dataset import create_dataloader
from src.training.losses import MultiphysicsPINOLoss
from src.training.trainer import PINOTrainer
from src.utils.config_loader import load_config, set_global_seed
from src.utils.metrics import ModelEvaluator
from src.utils.visualization import plot_confusion_matrix, plot_training_convergence


def generate_balanced_dataset(
    gen: FaultDatasetGenerator,
    count: int,
    include_raw: bool = True,
    shuffle: bool = True,
) -> list[dict]:
    """Generate a class-balanced dataset across all 11 fault classes."""
    classes = gen.FAULT_CLASSES
    n_cls = len(classes)
    samples = [
        gen.generate_sample(fault_type=classes[i % n_cls], include_raw=include_raw)
        for i in range(count)
    ]
    if shuffle:
        random.shuffle(samples)
    return samples


def compute_raw_channel_stats(samples: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Fit per-channel mean/std strictly on training-line raw waveforms (8, 1)."""
    stacked = np.stack([s["features_raw"] for s in samples], axis=0)  # (M, 8, N)
    mean = np.mean(stacked, axis=(0, 2), keepdims=False).astype(np.float32)[:, None]
    std = np.std(stacked, axis=(0, 2), keepdims=False).astype(np.float32)[:, None]
    std = np.where(std < 1e-6, 1.0, std).astype(np.float32)
    return mean, std


def attach_scaled_raw_features(
    samples: list[dict],
    mean: np.ndarray,
    std: np.ndarray,
    key: str = "features_raw_scaled",
) -> None:
    """Apply fixed reference-line standardization to raw waveforms (in-place)."""
    for s in samples:
        s[key] = ((s["features_raw"] - mean) / std).astype(np.float32)


def evaluate_model_on_samples(
    model: torch.nn.Module,
    samples: list[dict],
    line: LineParameters,
    device: torch.device,
    feature_key: str = "features_star",
    batch_size: int = 64,
) -> dict:
    """Evaluate classification, localization, Rf estimation, and inference latency."""
    model.eval()
    loader = create_dataloader(samples, batch_size=batch_size, shuffle=False, feature_key=feature_key)

    y_true, y_pred = [], []
    true_km, pred_km = [], []
    true_rf, pred_rf = [], []
    is_hif_list = []

    with torch.no_grad():
        for batch in loader:
            x = batch["x"].to(device)
            out = model(x)
            pred_c = torch.argmax(out["logits"], dim=-1).cpu().numpy()
            pred_xi = out["xi_f"].cpu().numpy()
            pred_rho = out["rho_f"].cpu().numpy()

            y_pred.extend(pred_c.tolist())
            y_true.extend(batch["class_id"].numpy().tolist())
            true_km.extend(batch["x_f_km"].numpy().tolist())
            pred_km.extend((pred_xi * line.length_km).tolist())
            true_rf.extend(batch["r_f_ohm"].numpy().tolist())
            pred_rf.extend((pred_rho * line.z1_mag).tolist())
            is_hif_list.extend(batch["is_hif"].numpy().tolist())

    # Single-sample latency benchmark (with warmup)
    latencies_ms = []
    n_lat = min(60, len(samples))
    with torch.no_grad():
        if n_lat > 0:
            x0 = torch.from_numpy(samples[0][feature_key]).unsqueeze(0).to(device)
            for _ in range(5):
                _ = model(x0)
        for i in range(n_lat):
            xi_t = torch.from_numpy(samples[i][feature_key]).unsqueeze(0).to(device)
            t0 = time.perf_counter()
            _ = model(xi_t)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    y_true_arr = np.asarray(y_true, dtype=int)
    y_pred_arr = np.asarray(y_pred, dtype=int)
    true_km_arr = np.asarray(true_km, dtype=float)
    pred_km_arr = np.asarray(pred_km, dtype=float)
    true_rf_arr = np.asarray(true_rf, dtype=float)
    pred_rf_arr = np.asarray(pred_rf, dtype=float)
    is_hif_arr = np.asarray(is_hif_list, dtype=bool)

    fault_mask = y_true_arr > 0
    non_hif_mask = fault_mask & (~is_hif_arr)
    hif_mask = fault_mask & is_hif_arr

    cls_metrics = ModelEvaluator.compute_classification_metrics(y_true_arr, y_pred_arr)
    loc_all = ModelEvaluator.compute_localization_metrics(true_km_arr, pred_km_arr, line.length_km, fault_mask)
    loc_non_hif = ModelEvaluator.compute_localization_metrics(true_km_arr, pred_km_arr, line.length_km, non_hif_mask)
    loc_hif = ModelEvaluator.compute_localization_metrics(true_km_arr, pred_km_arr, line.length_km, hif_mask)

    rf_mae_ohm = float(np.mean(np.abs(pred_rf_arr[fault_mask] - true_rf_arr[fault_mask]))) if np.any(fault_mask) else 0.0
    hif_acc = float(np.mean(y_pred_arr[hif_mask] == y_true_arr[hif_mask]) * 100.0) if np.any(hif_mask) else 0.0

    return {
        "accuracy": float(cls_metrics["accuracy"]),
        "precision": float(cls_metrics["precision"]),
        "recall": float(cls_metrics["recall"]),
        "macro_f1": float(cls_metrics["macro_f1"]),
        "confusion_matrix": cls_metrics["confusion_matrix"],
        "loc_mae_km": float(loc_all["mae_km"]),
        "loc_mae_percent": float(loc_all["mae_percent"]),
        "loc_max_err_km": float(loc_all["max_err_km"]),
        "loc_std_err_km": float(loc_all["std_err_km"]),
        "non_hif_loc_mae_km": float(loc_non_hif["mae_km"]),
        "non_hif_loc_mae_percent": float(loc_non_hif["mae_percent"]),
        "hif_loc_mae_km": float(loc_hif["mae_km"]),
        "hif_loc_mae_percent": float(loc_hif["mae_percent"]),
        "hif_accuracy": hif_acc,
        "rf_mae_ohm": rf_mae_ohm,
        "latency_ms": float(np.mean(latencies_ms)) if latencies_ms else 0.0,
    }


def main():
    parser = argparse.ArgumentParser(description="Train PINO Fault Digital Twin and Raw-Domain Baselines on L05")
    parser.add_argument("--config", type=str, default=None, help="Path to YAML config file")
    parser.add_argument("--epochs", type=int, default=None, help="PINO training epochs (overrides config)")
    parser.add_argument("--baseline-epochs", type=int, default=None, help="Baseline CNN/BiLSTM epochs")
    parser.add_argument("--batch-size", type=int, default=None, help="Batch size (overrides config)")
    parser.add_argument("--train-samples", type=int, default=None, help="Training samples on L05")
    parser.add_argument("--val-samples", type=int, default=None, help="Validation samples on L05")
    parser.add_argument("--lr", type=float, default=None, help="Learning rate (overrides config)")
    parser.add_argument("--patience", type=int, default=None, help="Early-stopping patience")
    parser.add_argument("--seed", type=int, default=None, help="Global random seed")
    parser.add_argument("--device", type=str, default=None, help="Device: auto, cpu, or cuda")
    parser.add_argument("--skip-baselines", action="store_true", help="Skip training 1D-CNN and BiLSTM baselines")
    args = parser.parse_args()

    # 1. Load Configuration and Set Deterministic Seed
    cfg = load_config(args.config)
    sys_cfg = cfg.get("system", {})
    model_cfg = cfg.get("model", {})
    train_cfg = cfg.get("training", {})
    data_cfg = cfg.get("data_generation", {})

    seed = int(args.seed if args.seed is not None else sys_cfg.get("random_seed", 42))
    set_global_seed(seed)

    epochs = int(args.epochs if args.epochs is not None else train_cfg.get("epochs", 50))
    baseline_epochs = int(args.baseline_epochs if args.baseline_epochs is not None else min(epochs, 30))
    batch_size = int(args.batch_size if args.batch_size is not None else train_cfg.get("batch_size", 32))
    train_samples = int(args.train_samples if args.train_samples is not None else data_cfg.get("train_samples", 2000))
    val_samples = int(args.val_samples if args.val_samples is not None else data_cfg.get("val_samples", 400))
    lr = float(args.lr if args.lr is not None else train_cfg.get("learning_rate", 1e-3))
    weight_decay = float(train_cfg.get("weight_decay", 1e-4))
    patience = int(args.patience if args.patience is not None else train_cfg.get("patience", 10))
    device_str = args.device if args.device is not None else str(sys_cfg.get("device", "auto"))

    # 2. Load Reference Line L05 (220 kV, 150 km)
    db_path = os.path.join(PROJECT_ROOT, "config", "line_database.json")
    with open(db_path, "r", encoding="utf-8") as f:
        db = json.load(f)

    ref_line_data = next(item for item in db["lines"] if item["id"] == "L05")
    ref_line = LineParameters.from_dict(ref_line_data)
    print(ref_line.summary())

    # 3. Generate Balanced Synthetic Transient Dataset on L05 (with raw & dimensionless features)
    print(f"\n[DATA] Generating {train_samples} train and {val_samples} validation samples on {ref_line.name} (seed={seed})...")
    gen = FaultDatasetGenerator(ref_line, config=cfg, include_raw=True)
    train_data = generate_balanced_dataset(gen, train_samples, include_raw=True, shuffle=True)
    val_data = generate_balanced_dataset(gen, val_samples, include_raw=True, shuffle=False)
    print(
        f"[DATA] Window: {gen.window_samples} samples ({gen.pre_fault_window_samples} pre + "
        f"{gen.post_fault_window_samples} post = {gen.post_fault_buffer_ms:.1f} ms post-fault buffer)"
    )

    train_loader = create_dataloader(train_data, batch_size=batch_size, shuffle=True, feature_key="features_star")
    val_loader = create_dataloader(val_data, batch_size=batch_size, shuffle=False, feature_key="features_star")

    # 4. Initialize & Train Dual-Head PINO Model
    in_channels = int(model_cfg.get("in_channels", 8))
    hidden_channels = int(model_cfg.get("hidden_channels", 64))
    modes = int(model_cfg.get("modes", 16))
    num_layers = int(model_cfg.get("num_layers", 4))
    num_classes = int(model_cfg.get("num_classes", 11))
    dropout = float(model_cfg.get("dropout", 0.05))

    pino_model = PINOFaultTwin(
        in_channels=in_channels,
        hidden_channels=hidden_channels,
        modes=modes,
        num_layers=num_layers,
        num_classes=num_classes,
        dropout=dropout,
    )
    criterion = MultiphysicsPINOLoss.from_config(cfg)

    ckpt_dir = os.path.join(PROJECT_ROOT, "checkpoints")
    out_dir = os.path.join(PROJECT_ROOT, "results")
    os.makedirs(ckpt_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    trainer = PINOTrainer(
        model=pino_model,
        train_loader=train_loader,
        val_loader=val_loader,
        learning_rate=lr,
        weight_decay=weight_decay,
        device=device_str,
        checkpoint_dir=ckpt_dir,
        checkpoint_name="best_pino_twin.pt",
        criterion=criterion,
        line_physics=gen.transformer,
    )

    history = trainer.train(epochs=epochs, patience=patience, verbose=True, load_best_at_end=True)

    # 5. Explicitly Reload Best Checkpoint Before Final Validation Evaluation & Plotting
    best_pino_path = os.path.join(ckpt_dir, "best_pino_twin.pt")
    best_ckpt = torch.load(best_pino_path, map_location=trainer.device, weights_only=False)
    trainer.model.load_state_dict(best_ckpt["model_state_dict"])
    print(f"\n[EVAL] Reloaded best PINO checkpoint from epoch {best_ckpt.get('epoch')} ({best_pino_path})")

    val_eval = evaluate_model_on_samples(
        trainer.model, val_data, ref_line, trainer.device, feature_key="features_star", batch_size=batch_size
    )
    print(f"Final Validation Accuracy:         {val_eval['accuracy']:.2f}%")
    print(f"Final Macro-F1 Score:              {val_eval['macro_f1']:.2f}%")
    print(f"Final Loc MAE (All Faults):        {val_eval['loc_mae_percent']:.2f}% ({val_eval['loc_mae_km']:.2f} km)")
    print(f"Final Loc MAE (Non-HIF Faults):    {val_eval['non_hif_loc_mae_percent']:.2f}% ({val_eval['non_hif_loc_mae_km']:.2f} km)")
    print(f"Final Loc MAE (HIF Faults):        {val_eval['hif_loc_mae_percent']:.2f}% ({val_eval['hif_loc_mae_km']:.2f} km)")
    print(f"Final HIF Classification Acc:      {val_eval['hif_accuracy']:.2f}%")
    print(f"Final Rf Estimation MAE:           {val_eval['rf_mae_ohm']:.2f} Ohm")
    print(f"Mean Single-Sample Latency:        {val_eval['latency_ms']:.2f} ms")

    # Save training history JSON (strictly real measured history)
    history_payload = {
        "seed": seed,
        "line_id": "L05",
        "line_name": ref_line.name,
        "epochs_configured": epochs,
        "epochs_completed": len(history["train_loss"]),
        "best_epoch": int(best_ckpt.get("epoch", trainer.best_epoch)),
        "best_val_loss": float(best_ckpt.get("val_loss", trainer.best_val_loss)),
        "train_samples": train_samples,
        "val_samples": val_samples,
        "batch_size": batch_size,
        "learning_rate": lr,
        "train_loss": history["train_loss"],
        "val_loss": history["val_loss"],
        "val_acc": history["val_acc"],
        "val_loc_error": history["val_loc_error"],
        "train_components": history["train_components"],
        "val_components": history["val_components"],
        "final_val_metrics": {k: v for k, v in val_eval.items() if k != "confusion_matrix"},
    }
    history_path = os.path.join(out_dir, "training_history.json")
    with open(history_path, "w", encoding="utf-8") as f:
        json.dump(history_payload, f, indent=2)
    print(f"Saved training history JSON to: {history_path}")

    # Plot Training Convergence Curves & Confusion Matrix
    conv_path = os.path.join(out_dir, "01_training_convergence_curves.png")
    plot_training_convergence(history, save_path=conv_path)
    print(f"Saved training convergence curves to: {conv_path}")

    cm_path = os.path.join(out_dir, "02_validation_confusion_matrix_11classes.png")
    plot_confusion_matrix(
        val_eval["confusion_matrix"],
        class_names=FaultDatasetGenerator.FAULT_CLASSES,
        title=f"Validation Confusion Matrix on {ref_line.name} (Acc: {val_eval['accuracy']:.1f}%)",
        save_path=cm_path,
    )
    try:
        shutil.copyfile(cm_path, os.path.join(out_dir, "validation_confusion_matrix.png"))
    except OSError:
        pass
    print(f"Saved confusion matrix figure to: {cm_path}")

    # 6. Train & Save Raw-Domain Baselines (1D-CNN and BiLSTM) on Fixed L05 Standardization
    # Demonstrates the real Calibration Bottleneck when deployed on unseen voltages/lengths without Similitude!
    if not args.skip_baselines:
        print("\n" + "=" * 75)
        print("TRAINING RAW-DOMAIN BASELINES ON L05 (FIXED L05 STANDARDIZATION)")
        print("=" * 75)
        raw_mean, raw_std = compute_raw_channel_stats(train_data)
        attach_scaled_raw_features(train_data, raw_mean, raw_std, key="features_raw_scaled")
        attach_scaled_raw_features(val_data, raw_mean, raw_std, key="features_raw_scaled")

        raw_train_loader = create_dataloader(
            train_data, batch_size=batch_size, shuffle=True, feature_key="features_raw_scaled"
        )
        raw_val_loader = create_dataloader(
            val_data, batch_size=batch_size, shuffle=False, feature_key="features_raw_scaled"
        )
        baseline_loss_weights = {
            "lambda_class": float(cfg.get("physics", {}).get("lambda_data_class", 1.0)),
            "lambda_loc": float(cfg.get("physics", {}).get("lambda_data_loc", 10.0)),
            "lambda_res": float(cfg.get("physics", {}).get("lambda_data_res", 1.0)),
            "lambda_pde": 0.0,
            "lambda_bc": 0.0,
            "lambda_hif": 0.0,
            "lambda_recon": 0.0,
        }

        baseline_specs = [
            ("Baseline1DCNN", Baseline1DCNN(in_channels=in_channels, num_classes=num_classes), "baseline_cnn.pt", {}),
            ("BaselineBiLSTM", BaselineBiLSTM(in_channels=in_channels, hidden_dim=64, num_classes=num_classes), "baseline_lstm.pt", {"hidden_dim": 64}),
        ]
        baseline_summaries = {}
        for name, bmodel, ckpt_name, extra_meta in baseline_specs:
            set_global_seed(seed)
            btrainer = PINOTrainer(
                model=bmodel,
                train_loader=raw_train_loader,
                val_loader=raw_val_loader,
                learning_rate=lr,
                weight_decay=weight_decay,
                device=device_str,
                checkpoint_dir=ckpt_dir,
                checkpoint_name=ckpt_name,
                loss_weights=baseline_loss_weights,
            )
            btrainer.train(epochs=baseline_epochs, patience=patience, verbose=True, load_best_at_end=True)

            bpath = os.path.join(ckpt_dir, ckpt_name)
            bckpt = torch.load(bpath, map_location=btrainer.device, weights_only=False)
            btrainer.model.load_state_dict(bckpt["model_state_dict"])

            beval = evaluate_model_on_samples(
                btrainer.model, val_data, ref_line, btrainer.device,
                feature_key="features_raw_scaled", batch_size=batch_size,
            )
            # Persist fixed L05 raw scaler inside the baseline checkpoint for honest zero-shot evaluation
            bckpt["feature_mean"] = raw_mean
            bckpt["feature_std"] = raw_std
            bckpt["in_channels"] = in_channels
            bckpt["num_classes"] = num_classes
            bckpt["reference_line_id"] = "L05"
            bckpt["val_metrics"] = {k: v for k, v in beval.items() if k != "confusion_matrix"}
            bckpt.update(extra_meta)
            torch.save(bckpt, bpath)

            baseline_summaries[name] = bckpt["val_metrics"]
            print(
                f"[{name}] L05 Val Acc: {beval['accuracy']:.2f}% | "
                f"Loc MAE: {beval['loc_mae_percent']:.2f}% | Latency: {beval['latency_ms']:.2f} ms | Saved: {bpath}"
            )

        history_payload["baselines_l05_val"] = baseline_summaries
        with open(history_path, "w", encoding="utf-8") as f:
            json.dump(history_payload, f, indent=2)


if __name__ == "__main__":
    main()
