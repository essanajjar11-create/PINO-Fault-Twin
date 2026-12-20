# -*- coding: utf-8 -*-
"""
PINO Digital Twin Training Engine.

Orchestrates multi-objective training, cosine annealing learning-rate schedule,
early stopping, per-experiment model checkpointing, loss-component tracking,
and automatic restoration of best validation weights at the end of training.
"""

from __future__ import annotations

import inspect
import os
import time
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR

from .losses import MultiphysicsPINOLoss


LOSS_COMPONENT_KEYS = (
    "loss_class",
    "loss_loc",
    "loss_res",
    "loss_recon",
    "loss_pde",
    "loss_bc",
    "loss_hif",
)


def _normalize_loss_weights(loss_weights: dict[str, Any]) -> dict[str, Any]:
    """Map config-style or constructor-style weight keys to ``MultiphysicsPINOLoss`` kwargs."""
    alias_map = {
        "lambda_data_class": "lambda_class",
        "lambda_data_loc": "lambda_loc",
        "lambda_data_res": "lambda_res",
        "lambda_telegrapher": "lambda_pde",
        "lambda_boundary": "lambda_bc",
    }
    normalized: dict[str, Any] = {}
    for key, val in loss_weights.items():
        mapped = alias_map.get(key, key)
        if mapped in {
            "lambda_class",
            "lambda_loc",
            "lambda_res",
            "lambda_pde",
            "lambda_bc",
            "lambda_hif",
            "lambda_recon",
            "label_smoothing",
            "huber_beta",
            "post_fault_start_idx",
            "hif_rho_threshold",
            "arc_theta_s",
        }:
            normalized[mapped] = val
    # Respect boolean loss toggles if a physics config dict was passed directly
    if loss_weights.get("telegrapher_loss") is False:
        normalized["lambda_pde"] = 0.0
    if loss_weights.get("boundary_condition_loss") is False:
        normalized["lambda_bc"] = 0.0
    if loss_weights.get("hif_loss") is False:
        normalized["lambda_hif"] = 0.0
    return normalized


