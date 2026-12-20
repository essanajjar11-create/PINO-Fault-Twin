# -*- coding: utf-8 -*-
"""
Academic Evaluation Metrics Module
Computes multi-class classification metrics (Accuracy, Precision, Recall, Macro-F1),
localization errors (Absolute Error in km, Percentage Error % of line length),
and latency statistics.
"""

import numpy as np
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix

class ModelEvaluator:
    @staticmethod
    def compute_classification_metrics(y_true: np.ndarray, y_pred: np.ndarray, num_classes: int = 11) -> dict:
        y_true_arr = np.asarray(y_true)
        y_pred_arr = np.asarray(y_pred)
        acc = accuracy_score(y_true_arr, y_pred_arr) * 100.0
        prec, rec, f1, _ = precision_recall_fscore_support(
            y_true_arr, y_pred_arr, average="macro", zero_division=0
        )
        cm = confusion_matrix(y_true_arr, y_pred_arr, labels=list(range(num_classes)))
        return {
            "accuracy": float(acc),
            "precision": float(prec * 100.0),
            "recall": float(rec * 100.0),
            "macro_f1": float(f1 * 100.0),
            "confusion_matrix": cm
        }

    @staticmethod
    def compute_localization_metrics(
        true_locations_km: np.ndarray,
        pred_locations_km: np.ndarray,
        line_length_km: float,
        fault_mask: np.ndarray = None
    ) -> dict:
        true_arr = np.asarray(true_locations_km, dtype=np.float64)
        pred_arr = np.asarray(pred_locations_km, dtype=np.float64)
        if fault_mask is not None:
            mask = np.asarray(fault_mask, dtype=bool)
            t_km = true_arr[mask]
            p_km = pred_arr[mask]
        else:
            t_km = true_arr
            p_km = pred_arr

        if len(t_km) == 0:
            return {
                "mae_km": 0.0,
                "mae_percent": 0.0,
                "max_err_km": 0.0,
                "std_err_km": 0.0
            }

        diff_km = np.abs(p_km - t_km)
        mae_km = float(np.mean(diff_km))
        mae_percent = float(mae_km / line_length_km) * 100.0 if line_length_km > 0 else 0.0
        max_err_km = float(np.max(diff_km))
        std_err_km = float(np.std(diff_km))

        return {
            "mae_km": mae_km,
            "mae_percent": mae_percent,
            "max_err_km": max_err_km,
            "std_err_km": std_err_km
        }