class PINOTrainer:
    """
    Reusable training and validation engine for ``PINOFaultTwin`` as well as
    baseline models (``Baseline1DCNN``, ``BaselineBiLSTM``, ``BaselineMLP``) and
    ablation studies.
    """

    def __init__(
        self,
        model: nn.Module,
        train_loader,
        val_loader,
        learning_rate: float = 1e-3,
        weight_decay: float = 1e-4,
        device: str = "auto",
        checkpoint_dir: str = "checkpoints",
        checkpoint_name: str = "best_pino_twin.pt",
        criterion: nn.Module | None = None,
        loss_weights: dict[str, Any] | None = None,
        line_physics=None,
        input_key: str = "x",
    ):
        if device == "auto":
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        self.model = model.to(self.device)
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.checkpoint_dir = checkpoint_dir
        self.checkpoint_name = checkpoint_name
        self.best_checkpoint_path = os.path.join(self.checkpoint_dir, self.checkpoint_name)
        self.line_physics = line_physics
        self.input_key = input_key
        os.makedirs(self.checkpoint_dir, exist_ok=True)

        if criterion is not None:
            self.criterion = criterion
        elif loss_weights is not None:
            self.criterion = MultiphysicsPINOLoss(**_normalize_loss_weights(loss_weights))
        else:
            self.criterion = MultiphysicsPINOLoss()

        sig = inspect.signature(self.criterion.forward)
        self._criterion_accepts_physics = (
            "line_physics" in sig.parameters
            or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
        )

        self.optimizer = AdamW(self.model.parameters(), lr=learning_rate, weight_decay=weight_decay)

        self.best_val_loss: float = float("inf")
        self.best_epoch: int = 0
        self._last_train_components: dict[str, float] = {k: 0.0 for k in LOSS_COMPONENT_KEYS}

        self.history: dict[str, Any] = {
            "train_loss": [],
            "val_loss": [],
            "val_acc": [],
            "val_loc_error": [],
            "train_components": {k: [] for k in LOSS_COMPONENT_KEYS},
            "val_components": {k: [] for k in LOSS_COMPONENT_KEYS},
        }

    def _prepare_batch(self, batch: dict) -> tuple[torch.Tensor, dict]:
        x = batch[self.input_key].to(self.device)
        targets = {
            "class_id": batch["class_id"].to(self.device),
            "xi_f": batch["xi_f"].to(self.device),
            "rho_f": batch["rho_f"].to(self.device),
            "x": x,
        }
        if "is_hif" in batch:
            targets["is_hif"] = batch["is_hif"].to(self.device)
        if "r_f_ohm" in batch:
            targets["r_f_ohm"] = batch["r_f_ohm"].to(self.device)
        if "tau" in batch:
            targets["tau"] = batch["tau"].to(self.device)
        if "post_fault_start" in batch:
            targets["post_fault_start"] = batch["post_fault_start"].to(self.device)
        return x, targets

    def _compute_losses(self, outputs: dict, targets: dict) -> dict:
        if self._criterion_accepts_physics:
            return self.criterion(outputs, targets, line_physics=self.line_physics)
        return self.criterion(outputs, targets)

    def train_epoch(self) -> float:
        """Run one training epoch and return mean total loss."""
        self.model.train()
        total_epoch_loss = 0.0
        comp_sums = {k: 0.0 for k in LOSS_COMPONENT_KEYS}
        n_batches = 0

        for batch in self.train_loader:
            x, targets = self._prepare_batch(batch)

            self.optimizer.zero_grad()
            outputs = self.model(x)
            losses = self._compute_losses(outputs, targets)
            loss = losses["total_loss"]

            loss.backward()
            # Gradient clipping for FNO / BiLSTM numerical stability
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
            self.optimizer.step()

            total_epoch_loss += float(loss.item())
            for k in LOSS_COMPONENT_KEYS:
                if k in losses:
                    val = losses[k]
                    comp_sums[k] += float(val.item() if torch.is_tensor(val) else val)
            n_batches += 1

        denom = max(1, n_batches)
        self._last_train_components = {k: comp_sums[k] / denom for k in LOSS_COMPONENT_KEYS}
        return total_epoch_loss / denom

    def evaluate(self, loader) -> dict:
        """Evaluate model on a DataLoader, returning loss, accuracy, loc error, and components."""
        self.model.eval()
        total_loss = 0.0
        comp_sums = {k: 0.0 for k in LOSS_COMPONENT_KEYS}
        n_batches = 0
        correct_class = 0
        total_samples = 0
        loc_errors_percent: list[float] = []

        with torch.no_grad():
            for batch in loader:
                x, targets = self._prepare_batch(batch)

                outputs = self.model(x)
                losses = self._compute_losses(outputs, targets)
                total_loss += float(losses["total_loss"].item())
                for k in LOSS_COMPONENT_KEYS:
                    if k in losses:
                        val = losses[k]
                        comp_sums[k] += float(val.item() if torch.is_tensor(val) else val)
                n_batches += 1

                pred_class = torch.argmax(outputs["logits"], dim=-1)
                correct_class += int((pred_class == targets["class_id"]).sum().item())
                total_samples += int(x.size(0))

                # Location error in percentage of line length (fault samples only)
                fault_mask = targets["class_id"] > 0
                if fault_mask.sum() > 0:
                    pred_xi = outputs["xi_f"][fault_mask]
                    true_xi = targets["xi_f"][fault_mask]
                    err = torch.abs(pred_xi - true_xi) * 100.0
                    loc_errors_percent.extend(err.cpu().numpy().tolist())

        denom = max(1, n_batches)
        acc = (correct_class / total_samples) * 100.0 if total_samples > 0 else 0.0
        mean_loc_err = float(np.mean(loc_errors_percent)) if loc_errors_percent else 0.0

        return {
            "loss": total_loss / denom,
            "accuracy": float(acc),
            "mean_loc_error_percent": mean_loc_err,
            "loss_components": {k: comp_sums[k] / denom for k in LOSS_COMPONENT_KEYS},
        }

    def train(
        self,
        epochs: int = 30,
        patience: int = 10,
        verbose: bool = True,
        load_best_at_end: bool = True,
    ) -> dict:
        """
        Execute training loop with cosine LR annealing, early stopping, and
        best-checkpoint persistence.

        Args:
            epochs: Maximum number of training epochs.
            patience: Early-stopping patience on validation loss.
            verbose: Print per-epoch progress summary.
            load_best_at_end: If ``True`` (default), reload the best checkpoint
                weights back into ``self.model`` before returning.

        Returns:
            Training history dictionary containing ``train_loss``, ``val_loss``,
            ``val_acc``, ``val_loc_error``, ``train_components``, and ``val_components``.
        """
        scheduler = CosineAnnealingLR(self.optimizer, T_max=max(1, epochs), eta_min=1e-5)
        best_val_loss = float("inf")
        patience_counter = 0

        if verbose:
            print("=" * 70)
            print(f"Starting Model Training ({self.model.__class__.__name__}) on device: {self.device}")
            print(
                f"Total Epochs: {epochs} | Train Batches: {len(self.train_loader)} | "
                f"Val Batches: {len(self.val_loader)} | Checkpoint: {self.checkpoint_name}"
            )
            print("=" * 70)

        start_time = time.time()
        for epoch in range(1, epochs + 1):
            t0 = time.time()
            train_loss = self.train_epoch()
            val_metrics = self.evaluate(self.val_loader)
            scheduler.step()

            self.history["train_loss"].append(float(train_loss))
            self.history["val_loss"].append(float(val_metrics["loss"]))
            self.history["val_acc"].append(float(val_metrics["accuracy"]))
            self.history["val_loc_error"].append(float(val_metrics["mean_loc_error_percent"]))

            for k in LOSS_COMPONENT_KEYS:
                self.history["train_components"][k].append(float(self._last_train_components.get(k, 0.0)))
                self.history["val_components"][k].append(float(val_metrics["loss_components"].get(k, 0.0)))

            elapsed = time.time() - t0

            if verbose:
                print(
                    f"Epoch [{epoch:02d}/{epochs:02d}] ({elapsed:.1f}s) | "
                    f"Train Loss: {train_loss:.4f} | "
                    f"Val Loss: {val_metrics['loss']:.4f} | "
                    f"Val Acc: {val_metrics['accuracy']:.2f}% | "
                    f"Loc Error: {val_metrics['mean_loc_error_percent']:.2f}%"
                )

            # Checkpoint best model
            if val_metrics["loss"] < best_val_loss:
                best_val_loss = float(val_metrics["loss"])
                self.best_val_loss = best_val_loss
                self.best_epoch = epoch
                patience_counter = 0
                torch.save(
                    {
                        "epoch": epoch,
                        "model_class": self.model.__class__.__name__,
                        "model_state_dict": self.model.state_dict(),
                        "optimizer_state_dict": self.optimizer.state_dict(),
                        "val_loss": best_val_loss,
                        "val_acc": float(val_metrics["accuracy"]),
                        "val_loc_error": float(val_metrics["mean_loc_error_percent"]),
                        "val_components": val_metrics["loss_components"],
                    },
                    self.best_checkpoint_path,
                )
            else:
                patience_counter += 1
                if patience_counter >= patience:
                    if verbose:
                        print(f"Early stopping triggered at epoch {epoch}.")
                    break

        if load_best_at_end and os.path.exists(self.best_checkpoint_path):
            best_ckpt = torch.load(self.best_checkpoint_path, map_location=self.device, weights_only=False)
            self.model.load_state_dict(best_ckpt["model_state_dict"])
            if verbose:
                print(
                    f"Restored best model weights from epoch {best_ckpt.get('epoch', self.best_epoch)} "
                    f"(Val Loss: {best_ckpt.get('val_loss', best_val_loss):.4f})."
                )

        total_time = time.time() - start_time
        if verbose:
            print("=" * 70)
            print(f"Training completed in {total_time:.2f} seconds.")
            print(f"Best Validation Loss: {best_val_loss:.4f} (Epoch {self.best_epoch})")
            print(f"Model saved to: {self.best_checkpoint_path}")
            print("=" * 70)

        return self.history
